"""Le registre canonique est CONSOMME, et jamais redefini ici.

🔴 La premiere version de ce lot portait le registre des capacites **dans ce
depot**, avec son chargeur et ses temoins. C etait un defaut d architecture :
un futur produit ISO, un agent DevRel ou un calculateur commercial auraient du
installer **le moteur de couverture EU AI Act** pour savoir ce que NeoMundi sait
faire. La dependance allait a l envers.

Les cas ci-dessous tiennent la correction : la couche 4 **lit** une copie
intacte du registre canonique, et ne reimplemente ni sa porte, ni sa regle de
comptabilisation, ni ses temoins.
"""

from __future__ import annotations

import ast
import json
import shutil
from pathlib import Path

import pytest

from neomundi_coverage.registre_capacites import (
    RACINE,
    RegistreRefuse,
    charger,
)

RACINE_DEPOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def registre():
    return charger()


# --------------------------------------------------------------------------
# Ce que la copie donne
# --------------------------------------------------------------------------


def test_la_copie_se_charge_et_separe_ce_qui_compte(registre) -> None:
    """⚠ La version n est PLUS figee ici, et c est une correction.

    Elle l etait -- `"2026-12-01"` en dur -- et la consolidation du 2026-12-02 a
    fait rougir ce cas pour la mauvaise raison : la copie avait change de
    version, ce qui est normal. 🔴 Figer une version dans un test de
    CONSOMMATEUR fait de chaque migration de la source un faux echec, et un
    garde-fou qui crie a tort finit desarme.

    Ce qui est verifie desormais : que la version est celle que la PROVENANCE
    declare, et que la copie se separe bien en deux.
    """
    fiche = json.loads((RACINE / "PROVENANCE.json").read_text(encoding="utf-8"))
    declaree = str(fiche["artefact"]["chemin_source"]).split("/")[2]
    assert registre.registre_version == declaree, (registre.registre_version, declaree)
    assert len(registre.comptabilisees) >= 30
    assert len(registre.sans_temoin) >= 4
    assert registre.toutes == registre.comptabilisees | registre.sans_temoin
    assert not (registre.comptabilisees & registre.sans_temoin)


def test_la_copie_declare_les_VOIES_de_production(registre) -> None:
    """🔴 Sans elles, la jointure devinerait -- et son proxy sous-estimait onze
    exigences contributives sur quinze."""
    assert registre.voies_declarees, (
        "la copie en service ne declare pas les voies : recopier une version "
        "qui les porte, sinon la jointure refuse"
    )
    assert set(registre.voies) == set(registre.toutes)
    # ⚠ `aucune` est la voie des absences, et d elles seules -- dans les deux
    # sens, comme a la source.
    assert registre.par_voie("aucune") == registre.sans_temoin
    for capacite in registre.comptabilisees:
        assert registre.voie(capacite) != "aucune", capacite


def test_les_quatre_absences_du_registre_canonique_sont_lues(registre) -> None:
    """🔴 Elles ne peuvent porter aucune correspondance, et c est la porte."""
    assert {
        "CAP-API-ENUMERER-UNE-PERIODE",
        "CAP-ANALYSER-LES-DONNEES-DE-SURVEILLANCE",
        "CAP-CONSERVATION-ETABLIE",
        "CAP-BUSINESS-COUT-D-INFERENCE-EVITE",
    } <= registre.sans_temoin


def test_la_provenance_nomme_son_commit_source(registre) -> None:
    assert len(registre.commit_source) == 40
    assert all(c in "0123456789abcdef" for c in registre.commit_source)
    assert len(registre.empreinte) == 64


# --------------------------------------------------------------------------
# 🔴 La correction d architecture, MESUREE
# --------------------------------------------------------------------------


def test_ce_depot_ne_porte_PLUS_de_registre_de_capacites() -> None:
    """🔴 Deux registres divergeraient, et le mot « canonique » perdrait son sens."""
    for interdit in ("capacites", "temoins"):
        assert not (RACINE_DEPOT / interdit).exists(), (
            f"le repertoire {interdit!r} est revenu dans ce depot : le registre "
            "des capacites est un actif TRANSVERSAL, et il vit dans "
            "`neomundi-capability-registry`"
        )
    assert not (
        RACINE_DEPOT / "src" / "neomundi_coverage" / "capacites.py"
    ).exists(), "le chargeur du registre est revenu dans le moteur de couverture"


