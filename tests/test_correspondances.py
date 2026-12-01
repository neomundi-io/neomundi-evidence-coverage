"""Le squelette `v0` : preparer n est pas presumer, et il se conserve.

⚠ `v0` n a pas ete supprimee quand `v1` est arrivee. Un artefact versionne se
conserve : il est l etat anterieur, et il documente qu a un moment le
rapprochement existait **sans aucune presomption**.

🔴 Les cas de `v1` -- couverture du besoin, capacites candidates, refus de la
validation juridique -- vivent dans `test_applicabilite_et_contribution.py`.
Celui-ci ne garde que ce qui lui est propre.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from neomundi_coverage.correspondances import (
    ETATS_V0,
    CorrespondancesRefusees,
    charger,
)
from neomundi_coverage.registre_capacites import charger as charger_registre

RACINE = Path(__file__).resolve().parents[1]
CORPUS = RACINE / "corpus" / "eu-ai-act" / "2026-07-27"
V0 = RACINE / "correspondances" / "eu-ai-act" / "2026-07-27" / "v0"


@pytest.fixture(scope="module")
def registre():
    return charger_registre()


@pytest.fixture(scope="module")
def squelette(registre):
    return charger(V0, CORPUS, registre)


def _v0_modifie(tmp_path: Path, mutation) -> Path:
    racine = tmp_path / "v0"
    racine.mkdir()
    brut = json.loads((V0 / "correspondances.json").read_text(encoding="utf-8"))
    mutation(brut)
    (racine / "correspondances.json").write_text(
        json.dumps(brut, ensure_ascii=False), encoding="utf-8"
    )
    return racine


def test_le_squelette_porte_trente_lignes_sans_aucune_presomption(squelette) -> None:
    assert squelette.schema_version == 1
    assert len(squelette.lignes) == 30
    assert all(x.couverture_du_besoin is None for x in squelette.lignes)
    assert sum(len(x.capacites_candidates) for x in squelette.lignes) == 0


def test_le_domaine_de_v0_ne_porte_qu_une_valeur() -> None:
    """Des etats vides laisseraient croire que le travail etait commence."""
    assert ETATS_V0 == ("non_evalue",)


def test_un_etat_hors_du_domaine_de_v0_est_refuse(tmp_path: Path, registre) -> None:
    def mutation(brut: dict) -> None:
        brut["correspondances"][0]["etat"] = "probablement_couvert"

    with pytest.raises(CorrespondancesRefusees, match="hors du domaine de v0"):
        charger(_v0_modifie(tmp_path, mutation), CORPUS, registre)


def test_un_schema_inconnu_est_refuse_au_lieu_d_etre_devine(
    tmp_path: Path, registre
) -> None:
    """🔴 Deviner une forme fait lire un champ absent comme une valeur nulle."""

    def mutation(brut: dict) -> None:
        brut["schema_version"] = 99

    with pytest.raises(CorrespondancesRefusees, match="schema_version"):
        charger(_v0_modifie(tmp_path, mutation), CORPUS, registre)


def test_une_exigence_MANQUANTE_est_refusee(tmp_path: Path, registre) -> None:
    """Elle disparaitrait du denominateur."""

    def mutation(brut: dict) -> None:
        brut["correspondances"] = brut["correspondances"][:-1]
        # 🔴 La mutation declare la version ACTIVE : l exhaustivite n est
        # exigee que d une version active, et `v0` est desormais `supersede`.
        # Sans cette ligne, le test passerait sans rien eprouver -- il
        # verifierait qu un etat anterieur n est pas tenu a l exhaustivite,
        # ce qui n est pas la propriete visee.
        brut["statut_de_version"] = "active"

    with pytest.raises(CorrespondancesRefusees, match="ne couvre pas toutes"):
        charger(_v0_modifie(tmp_path, mutation), CORPUS, registre)


def test_une_exigence_EN_DOUBLE_est_refusee(tmp_path: Path, registre) -> None:
    def mutation(brut: dict) -> None:
        brut["correspondances"].append(dict(brut["correspondances"][0]))

    with pytest.raises(CorrespondancesRefusees, match="en double"):
        charger(_v0_modifie(tmp_path, mutation), CORPUS, registre)


def test_une_exigence_INCONNUE_est_refusee(tmp_path: Path, registre) -> None:
    def mutation(brut: dict) -> None:
        brut["correspondances"][0]["exigence"] = "AIA-ART999-INVENTEE"

    with pytest.raises(CorrespondancesRefusees, match="inconnue de l extraction"):
        charger(_v0_modifie(tmp_path, mutation), CORPUS, registre)


def test_un_rapprochement_absent_se_declare_absent(tmp_path: Path, registre) -> None:
    with pytest.raises(CorrespondancesRefusees, match="absent"):
        charger(tmp_path / "nulle-part", CORPUS, registre)


def test_la_preparation_REFUSE_d_ecraser_un_squelette_existant(tmp_path: Path) -> None:
    """🔴 Ce fichier se remplit a la main : le regenerer effacerait le travail."""
    import importlib.util

    chemin = RACINE / "scripts" / "preparer_correspondances.py"
    specification = importlib.util.spec_from_file_location("preparer", chemin)
    assert specification and specification.loader
    module = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(module)

    assert module.main(["--corpus", str(CORPUS), "--sortie", str(V0)]) == 1

    neuve = tmp_path / "neuve"
    assert module.main(["--corpus", str(CORPUS), "--sortie", str(neuve)]) == 0
    assert (neuve / "correspondances.json").is_file()


def test_le_squelette_declare_ce_qu_il_NE_porte_PAS() -> None:
    brut = json.loads((V0 / "correspondances.json").read_text(encoding="utf-8"))
    reserves = " ".join(brut["ce_que_ce_fichier_NE_porte_PAS"])
    assert "Aucun niveau de couverture" in reserves
    assert "Aucun verdict de conformite" in reserves
