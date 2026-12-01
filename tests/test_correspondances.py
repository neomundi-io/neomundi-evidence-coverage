"""Preparer n est pas presumer : l axe 2 vaut 0 / 30, et le chargeur le tient.

🔴 Un zero au numerateur n est pas un echec a cacher : c est l etat exact du
chantier. Les trente exigences sont tirees, **aucune** n a de rapprochement
instruit, et le denominateur de trente **n est pas** celui du reglement.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from neomundi_coverage.capacites import charger as charger_registre
from neomundi_coverage.correspondances import (
    ETATS,
    CorrespondancesRefusees,
    charger,
)

RACINE = Path(__file__).resolve().parents[1]
CORPUS = RACINE / "corpus" / "eu-ai-act" / "2026-07-27"
REGISTRE = RACINE / "capacites" / "neomundi" / "2026-12-01"
SQUELETTE = RACINE / "correspondances" / "eu-ai-act" / "2026-07-27" / "v0"


@pytest.fixture(scope="module")
def registre():
    return charger_registre(REGISTRE)


@pytest.fixture(scope="module")
def rapprochement(registre):
    return charger(SQUELETTE, CORPUS, registre)


# --------------------------------------------------------------------------
# Le constat
# --------------------------------------------------------------------------


def test_l_axe_2_vaut_ZERO_sur_trente(rapprochement) -> None:
    axe = rapprochement.axe_2
    assert axe.numerateur == 0
    assert axe.denominateur == 30
    assert axe.taux == 0.0


def test_aucune_capacite_candidate_n_est_proposee(rapprochement) -> None:
    """🔴 Proposer un candidat serait deja une interpretation."""
    assert sum(len(x.capacites_candidates) for x in rapprochement.lignes) == 0


def test_toutes_les_lignes_sont_NON_EVALUEES(rapprochement) -> None:
    assert all(x.etat == "non_evalue" for x in rapprochement.lignes)
    assert ETATS == ("non_evalue",), (
        "le domaine ne doit porter qu une valeur tant que C03 n a rien "
        "instruit : des etats vides laisseraient croire que le travail est "
        "commence"
    )


def test_le_denominateur_declare_ce_qu_il_N_EST_PAS(rapprochement) -> None:
    """🔴 Le rappel voyage AVEC le chiffre, pas dans une legende."""
    axe = rapprochement.axe_2
    assert "reglement" in axe.denominateur_n_est_pas
    assert "17" in axe.denominateur_n_est_pas and "119" in axe.denominateur_n_est_pas
    assert "conformite" in axe.signifie


def test_chaque_exigence_tiree_a_sa_ligne(rapprochement) -> None:
    """Une exigence absente du squelette disparaitrait du denominateur."""
    etat = json.loads((CORPUS / "analyse.json").read_text(encoding="utf-8"))
    tirees = {
        str(e) for a in etat["articles"] for e in (a.get("exigences") or [])
    }
    assert {x.exigence for x in rapprochement.lignes} == tirees


# --------------------------------------------------------------------------
# Les refus
# --------------------------------------------------------------------------


def _squelette_modifie(tmp_path: Path, mutation) -> Path:
    racine = tmp_path / "v0"
    racine.mkdir(parents=True)
    brut = json.loads((SQUELETTE / "correspondances.json").read_text(encoding="utf-8"))
    mutation(brut)
    (racine / "correspondances.json").write_text(
        json.dumps(brut, ensure_ascii=False), encoding="utf-8"
    )
    return racine


def test_un_NIVEAU_DE_COUVERTURE_dans_une_ligne_est_refuse(
    tmp_path: Path, registre
) -> None:
    """🔴 LA porte du lot : les cinq niveaux appartiennent a la couche 3.

    ⚠ Le niveau employe ici n est pas retape : il est LU du contrat L3, comme
    partout dans ce depot.
    """
    from neomundi_coverage.contrat_l3 import charger as charger_contrat

    niveau = charger_contrat().niveaux[0]

    def mutation(brut: dict) -> None:
        brut["correspondances"][0]["couverture"] = niveau

    with pytest.raises(CorrespondancesRefusees, match="appartiennent a la couche 3"):
        charger(_squelette_modifie(tmp_path, mutation), CORPUS, registre)


def test_un_niveau_glisse_sous_une_AUTRE_cle_est_refuse(
    tmp_path: Path, registre
) -> None:
    """Le controle porte sur la ligne ENTIERE, pas sur une cle attendue."""
    from neomundi_coverage.contrat_l3 import charger as charger_contrat

    niveau = charger_contrat().niveaux[1]

    def mutation(brut: dict) -> None:
        brut["correspondances"][0]["note_interne"] = f"a priori {niveau}"

    with pytest.raises(CorrespondancesRefusees, match="trancher la couverture"):
        charger(_squelette_modifie(tmp_path, mutation), CORPUS, registre)


def test_une_exigence_INCONNUE_est_refusee(tmp_path: Path, registre) -> None:
    def mutation(brut: dict) -> None:
        brut["correspondances"][0]["exigence"] = "AIA-ART999-INVENTEE"

    with pytest.raises(CorrespondancesRefusees, match="inconnue de l etat"):
        charger(_squelette_modifie(tmp_path, mutation), CORPUS, registre)


def test_une_capacite_INCONNUE_est_refusee(tmp_path: Path, registre) -> None:
    def mutation(brut: dict) -> None:
        brut["correspondances"][0]["capacites_candidates"] = ["CAP-QUI-N-EXISTE-PAS"]

    with pytest.raises(CorrespondancesRefusees, match="inconnue du registre"):
        charger(_squelette_modifie(tmp_path, mutation), CORPUS, registre)


def test_une_capacite_SANS_TEMOIN_ne_peut_pas_porter_une_correspondance(
    tmp_path: Path, registre
) -> None:
    """🔴 Le lien entre les deux portes, C02 et C04.

    `CAP-ANALYSE-DES-DONNEES-DE-SURVEILLANCE` est declaree et n a AUCUN temoin :
    NeoMundi ne sait pas analyser. L adosser a une exigence ferait reposer un
    rapprochement sur une capacite dont rien n etablit l existence -- et c est
    precisement la tentation sur l article 72(2), dont le troisieme verbe est
    « analyser ».
    """
    sans_temoin = registre.sans_temoin[0].identifiant

    def mutation(brut: dict) -> None:
        brut["correspondances"][0]["capacites_candidates"] = [sans_temoin]

    with pytest.raises(CorrespondancesRefusees, match="SANS TEMOIN"):
        charger(_squelette_modifie(tmp_path, mutation), CORPUS, registre)


def test_une_exigence_MANQUANTE_est_refusee(tmp_path: Path, registre) -> None:
    def mutation(brut: dict) -> None:
        brut["correspondances"] = brut["correspondances"][:-1]

    with pytest.raises(CorrespondancesRefusees, match="ne couvre pas toutes"):
        charger(_squelette_modifie(tmp_path, mutation), CORPUS, registre)


def test_une_exigence_EN_DOUBLE_est_refusee(tmp_path: Path, registre) -> None:
    """Elle gonflerait le denominateur de l axe 2."""

    def mutation(brut: dict) -> None:
        brut["correspondances"].append(dict(brut["correspondances"][0]))

    with pytest.raises(CorrespondancesRefusees, match="en double"):
        charger(_squelette_modifie(tmp_path, mutation), CORPUS, registre)


def test_un_etat_hors_du_domaine_declare_est_refuse(
    tmp_path: Path, registre
) -> None:
    def mutation(brut: dict) -> None:
        brut["correspondances"][0]["etat"] = "probablement_couvert"

    with pytest.raises(CorrespondancesRefusees, match="hors du domaine declare"):
        charger(_squelette_modifie(tmp_path, mutation), CORPUS, registre)


def test_un_squelette_absent_se_declare_absent(tmp_path: Path, registre) -> None:
    with pytest.raises(CorrespondancesRefusees, match="absent"):
        charger(tmp_path / "nulle-part", CORPUS, registre)


# --------------------------------------------------------------------------
# Le script de preparation
# --------------------------------------------------------------------------


def test_la_preparation_REFUSE_d_ecraser_un_squelette_existant(tmp_path: Path) -> None:
    """🔴 Ce fichier se remplira a la main : le regenerer effacerait C03."""
    import importlib.util

    chemin = RACINE / "scripts" / "preparer_correspondances.py"
    specification = importlib.util.spec_from_file_location("preparer", chemin)
    assert specification and specification.loader
    module = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(module)

    code = module.main(
        ["--corpus", str(CORPUS), "--sortie", str(SQUELETTE)]
    )
    assert code == 1, "le script a ecrase un squelette existant"

    # Et sur une sortie neuve, il cree.
    neuve = tmp_path / "neuve"
    assert module.main(["--corpus", str(CORPUS), "--sortie", str(neuve)]) == 0
    assert (neuve / "correspondances.json").is_file()


def test_le_squelette_declare_ce_qu_il_NE_porte_PAS() -> None:
    brut = json.loads((SQUELETTE / "correspondances.json").read_text(encoding="utf-8"))
    reserves = " ".join(brut["ce_que_ce_fichier_NE_porte_PAS"])
    assert "Aucun niveau de couverture" in reserves
    assert "Aucun verdict de conformite" in reserves
    assert "102 articles non interpretes" in reserves
