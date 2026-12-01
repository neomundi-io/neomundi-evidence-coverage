"""Les controles du protocole C06 -- et de la porte anti-fuite de corpus.

🔴 La porte est la raison d etre de ce module. Le corpus MED porte du texte de
questions MedMCQA, leurs choix et **leurs etiquettes de reference**, dont le jeu
de donnees amont **interdit la publication**. Un artefact de mesure doit pouvoir
sortir du perimetre prive ; le corpus, non.

⚠ Le controle porte sur les **types** et la **longueur**, pas sur une liste de
mots interdits : une liste de mots interdits ne sait pas ce qu elle ne connait
pas, et une question medicale ne contient aucun mot previsible.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from neomundi_coverage.economie import DUREES, ETATS
from neomundi_coverage.experimentation import (
    BRAS,
    COMPOSANTES,
    PROSE_MAX,
    ExperimentationRefusee,
    charger,
)

RACINE = Path(__file__).resolve().parents[1]
C06 = RACINE / "experimentation" / "c06" / "2026-12-01"


@pytest.fixture(scope="module")
def brut() -> dict:
    return json.loads((C06 / "mesures.json").read_text(encoding="utf-8"))


def _altere(tmp_path: Path, brut: dict, **patch: object) -> Path:
    copie = json.loads(json.dumps(brut))
    copie["mesures"][0].update(patch)
    (tmp_path / "mesures.json").write_text(
        json.dumps(copie, ensure_ascii=False), encoding="utf-8"
    )
    return tmp_path


# --------------------------------------------------------------------------
# L artefact reel se charge, et dit ce qu il est
# --------------------------------------------------------------------------


def test_l_artefact_reel_se_charge() -> None:
    protocole = charger(C06)
    assert protocole.version == "2026-12-01"
    assert len(protocole.mesures) == 5
    assert all(m.etat == "mesure" for m in protocole.mesures)
    assert all(m.bras == "assiste" for m in protocole.mesures)
    assert all(m.composante == "machine" for m in protocole.mesures)


def test_le_temps_machine_est_un_PLANCHER_tres_loin_du_residuel_suppose() -> None:
    """🔴 LE resultat de ce lot, et il est NEGATIF.

    La chaine automatisee entiere tourne en moins d une seconde, contre 180 s
    de residuel suppose pour la seule verification. Le residuel assiste est
    donc presque entierement de la SUPERVISION HUMAINE.

    ⚠ Ce controle existe pour que personne ne reinterprete le temps machine
    comme le temps residuel : l ecart est de trois ordres de grandeur.
    """
    protocole = charger(C06)
    total = protocole.total_machine_s()
    assert total < 5.0, "le total machine a change d ordre de grandeur"
    residuel_suppose_verification_s = 0.05 * 3600  # 180 s, du catalogue
    assert total < residuel_suppose_verification_s / 100, (
        "le temps machine doit rester inferieur de DEUX ordres de grandeur au "
        "residuel suppose -- sinon la conclusion du lot change"
    )


def test_AUCUN_temps_HUMAIN_n_est_encore_mesure(brut: dict) -> None:
    """🔴 Et le total FACTURE vaut zero -- c est la seule reponse honnete.

    ⚠ Le temps humain ACTIF est celui qu on paie. Le temps machine ne coute
    rien, et le temps ECOULE ne coute rien non plus : il decale une date.
    """
    protocole = charger(C06)
    decomptes = protocole.decomptes()
    assert decomptes["par_composante"]["humain_actif"] == 0
    assert decomptes["par_composante"]["ecoule"] == 0
    assert decomptes["par_bras"]["manuel"] == 0
    assert decomptes["total_FACTURE_s"] == 0, (
        "aucun temps humain actif n est mesure : le total facture doit valoir "
        "zero, et le dire est tout l interet du champ"
    )
    # Quatre manques declares, chacun nommant sa DUREE, son BRAS et sa
    # COMPOSANTE -- et sa raison.
    assert len(protocole.reste_a_mesurer) == 4
    assert {x["duree"] for x in protocole.reste_a_mesurer} == set(DUREES)
    assert {x["composante"] for x in protocole.reste_a_mesurer} == {
        "humain_actif",
        "ecoule",
    }
    assert all(x["pourquoi"] for x in protocole.reste_a_mesurer)


def test_les_TROIS_composantes_sont_declarees_et_leur_RELATION_aussi(
    brut: dict,
) -> None:
    """🔴 `ecoule >= machine + humain_actif`, toujours. L ecart est l ATTENTE.

    ⚠ Deux composantes ne permettaient de calculer qu une des deux grandeurs --
    le cout OU le delai, pas les deux.
    """
    trois = brut["les_TROIS_composantes"]
    assert set(trois) >= {"machine", "humain_actif", "ecoule", "relation"}
    assert "ecoule >= machine + humain_actif" in trois["relation"]
    assert "PAIE" in trois["humain_actif"]
    assert "DATE" in trois["ecoule"]


def test_un_outil_en_ECHEC_est_NOMME_et_pas_tu(brut: dict) -> None:
    """Le verificateur du terrain rend 1 : un inventaire incomplet."""
    protocole = charger(C06)
    assert protocole.decomptes()["outils_en_echec"] == ["verifier_dossier.py"]


# --------------------------------------------------------------------------
# 🔴 LA PORTE : aucun contenu de corpus ne peut entrer
# --------------------------------------------------------------------------


def test_un_champ_LIBRE_non_declare_est_REFUSE(tmp_path: Path, brut: dict) -> None:
    """Le vecteur le plus direct : un champ ajoute qui porte du texte."""
    altere = _altere(tmp_path, brut, question_du_cas="Un patient de 45 ans…")
    with pytest.raises(ExperimentationRefusee, match="porte du TEXTE"):
        charger(altere)


def test_une_sortie_d_outil_COLLEE_est_REFUSEE_par_sa_LONGUEUR(
    tmp_path: Path, brut: dict
) -> None:
    """Un message d erreur Python fait des centaines de caracteres."""
    altere = _altere(tmp_path, brut, ce_qu_il_fait="x" * (PROSE_MAX + 1))
    with pytest.raises(ExperimentationRefusee, match="caracteres"):
        charger(altere)


def test_une_sortie_d_outil_COLLEE_est_REFUSEE_par_son_SAUT_DE_LIGNE(
    tmp_path: Path, brut: dict
) -> None:
    """Une sortie d outil est multiligne ; un champ declaratif ne l est pas."""
    altere = _altere(tmp_path, brut, ce_qu_il_ne_fait_pas="Traceback\n  File …")
    with pytest.raises(ExperimentationRefusee, match="saut de ligne"):
        charger(altere)


def test_une_STRUCTURE_IMBRIQUEE_est_REFUSEE(tmp_path: Path, brut: dict) -> None:
    """🔴 Le schema est PLAT : aucune structure ne peut transporter un corpus."""
    altere = _altere(tmp_path, brut, ce_qu_il_fait={"texte": "contenu"})
    with pytest.raises(ExperimentationRefusee, match="imbrique"):
        charger(altere)


def test_la_porte_porte_sur_les_TYPES_et_non_sur_des_MOTS_interdits() -> None:
    """🔴 Une liste de mots interdits ne sait pas ce qu elle ne connait pas.

    Une question medicale ne contient aucun mot previsible. Le controle est
    donc structurel -- types fermes, longueur bornee, pas de saut de ligne --
    et ce test verifie qu AUCUNE liste de mots n a ete introduite, parce
    qu elle donnerait une fausse assurance.
    """
    source = (
        RACINE / "src" / "neomundi_coverage" / "experimentation.py"
    ).read_text(encoding="utf-8")
    corps = "\n".join(
        x for x in source.splitlines() if not x.lstrip().startswith(("#", '"', "|"))
    )
    for piste in ("MOTS_INTERDITS", "TERMES_INTERDITS", "BLOCKLIST", "DENYLIST"):
        assert piste not in corps, (
            f"{piste} introduit une liste de mots interdits, qui donne une "
            "fausse assurance : elle ne sait pas ce qu elle ne connait pas"
        )


def test_les_champs_de_prose_reels_tiennent_dans_la_BORNE(brut: dict) -> None:
    """⚠ Un garde-fou dont l artefact reel viole la borne serait desarme."""
    for mesure in brut["mesures"]:
        for cle, valeur in mesure.items():
            if isinstance(valeur, str):
                assert len(valeur) <= PROSE_MAX, f"{cle} depasse la borne"
                assert "\n" not in valeur


# --------------------------------------------------------------------------
# Les domaines fermes, et ce que le chargeur refuse
# --------------------------------------------------------------------------


def test_un_BRAS_inconnu_est_REFUSE(tmp_path: Path, brut: dict) -> None:
    """🔴 Un protocole comparatif a DEUX bras, et le nommer empeche la derive
    la plus commune : chronometrer l assiste et comparer a une reference de
    memoire."""
    altere = _altere(tmp_path, brut, bras="semi-assiste")
    with pytest.raises(ExperimentationRefusee, match="hors du domaine ferme"):
        charger(altere)
    assert BRAS == ("manuel", "assiste")


def test_une_COMPOSANTE_inconnue_est_REFUSEE(tmp_path: Path, brut: dict) -> None:
    altere = _altere(tmp_path, brut, composante="supervision")
    with pytest.raises(ExperimentationRefusee, match="hors du domaine ferme"):
        charger(altere)
    assert COMPOSANTES == ("machine", "humain_actif", "ecoule")


def test_un_ETAT_inconnu_est_REFUSE(tmp_path: Path, brut: dict) -> None:
    altere = _altere(tmp_path, brut, etat="chronometre")
    with pytest.raises(ExperimentationRefusee, match="hors du domaine ferme"):
        charger(altere)
    assert "mesure" in ETATS


def test_une_MEDIANE_hors_de_son_etendue_est_REFUSEE(
    tmp_path: Path, brut: dict
) -> None:
    """Elle signale un enregistrement recopie a la main."""
    altere = _altere(tmp_path, brut, mediane_s=99.0)
    with pytest.raises(ExperimentationRefusee, match="hors de"):
        charger(altere)


def test_UNE_SEULE_repetition_ne_peut_pas_se_declarer_MESUREE(
    tmp_path: Path, brut: dict
) -> None:
    """Une mesure sans etendue n est qu une observation."""
    altere = _altere(tmp_path, brut, repetitions=1)
    with pytest.raises(ExperimentationRefusee, match="observation"):
        charger(altere)


def test_une_mesure_en_DOUBLE_est_REFUSEE(tmp_path: Path, brut: dict) -> None:
    copie = json.loads(json.dumps(brut))
    copie["mesures"].append(dict(copie["mesures"][0]))
    (tmp_path / "mesures.json").write_text(
        json.dumps(copie, ensure_ascii=False), encoding="utf-8"
    )
    with pytest.raises(ExperimentationRefusee, match="en double"):
        charger(tmp_path)


def test_un_protocole_MUET_sur_ses_manques_est_REFUSE(
    tmp_path: Path, brut: dict
) -> None:
    """🔴 Une liste vide ne dit pas « tout est mesure » : elle dit « personne
    n a dit ce qui manque », et un protocole muet se lit comme complet."""
    copie = json.loads(json.dumps(brut))
    copie["reste_a_mesurer"] = []
    (tmp_path / "mesures.json").write_text(
        json.dumps(copie, ensure_ascii=False), encoding="utf-8"
    )
    with pytest.raises(ExperimentationRefusee, match="personne n a dit"):
        charger(tmp_path)


def test_un_manque_SANS_RAISON_est_REFUSE(tmp_path: Path, brut: dict) -> None:
    copie = json.loads(json.dumps(brut))
    copie["reste_a_mesurer"] = [
        {"duree": "reference", "bras": "manuel", "composante": "humain_actif"}
    ]
    (tmp_path / "mesures.json").write_text(
        json.dumps(copie, ensure_ascii=False), encoding="utf-8"
    )
    with pytest.raises(ExperimentationRefusee, match="sans dire pourquoi"):
        charger(tmp_path)


def test_un_manque_nommant_une_DUREE_INCONNUE_est_REFUSE(
    tmp_path: Path, brut: dict
) -> None:
    copie = json.loads(json.dumps(brut))
    copie["reste_a_mesurer"] = [
        {
            "duree": "temps_de_trajet",
            "bras": "manuel",
            "composante": "humain_actif",
            "pourquoi": "x",
        }
    ]
    (tmp_path / "mesures.json").write_text(
        json.dumps(copie, ensure_ascii=False), encoding="utf-8"
    )
    with pytest.raises(ExperimentationRefusee, match="hors du domaine ferme"):
        charger(tmp_path)


def test_le_banc_declare_que_l_ARCHIVE_est_restee_INTACTE(brut: dict) -> None:
    """🔴 Trois des cinq outils ECRIVENT. Le banc travaille sur une copie, et
    verifie l empreinte du terrain avant et apres."""
    assert brut["terrain_mesure"]["archive_intacte"] is True
    assert len(brut["terrain_mesure"]["empreinte_sha256"]) == 64
    assert brut["terrain_mesure"]["fichiers"] == 84


def test_l_artefact_nomme_ce_que_les_outils_NE_COUVRENT_PAS(brut: dict) -> None:
    """⚠ Quatre taches sur sept seulement ont un outil sur ce terrain."""
    couvertes = {m["tache_assistee"] for m in brut["mesures"]}
    assert couvertes == {
        "TACHE-VERIFICATION",
        "TACHE-COLLECTE",
        "TACHE-STRUCTURATION",
        "TACHE-CONSOLIDATION",
    }
    assert any("n ont aucun outil" in x for x in brut["limites"])