def test_ce_module_ne_REIMPLEMENTE_pas_la_porte_du_registre() -> None:
    """🔴 Aucune resolution de temoin ici : la porte est tenue A LA SOURCE.

    La re-tenir obligerait a recopier les index de temoins de dix composants
    dans un moteur de couverture reglementaire -- exactement la duplication que
    la separation vient de defaire.

    Le controle porte sur l arbre syntaxique : le module garde le droit de
    RACONTER pourquoi la porte est ailleurs, pas de la rejouer.
    """
    source = (
        RACINE_DEPOT / "src" / "neomundi_coverage" / "registre_capacites.py"
    ).read_text(encoding="utf-8")
    arbre = ast.parse(source)

    docstrings: set[int] = set()
    for noeud in ast.walk(arbre):
        corps = getattr(noeud, "body", None)
        if (
            isinstance(
                noeud,
                ast.Module | ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef,
            )
            and corps
            and isinstance(corps[0], ast.Expr)
            and isinstance(corps[0].value, ast.Constant)
            and isinstance(corps[0].value.value, str)
        ):
            docstrings.add(id(corps[0].value))

    litteraux = [
        n.value
        for n in ast.walk(arbre)
        if isinstance(n, ast.Constant)
        and isinstance(n.value, str)
        and id(n) not in docstrings
    ]
    # Les sortes de temoin et les index ne doivent pas etre rejoues ici.
    for interdit in (
        "contrat_servi",
        "cas_de_conformite",
        "conformance-index.json",
        "tests-api.json",
    ):
        assert interdit not in litteraux, (
            f"{interdit!r} est rejoue dans la couche 4 : la resolution des "
            "temoins appartient au depot du registre"
        )


def test_la_provenance_dit_OU_la_porte_est_tenue() -> None:
    """Une limite non ecrite finit par etre oubliee."""
    fiche = json.loads((RACINE / "PROVENANCE.json").read_text(encoding="utf-8"))
    assert "A LA SOURCE" in fiche["ou_la_porte_est_tenue"]
    limites = " ".join(fiche["limites"])
    assert "COPIE, pas un lien vif" in limites
    assert "encore la tete" in limites
    assert "Aucun temoin n est re-resolu ici" in limites


# --------------------------------------------------------------------------
# Les refus
# --------------------------------------------------------------------------


def test_une_copie_ALTEREE_est_refusee_avant_toute_interpretation(
    tmp_path: Path,
) -> None:
    """🔴 Interpreter d abord serait croire des octets non encore etablis."""
    copie = tmp_path / "registre-capacites"
    shutil.copytree(RACINE, copie)
    cible = copie / "capacites.json"
    cible.write_bytes(cible.read_bytes() + b" ")

    with pytest.raises(RegistreRefuse, match="empreinte declaree"):
        charger(copie)


def test_une_copie_ABSENTE_est_refusee_en_la_nommant(tmp_path: Path) -> None:
    copie = tmp_path / "registre-capacites"
    shutil.copytree(RACINE, copie)
    (copie / "capacites.json").unlink()

    with pytest.raises(RegistreRefuse, match="copie du registre canonique absente"):
        charger(copie)


def test_une_provenance_absente_est_refusee(tmp_path: Path) -> None:
    with pytest.raises(RegistreRefuse, match="provenance"):
        charger(tmp_path)


def test_un_registre_VIDE_est_refuse(tmp_path: Path) -> None:
    """🔴 Un registre vide passerait tous les controles en ne mesurant rien."""
    copie = tmp_path / "registre-capacites"
    shutil.copytree(RACINE, copie)
    octets = (b'{"registre_version": "x", "capacites": []}\n')
    (copie / "capacites.json").write_bytes(octets)
    fiche = json.loads((copie / "PROVENANCE.json").read_text(encoding="utf-8"))
    import hashlib

    fiche["artefact"]["sha256"] = hashlib.sha256(octets).hexdigest()
    fiche["artefact"]["octets"] = len(octets)
    (copie / "PROVENANCE.json").write_text(
        json.dumps(fiche, ensure_ascii=False), encoding="utf-8"
    )

    with pytest.raises(RegistreRefuse, match="aucune capacite"):
        charger(copie)


def test_la_REGLE_de_comptabilisation_est_celle_du_registre(tmp_path: Path) -> None:
    """🔴 La redefinir ici ferait diverger les deux lectures.

    Le cas retire les temoins d une capacite dans la copie : elle doit basculer
    en `sans_temoin`, sans qu aucune regle locale ne s y oppose.
    """
    import hashlib

    copie = tmp_path / "registre-capacites"
    shutil.copytree(RACINE, copie)
    brut = json.loads((copie / "capacites.json").read_text(encoding="utf-8"))
    premiere = next(c for c in brut["capacites"] if c.get("temoins"))
    identifiant = premiere["id"]
    premiere["temoins"] = []
    octets = (json.dumps(brut, ensure_ascii=False) + "\n").encode("utf-8")
    (copie / "capacites.json").write_bytes(octets)
    fiche = json.loads((copie / "PROVENANCE.json").read_text(encoding="utf-8"))
    fiche["artefact"]["sha256"] = hashlib.sha256(octets).hexdigest()
    fiche["artefact"]["octets"] = len(octets)
    (copie / "PROVENANCE.json").write_text(
        json.dumps(fiche, ensure_ascii=False), encoding="utf-8"
    )

    relu = charger(copie)
    assert identifiant in relu.sans_temoin
    assert identifiant not in relu.comptabilisees
