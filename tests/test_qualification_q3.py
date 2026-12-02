"""`Q3` — le rapport de qualification, éprouvé.

## 🔴 Ce que cette suite tient

1. le contrat porte **exactement** neuf blocs ;
2. les quatre natures sont un domaine **fermé**, et le minimum les résume ;
3. `non_evaluable` est le **plus faible**, et non le plus fort ;
4. un rapport **sans vérification** ou **sans falsification** est refusé ;
5. le rapport publié ne présente **aucune absence comme une preuve** ;
6. le contrat **déclaré** et le module portent le **même** domaine.
"""

from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path
from typing import Any

import pytest

from neomundi_coverage.qualification import (
    CONTROLES_ATTENDUS,
    NATURES,
    POURQUOI_CHAQUE_NATURE,
    QualificationRefusee,
    assembler,
    nature_la_plus_faible,
)

RACINE = Path(__file__).resolve().parents[1]
CONTRAT = RACINE / "contrat-qualification" / "neomundi.qualification-1.contrat.json"
RAPPORT = RACINE / "qualification" / "2026-12-02" / "rapport.json"


def _niveau(fragment: str) -> str:
    """Un niveau de couverture, **lu** dans le contrat de la couche 3.

    🔴 Jamais retape. Le domaine vit dans le contrat ; le recopier ici en
    ferait un second catalogue, et le jour ou l un est renomme l epreuve
    chercherait l ancien nom en silence.
    """
    from neomundi_coverage.contrat_l3 import charger

    return next(n for n in charger().niveaux if fragment in n)


def _entrees(**remplacements: Any) -> dict[str, Any]:
    """Un jeu d'entrées minimal, et chaque champ y est nommé."""
    base: dict[str, Any] = {
        "manifeste_campagne": {
            "campaign_id": "CAMP-EPREUVE",
            "schema": "station.export.campagne/4",
            "mesures": {"total": 0},
            "absences": {"observations_sans_evaluation": []},
            "couvertures": {"enregistrements": 0},
            "limites": [
                "Une observation sans mesure et sans absence inscrite n a pas "
                "ete refusee : elle n a pas encore ete mesuree."
            ],
        },
        "manifeste_dossier": {
            "schema": "neomundi.evidence.dossier/1",
            "dossier_id": "DOSS-EPREUVE",
            "decomptes": {"items": 1},
            "fichiers": ["dossier.json"],
            "limites": [],
        },
        "couverture": [
            {
                "exigence": "AIA-X",
                "niveau": _niveau("partial"),
                "relecture_juridique": "not_reviewed",
            }
        ],
        "rapport_de_verification": "[PASS      ] integrite interne du ZIP - ok\n",
        "code_de_verification": 0,
        "falsifications": [{"numero": 1, "realisee": False, "titre": "x"}],
        "dataset": {"licence": "CC-BY-4.0", "synthetique": False},
        "execution": {"regime": "synthetic"},
    }
    base.update(remplacements)
    return base


# ============================================== 1. les neuf blocs, exactement
def test_le_rapport_porte_EXACTEMENT_neuf_blocs() -> None:
    """🔴 Exact, et non « au moins ».

    ⚠ Le bloc qui disparaît en silence est toujours celui des limites.
    """
    attendus = {
        "contrat",
        "version",
        "campagne",
        "dataset",
        "execution",
        "mesures",
        "dossier",
        "couverture_reglementaire",
        "verification_independante",
        "falsifications",
        "niveau_de_qualification",
        "ce_que_ce_RAPPORT_N_ETABLIT_PAS",
    }
    rendu = assembler(**_entrees()).pour_restitution()
    assert set(rendu) == attendus, sorted(set(rendu) ^ attendus)


# ======================================== 2. les quatre natures, et le minimum
def test_le_domaine_des_natures_est_FERME_et_ORDONNE() -> None:
    """⚠ Quatre natures, et un hors-domaine est refusé — pas corrigé."""
    assert NATURES == ("non_evaluable", "synthetique", "declare", "mesure")
    assert set(POURQUOI_CHAQUE_NATURE) == set(NATURES)
    with pytest.raises(QualificationRefusee, match="hors du domaine"):
        nature_la_plus_faible(["mesure", "excellent"])
    with pytest.raises(QualificationRefusee, match="aucune nature"):
        nature_la_plus_faible([])


def test_non_evaluable_est_le_PLUS_FAIBLE_et_non_le_plus_fort() -> None:
    """🔴 Une question qu'aucune donnée ne tranche vaut **moins** qu'une donnée
    fabriquée, parce qu'**aucune campagne ne l'améliorera**.

    ⚠ La placer en haut du domaine aurait fait passer une impossibilité pour
    une certitude — et c'est l'erreur la plus facile à commettre de bonne foi.
    """
    assert NATURES.index("non_evaluable") == 0
    assert nature_la_plus_faible(["mesure", "declare", "non_evaluable"]) == (
        "non_evaluable"
    )
    assert nature_la_plus_faible(["mesure", "synthetique"]) == "synthetique"
    assert nature_la_plus_faible(["mesure", "declare"]) == "declare"


