"""Le contrat L3 est LU, et une copie alteree est REFUSEE.

🔴 Aucun de ces cas ne retape les cinq niveaux. Ils sont lus du contrat, et les
cas eprouvent des PROPRIETES : le domaine est ferme, il ne contient pas
`compliant`, et une copie dont l empreinte ne correspond plus est refusee avec
les deux empreintes nommees.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from neomundi_coverage.contrat_l3 import (
    NIVEAU_INTERDIT,
    RACINE_CONTRAT,
    ContratRefuse,
    charger,
)


@pytest.fixture
def copie(tmp_path: Path) -> Path:
    """Une copie du contrat, modifiable sans toucher a celle du depot."""
    cible = tmp_path / "contrat-l3"
    shutil.copytree(RACINE_CONTRAT, cible)
    return cible


def test_le_domaine_est_lu_et_non_vide() -> None:
    contrat = charger()
    assert len(contrat.niveaux) >= 2, "un domaine a un seul niveau n agrege rien"
    assert all(isinstance(n, str) and n for n in contrat.niveaux)


def test_le_domaine_ne_contient_pas_de_verdict_de_conformite() -> None:
    """🔴 La propriete la plus importante de tout ce chantier."""
    assert NIVEAU_INTERDIT not in charger().niveaux


def test_le_domaine_vient_du_SCHEMA_et_non_du_module() -> None:
    """Le domaine lu est bien celui que le schema porte, a l emplacement declare."""
    provenance = json.loads(
        (RACINE_CONTRAT / "PROVENANCE.json").read_text(encoding="utf-8")
    )
    artefact = provenance["artefacts"][0]
    schema = json.loads(
        (RACINE_CONTRAT / artefact["chemin"]).read_text(encoding="utf-8")
    )
    noeud = schema
    for cle in artefact["chemin_du_domaine_ferme"]:
        noeud = noeud[cle]
    assert tuple(noeud) == charger().niveaux


def test_l_empreinte_est_verifiee_AVANT_toute_interpretation(copie: Path) -> None:
    """🔴 Un octet change, et le chargement refuse en nommant les DEUX empreintes.

    Le cas modifie un espace insignifiant : le JSON reste parfaitement valide
    et le domaine reste lisible. Si le controle portait sur le CONTENU, il
    passerait. C est pourquoi il porte sur les OCTETS.
    """
    artefact = copie / "neomundi.evidence.dossier-1.schema.json"
    octets = artefact.read_bytes()
    artefact.write_bytes(octets + b"\n")

    with pytest.raises(ContratRefuse) as capture:
        charger(copie)

    message = str(capture.value)
    assert "empreinte declaree" in message
    assert "attendue" in message and "obtenue" in message


def test_un_artefact_absent_est_refuse_et_nomme(copie: Path) -> None:
    (copie / "neomundi.evidence.dossier-1.schema.json").unlink()
    with pytest.raises(ContratRefuse, match="absent"):
        charger(copie)


def test_une_provenance_absente_est_refusee(tmp_path: Path) -> None:
    with pytest.raises(ContratRefuse, match="provenance"):
        charger(tmp_path)


def test_un_chemin_de_domaine_qui_ne_resout_pas_nomme_la_cle_manquante(
    copie: Path,
) -> None:
    """Une provenance qui pointe a cote doit le DIRE, pas rendre un domaine vide."""
    fiche = copie / "PROVENANCE.json"
    provenance = json.loads(fiche.read_text(encoding="utf-8"))
    provenance["artefacts"][0]["chemin_du_domaine_ferme"] = [
        "$defs",
        "couverture_exigence",
        "properties",
        "niveau_qui_n_existe_pas",
        "enum",
    ]
    fiche.write_text(json.dumps(provenance, ensure_ascii=False), encoding="utf-8")

    with pytest.raises(ContratRefuse, match="niveau_qui_n_existe_pas"):
        charger(copie)


def test_un_niveau_hors_domaine_est_refuse() -> None:
    contrat = charger()
    contrat.refuse_niveau_inconnu(contrat.niveaux[0])  # ne leve pas
    with pytest.raises(ContratRefuse, match="hors du domaine ferme"):
        contrat.refuse_niveau_inconnu(NIVEAU_INTERDIT)


def test_le_commit_source_est_declare() -> None:
    """Sans lui, la copie serait orpheline et la reconciliation impossible."""
    commit = charger().commit_source
    assert len(commit) == 40, "un commit court ne resout pas de facon stable"
    assert all(c in "0123456789abcdef" for c in commit)