def test_la_nature_retenue_est_le_MINIMUM_et_les_limitants_sortent_avec_elle(
) -> None:
    """⚠ Rendre le seul minimum ferait chercher la faiblesse au mauvais endroit."""
    q = assembler(**_entrees()).pour_restitution()["niveau_de_qualification"]
    assert q["nature_retenue"] == "non_evaluable"
    assert "validite_juridique" in q["blocs_limitants"]
    assert "gain_de_temps_humain" in q["blocs_limitants"]
    # 🔴 Et une nature PLUS FORTE existe dans le meme rapport : le minimum ne
    # doit pas effacer ce qui est, lui, mesure.
    assert q["par_bloc"]["execution"] == "mesure"
    assert q["par_bloc"]["integrite"] == "mesure"


def test_une_mesure_NeoMundi_releve_la_nature_de_son_bloc() -> None:
    """🟢 La contre-épreuve : le bloc des mesures monte quand il y en a.

    ⚠ Sans elle, rien ne distinguerait « ce bloc est toujours faible » de
    « ce bloc est faible **ici** ».
    """
    avec = _entrees(
        manifeste_campagne={
            **_entrees()["manifeste_campagne"],
            "mesures": {"total": 24},
        }
    )
    q = assembler(**avec).pour_restitution()["niveau_de_qualification"]
    assert q["par_bloc"]["mesures_neomundi"] == "mesure"
    # 🔴 Et la nature RETENUE ne monte PAS pour autant : la validite juridique
    # reste `non_evaluable`, et elle est le minimum.
    assert q["nature_retenue"] == "non_evaluable"
    assert "mesures_neomundi" not in q["blocs_limitants"]


def test_un_fournisseur_REEL_change_la_nature_de_son_bloc() -> None:
    """⚠ Le régime est lu, jamais supposé."""
    q = assembler(
        **_entrees(execution={"regime": "reel"})
    ).pour_restitution()["niveau_de_qualification"]
    assert q["par_bloc"]["fournisseur"] == "mesure"
    q = assembler(**_entrees()).pour_restitution()["niveau_de_qualification"]
    assert q["par_bloc"]["fournisseur"] == "synthetique"


# ================================ 3. les refus : jamais une absence pour preuve
def test_un_rapport_SANS_verification_est_refuse() -> None:
    """🔴 Un rapport qui s'auto-déclarerait vérifié présenterait une **absence**
    comme une **preuve**."""
    with pytest.raises(QualificationRefusee, match="verification independante"):
        assembler(**_entrees(rapport_de_verification="   "))


def test_un_rapport_SANS_falsification_est_refuse() -> None:
    """⚠ Un rapport qui ne dit pas ce qu'il a essayé de casser ne dit pas ce
    qu'il vaut."""
    with pytest.raises(QualificationRefusee, match="falsification"):
        assembler(**_entrees(falsifications=[]))


def test_une_entree_VIDE_est_refusee_en_la_NOMMANT() -> None:
    """🔴 Nommer l'entrée manquante, et non rendre un rapport incomplet."""
    for nom in ("manifeste_campagne", "manifeste_dossier", "dataset", "execution"):
        with pytest.raises(QualificationRefusee, match=nom):
            assembler(**_entrees(**{nom: {}}))
    with pytest.raises(QualificationRefusee, match="couverture"):
        assembler(**_entrees(couverture=[]))


# ======================== 4. le rapport publié, et ce qu'il ne cache pas
def test_le_rapport_PUBLIE_ne_presente_aucune_absence_comme_une_preuve() -> None:
    """🔴 Le contrôle le plus important de cette suite."""
    d = json.loads(RAPPORT.read_text(encoding="utf-8"))

    # a. aucune mesure, et la CAUSE est nommee.
    assert d["mesures"]["total"] == 0
    assert "QUOTA" in d["execution"]["pourquoi_aucune_mesure"].upper()
    assert "PAS une observation a zero" in d["mesures"]["ce_que_l_absence_N_EST_PAS"]

    # b. la verification est INDEPENDANTE, et ses NOT TESTED sont comptes a part.
    v = d["verification_independante"]
    assert v["verificateur"] == "neomundi-evidence-verify"
    assert v["fail"] == 0
    assert v["not_tested"] >= 1
    # ⚠ Le nom de la clef porte deja l affirmation ; son TEXTE dit POURQUOI.
    # Chercher le nom dans le texte etait une assertion sur ma propre phrase,
    # et elle a echoue des que la phrase a ete ecrite autrement.
    assert "n a pas pu s exercer" in v["pourquoi_NOT_TESTED_n_est_pas_un_echec"]
    assert "nomme ce qui manque" in v["pourquoi_NOT_TESTED_n_est_pas_un_echec"]

    # c. le taux d echantillonnage porte son DENOMINATEUR.
    ds = d["dataset"]
    assert ds["items_retenus"] == 12
    assert ds["echantillon_de"] == 16558
    assert 0 < ds["taux_d_echantillonnage"] < 1

    # d. la relecture juridique est `non_evaluable`, et ZERO relue.
    rj = d["couverture_reglementaire"]["relecture_juridique"]
    assert rj["relues"] == 0
    assert rj["nature"] == "non_evaluable"

    # e. la nature retenue est la plus faible, et elle est NOMMEE.
    assert d["niveau_de_qualification"]["nature_retenue"] == "non_evaluable"

    # f. aucun gain de temps humain, nulle part.
    brut = RAPPORT.read_text(encoding="utf-8").lower()
    for interdit in ("productivit", "etp libere", "heures evitees", "economie"):
        assert interdit not in brut, interdit

    # 🔴 Et aucun MONTANT autre que zero. ⚠ Mon assertion precedente
    # interdisait le symbole `€` tout court : elle echouait sur « 0 € », qui est
    # une declaration de COUT NUL et non une allegation monetaire. Interdire un
    # symbole n est pas interdire une affirmation.
    montants = re.findall(r"([0-9][0-9\s.,]*)\s*€", brut)
    assert all(m.strip() == "0" for m in montants), montants


def test_la_couverture_distingue_un_CHAMP_absent_d_un_SEUIL_non_atteint() -> None:
    """🟢 Les deux n'appellent pas la même action.

    ⚠ Un rapport qui dirait « 7 preuves manquantes » mêlerait deux causes :
    un champ absent partout se corrige en **mesurant**, un seuil non atteint en
    **élargissant le périmètre**.
    """
    c = json.loads(RAPPORT.read_text(encoding="utf-8"))["couverture_reglementaire"]
    champ = c["preuve_manquante_parce_que_le_CHAMP_est_absent_partout"]
    seuil = c["preuve_manquante_parce_qu_un_SEUIL_n_est_pas_atteint"]
    # 🔴 Les niveaux sont LUS du contrat L3, comme dans le module. Une epreuve
    # qui les retaperait divergerait elle aussi, et un garde-fou du depot
    # mesure precisement cela.
    assert champ + seuil == c["par_niveau"][_niveau("missing")]
    assert champ > 0 and seuil > 0, (champ, seuil)
    assert len(c["partiellement_documentees"]) == c["par_niveau"][
        _niveau("partial")
    ]


def test_les_falsifications_sont_TOUTES_rendues_et_AUCUNE_realisee() -> None:
    """⚠ Et une falsification non réalisée ne **valide** rien."""
    f = json.loads(RAPPORT.read_text(encoding="utf-8"))["falsifications"]
    assert f["tentees"] == 5
    assert f["realisees"] == 0
    assert len(f["detail"]) == 5
    assert "ne VALIDE rien" in f["ce_qu_une_falsification_NON_realisee_n_etablit_PAS"]


def test_le_rapport_se_REGENERE_a_l_identique() -> None:
    """Un rapport reproductible, ou ce n'est pas un artefact."""
    specification = importlib.util.spec_from_file_location(
        "assembler_qualification", RACINE / "scripts" / "assembler_qualification.py"
    )
    assert specification and specification.loader
    module = importlib.util.module_from_spec(specification)
    sys.modules["assembler_qualification"] = module
    specification.loader.exec_module(module)
    assert module.main(["--verifier"]) == 0


# ============================ 5. le contrat declare et le module concordent
def test_le_contrat_DECLARE_et_le_module_portent_le_MEME_domaine() -> None:
    """🔴 Deux domaines fermés du même nom divergeraient, et le jour où ils
    divergent, l'un a raison et personne ne sait lequel."""
    c = json.loads(CONTRAT.read_text(encoding="utf-8"))
    assert c["contrat"] == "neomundi.qualification"
    assert c["version"] == 1
    assert c["les_quatre_natures"]["domaine_ferme"] == list(NATURES)
    # ⚠ Les neuf blocs du contrat, plus la regle qui les gouverne.
    assert len(c["les_neuf_blocs"]) == 10
    assert len(c["refus_obligatoires"]) >= 7
    # 🔴 Et le contrat dit qu il n est PAS `neomundi.restitution-1`.
    assert any("restitution-1" in x for x in c["ce_que_ce_contrat_N_EST_PAS"])


def test_les_controles_ATTENDUS_absents_sont_NOMMES() -> None:
    """⚠ Le rapport de vérification est du **texte** : lire son format est un
    couplage assumé, et ce bloc le rend visible s'il change.
    """
    rendu = assembler(**_entrees()).pour_restitution()
    absents = rendu["verification_independante"]["controles_ATTENDUS_absents"]
    # Un seul controle est fourni dans le jeu minimal : les sept autres manquent.
    assert len(absents) == len(CONTROLES_ATTENDUS) - 1
    assert "integrite interne du ZIP" not in absents

    # 🟢 Et sur le rapport REEL, aucun ne manque.
    reel = json.loads(RAPPORT.read_text(encoding="utf-8"))
    assert reel["verification_independante"]["controles_ATTENDUS_absents"] == []
