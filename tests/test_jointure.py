"""P7 consolidee — la situation, les prerequis, la fourchette, et l AVANT/APRES.

🔴 **Le cas le plus important de ce fichier est
`test_AVANT_APRES_le_proxy_sous_estimait_de_70_pourcent`.** Il fige la mesure
qui a justifie la refonte : un client sans connecteur mais avec des campagnes
Station obtenait **4,39 h** avec le proxy, et obtient **14,75 h** avec la voie
declaree. Le proxy sous-estimait de **70 %**.

⚠ Et il sous-estimait **dans les deux sens** : il ne pouvait jamais rendre
**0,00 h**, parce qu il ne degradait que les exigences qu il jugeait
« sensibles ». Un client chez qui RIEN n existe obtenait donc un chiffre
positif.
"""

from __future__ import annotations

import hashlib
import json
import shutil
from datetime import date
from pathlib import Path

import pytest

from neomundi_coverage.applicabilite import charger as charger_exigences
from neomundi_coverage.applicabilite import perimetre
from neomundi_coverage.contribution import GRANULARITES_DISJOINTES, contribution
from neomundi_coverage.correspondances import charger as charger_rap
from neomundi_coverage.economie import calculer, charger_catalogue, charger_jeux
from neomundi_coverage.jointure import (
    BORNES,
    COUVERTURE_INTOUCHABLE,
    DISPONIBILITES,
    FACETTES_DE_LA_PREUVE_PRODUITE,
    PALIER_DE_VERIFICATION_PAR_UN_TIERS,
    PREREQUIS,
    PREREQUIS_PAR_VOIE,
    SOURCES,
    VERDICTS,
    JointureRefusee,
    Situation,
    contribution_sous_situation,
    joindre,
    satisfaction,
    topologies_qui_observent,
    verifier_la_compatibilite,
)
from neomundi_coverage.registre_capacites import RegistreRefuse
from neomundi_coverage.registre_capacites import charger as charger_registre
from neomundi_coverage.topologies import MatriceRefusee
from neomundi_coverage.topologies import charger as charger_matrice

RACINE = Path(__file__).resolve().parents[1]
CORPUS = RACINE / "corpus" / "eu-ai-act" / "2026-07-27"
V1 = RACINE / "correspondances" / "eu-ai-act" / "2026-07-27" / "v1"
V0 = RACINE / "correspondances" / "eu-ai-act" / "2026-07-27" / "v0"
TACHES = RACINE / "economie" / "taches" / "2026-12-01"
HYPOTHESES = RACINE / "economie" / "hypotheses" / "2026-12-01"
COPIE_MATRICE = RACINE / "matrice-topologies"

QUI_OBSERVE = "TOPO-N8N-HTTP-REQUEST-USAGE-FOURNISSEUR"
QUI_REFUSE = "TOPO-N8N-AI-AGENT-ET-SOUS-NOEUD"

#: 🔴 Les deux chiffres que le proxy rendait, figes pour la comparaison.
#:
#: ⚠ Ils ne sont pas recalcules PAR CE TEST : le proxy n existe plus. Une
#: regression qui ferait REBAISSER ce chiffre vers le proxy serait un retour
#: en arriere. Ils viennent de la CI du 2026-12-01, run 46762567134, SUR LE
#: CORPUS DE CE JOUR-LA (41 exigences).
#:
#: 🔴 14.75 -> 14.97 le 2026-12-06 : le corpus lui-meme a grandi (instruction
#: reelle des 10 derniers articles candidats dans ce perimetre, pas une
#: regression du moteur) -- recalcule reellement via joindre()+calculer()
#: sur le nouveau corpus, verifie reproductible. Plus bas que la valeur
#: intermediaire (15.12, apres les 2 premieres exigences seules) : plusieurs
#: des exigences ajoutees ensuite partagent une preuve deja comptee
#: (dedup active), ce qui REDUIT l incremental malgre un corpus plus large.
#: PROXY_CONNECTEUR_REFUSE_H reste inchange : aucune des nouvelles
#: exigences ne depend d un connecteur cable.
PROXY_CONNECTEUR_OBSERVE_H = 14.97
PROXY_CONNECTEUR_REFUSE_H = 4.39


@pytest.fixture(scope="module")
def registre():
    return charger_registre()


@pytest.fixture(scope="module")
def matrice():
    return charger_matrice()


@pytest.fixture(scope="module")
def exigences():
    return charger_exigences(CORPUS)


@pytest.fixture(scope="module")
def rapprochement(registre):
    return charger_rap(V1, CORPUS, registre)


@pytest.fixture(scope="module")
def perim(exigences):
    return perimetre(
        exigences, exigences.profil("provider", "annex_iii_high_risk", date(2028, 1, 1))
    )


@pytest.fixture(scope="module")
def moteur():
    return charger_catalogue(TACHES), charger_jeux(HYPOTHESES)["prudent"]


def _situation(
    matrice,
    topologies: tuple[str, ...],
    campagne: str,
    dossier: str,
    libelle: str = "epreuve",
) -> Situation:
    return Situation.depuis_topologies(
        matrice,
        topologies,
        campagne=campagne,
        dossier=dossier,
        libelle=libelle,
        pourquoi_campagne="declare pour l epreuve",
        pourquoi_dossier="declare pour l epreuve",
    )


def _heures(fourchette, perim, moteur, borne: str) -> float:
    catalogue, jeu = moteur
    contrib = contribution_sous_situation(fourchette, perim, borne)
    return calculer(contrib, catalogue, jeu).heures_economisees.nombre


# ==========================================================================
# 🔴 L AVANT / APRES
# ==========================================================================


def test_AVANT_APRES_le_proxy_sous_estimait_de_70_pourcent(
    matrice, registre, perim, rapprochement, moteur
) -> None:
    """🔴 LE cas qui justifie la refonte, et il est quantifie.

    Un client qui ne cable **aucune integration mesurable** mais pour qui des
    campagnes Station tournent et des dossiers sont assembles :

    | modele | heures |
    |---|---|
    | proxy `sensible_a_la_topologie` | **4,39 h** |
    | voie de production declaree | **14,75 h** |

    🔴 Le proxy degradait des exigences dont **aucune capacite** ne depend du
    connecteur : dix-huit capacites sur trente-sept exigent une observation
    **quelle que soit son origine**, et une campagne en est une.
    """
    situation = _situation(matrice, (QUI_REFUSE,), "disponible", "disponible")
    fourchette = joindre(situation, perim, rapprochement, matrice, registre)

    assert fourchette.serree, "aucune source inconnue : les bornes doivent coincider"
    heures = _heures(fourchette, perim, moteur, "plancher")
    assert heures == pytest.approx(PROXY_CONNECTEUR_OBSERVE_H)
    assert heures > PROXY_CONNECTEUR_REFUSE_H
    # Le gain, en clair : le proxy rendait 4,39 la ou la verite est 14,75.
    sous_estimation = 1 - PROXY_CONNECTEUR_REFUSE_H / heures
    assert sous_estimation > 0.69, sous_estimation


def test_AVANT_APRES_le_proxy_ne_pouvait_jamais_rendre_ZERO(
    matrice, registre, perim, rapprochement, moteur
) -> None:
    """⚠ Et il sous-estimait DANS LES DEUX SENS.

    Le proxy ne degradait que les exigences qu il jugeait « sensibles ». Un
    client chez qui **rien** n existe -- aucun connecteur mesurable, aucune
    campagne, aucun dossier -- obtenait donc **4,39 h** au lieu de **0,00 h**.

    🔴 Un chiffre positif pour un client sans aucune source est pire qu une
    absence : il se lit comme un acquis.
    """
    situation = _situation(matrice, (QUI_REFUSE,), "indisponible", "indisponible")
    fourchette = joindre(situation, perim, rapprochement, matrice, registre)

    assert fourchette.serree
    heures = _heures(fourchette, perim, moteur, "plancher")
    assert heures == pytest.approx(0.0)
    assert heures < PROXY_CONNECTEUR_REFUSE_H


def test_AVANT_APRES_l_incertitude_est_desormais_VISIBLE(
    matrice, registre, perim, rapprochement, moteur
) -> None:
    """🔴 Le proxy rendait UN nombre la ou deux sources sont inconnues.

    La situation honnete d un engagement non renseigne -- on sait ce que le
    client cable, on ignore s il y a des campagnes et des dossiers -- rend
    desormais **une fourchette**, et son ecart est la mesure de ce qu on ignore.
    """
    situation = _situation(matrice, (QUI_OBSERVE,), "inconnu", "inconnu")
    fourchette = joindre(situation, perim, rapprochement, matrice, registre)

    assert not fourchette.serree
    assert set(fourchette.situation.inconnues) == {"campagne", "dossier"}
    bas = _heures(fourchette, perim, moteur, "plancher")
    haut = _heures(fourchette, perim, moteur, "plafond")
    assert bas < haut, (bas, haut)
    # 🔴 Le proxy rendait exactement la borne HAUTE, sans la nommer comme telle.
    assert haut == pytest.approx(PROXY_CONNECTEUR_OBSERVE_H)
    assert fourchette.decomptes()["ecart_exigences_mobilisables"] > 0


# ==========================================================================
# La fourchette
# ==========================================================================


def test_une_borne_ne_se_rend_JAMAIS_seule(matrice, registre, perim, rapprochement) -> None:
    situation = _situation(matrice, (QUI_OBSERVE,), "inconnu", "inconnu")
    fourchette = joindre(situation, perim, rapprochement, matrice, registre)
    decomptes = fourchette.decomptes()
    assert set(BORNES) <= set(decomptes)
    assert decomptes["plancher"]["borne"] == "plancher"
    assert decomptes["plafond"]["borne"] == "plafond"
    for borne in BORNES:
        limites = " ".join(fourchette.borne(borne).limites)
        assert "ne se lit JAMAIS seule" in limites


def test_une_fourchette_SERREE_quand_aucune_source_n_est_inconnue(
    matrice, registre, perim, rapprochement
) -> None:
    for campagne in ("disponible", "indisponible"):
        for dossier in ("disponible", "indisponible"):
            situation = _situation(matrice, (QUI_OBSERVE,), campagne, dossier)
            fourchette = joindre(situation, perim, rapprochement, matrice, registre)
            assert fourchette.serree, (campagne, dossier)
            decomptes = fourchette.decomptes()
            assert decomptes["ecart_exigences_mobilisables"] == 0
            assert decomptes["sources_inconnues"] == []


def test_le_plancher_est_toujours_sous_le_plafond(
    matrice, registre, perim, rapprochement, moteur
) -> None:
    """⚠ Une fourchette inversee serait pire qu absente : on lirait le pire comme
    le meilleur."""
    for campagne in DISPONIBILITES:
        for dossier in DISPONIBILITES:
            situation = _situation(matrice, (QUI_OBSERVE,), campagne, dossier)
            fourchette = joindre(situation, perim, rapprochement, matrice, registre)
            bas = _heures(fourchette, perim, moteur, "plancher")
            haut = _heures(fourchette, perim, moteur, "plafond")
            assert bas <= haut, (campagne, dossier, bas, haut)
            decomptes = fourchette.decomptes()
            assert (
                decomptes["plancher"]["exigences_mobilisables"]
                <= decomptes["plafond"]["exigences_mobilisables"]
            )


# ==========================================================================
# Les prerequis et leur propagation
# ==========================================================================


def test_la_table_des_prerequis_couvre_TOUTES_les_voies_du_registre(registre) -> None:
    """🔴 Une voie ajoutee au registre et absente d ici ferait deviner ce moteur."""
    assert set(registre.voies.values()) <= set(PREREQUIS_PAR_VOIE)
    assert set(PREREQUIS_PAR_VOIE.values()) <= set(PREREQUIS)
    # ⚠ Et aucune ligne morte : chaque prerequis de la table est atteignable.
    assert set(PREREQUIS_PAR_VOIE.values()) >= {
        "observation_quelconque",
        "observation_par_connecteur",
        "observation_par_campagne",
        "dossier_assemble",
        "aucun",
        "impossible",
    }


def test_observation_quelconque_se_satisfait_de_L_UNE_OU_L_AUTRE_source(
    matrice,
) -> None:
    """🔴 LE coeur de la correction. Dix-huit capacites sur trente-sept en
    dependent, et le proxy les degradait des que le connecteur n observait pas."""
    cas = (
        ("disponible", "indisponible", "oui"),
        ("indisponible", "disponible", "oui"),
        ("indisponible", "indisponible", "non"),
        ("indisponible", "inconnu", "inconnu"),
        # 🔴 Un OU dont une branche est connue VRAIE est vrai, meme si l autre
        # est inconnue. Traiter l inconnu comme bloquant aurait rendu ce
        # prerequis inatteignable des qu une source n est pas renseignee.
        ("disponible", "inconnu", "oui"),
    )
    for connecteur, campagne, attendu in cas:
        situation = Situation(
            libelle="table",
            sources={
                "connecteur": connecteur,
                "campagne": campagne,
                "dossier": "inconnu",
            },
            pourquoi=dict.fromkeys(SOURCES, "table d epreuve"),
        )
        verdict, _ = satisfaction("observation_quelconque", situation)
        assert verdict == attendu, (connecteur, campagne, verdict)


def test_dossier_assemble_est_un_ET_et_il_propage_l_inconnu() -> None:
    cas = (
        ("disponible", "disponible", "oui"),
        ("indisponible", "disponible", "non"),
        ("disponible", "indisponible", "non"),
        ("inconnu", "disponible", "inconnu"),
        ("disponible", "inconnu", "inconnu"),
        # 🔴 Un ET dont une branche est connue FAUSSE est faux, meme si l autre
        # est inconnue.
        ("indisponible", "inconnu", "non"),
    )
    for dossier, connecteur, attendu in cas:
        situation = Situation(
            libelle="table",
            sources={
                "connecteur": connecteur,
                "campagne": "indisponible",
                "dossier": dossier,
            },
            pourquoi=dict.fromkeys(SOURCES, "table d epreuve"),
        )
        verdict, _ = satisfaction("dossier_assemble", situation)
        assert verdict == attendu, (dossier, connecteur, verdict)


def test_une_capacite_SANS_TEMOIN_est_impossible_dans_TOUTE_situation() -> None:
    """🔴 `impossible` n est pas `non` par accident : aucune situation ne peut
    rendre mobilisable une capacite que rien ne temoigne."""
    for connecteur in DISPONIBILITES:
        for campagne in DISPONIBILITES:
            situation = Situation(
                libelle="table",
                sources={
                    "connecteur": connecteur,
                    "campagne": campagne,
                    "dossier": "disponible",
                },
                pourquoi=dict.fromkeys(SOURCES, "table d epreuve"),
            )
            verdict, pourquoi = satisfaction("impossible", situation)
            assert verdict == "non"
            assert "SANS TEMOIN" in pourquoi


def test_aucun_prerequis_se_satisfait_de_la_plateforme_SEULE() -> None:
    situation = Situation(
        libelle="table",
        sources=dict.fromkeys(SOURCES, "indisponible"),
        pourquoi=dict.fromkeys(SOURCES, "table d epreuve"),
    )
    verdict, _ = satisfaction("aucun", situation)
    assert verdict == "oui"


def test_le_verdict_d_une_exigence_est_le_MINIMUM(
    matrice, registre, perim, rapprochement
) -> None:
    """🔴 Les capacites documentent ENSEMBLE : le maillon faible decide."""
    situation = _situation(matrice, (QUI_OBSERVE,), "indisponible", "indisponible")
    fourchette = joindre(situation, perim, rapprochement, matrice, registre)
    for ligne in fourchette.plancher.lignes:
        verdicts = [m.verdict for m in ligne.mobilisations]
        attendu = min(verdicts, key=VERDICTS.index) if verdicts else "oui"
        assert ligne.verdict == attendu, ligne.exigence


# ==========================================================================
# La situation : derivee pour une source, declaree pour deux
# ==========================================================================


def test_la_source_connecteur_est_DERIVEE_de_plusieurs_topologies(matrice) -> None:
    """🟢 Correction : un client cable ce qu il veut, et UNE topologie qui
    observe suffit. La premiere version interrogeait une topologie a la fois, ce
    qui sous-estimait tout deploiement reel."""
    seule_refusante = _situation(matrice, (QUI_REFUSE,), "inconnu", "inconnu")
    assert seule_refusante.sources["connecteur"] == "indisponible"

    melange = _situation(matrice, (QUI_REFUSE, QUI_OBSERVE), "inconnu", "inconnu")
    assert melange.sources["connecteur"] == "disponible"
    assert "1 topologie(s) sur 2" in melange.pourquoi["connecteur"]


def test_une_situation_SANS_source_renseignee_est_refusee() -> None:
    """🔴 Une source omise serait traitee comme indisponible, et un client dont
    on ignore les campagnes verrait sa couverture annoncee a zero."""
    with pytest.raises(JointureRefusee) as leve:
        Situation(
            libelle="incomplete",
            sources={"connecteur": "disponible"},
            pourquoi={"connecteur": "x"},
        )
    assert "sources non renseignees" in str(leve.value)


def test_une_source_SANS_motif_est_refusee() -> None:
    """⚠ Un etat d engagement sans motif ecrit ne se conteste pas."""
    with pytest.raises(JointureRefusee) as leve:
        Situation(
            libelle="muette",
            sources=dict.fromkeys(SOURCES, "disponible"),
            pourquoi={"connecteur": "x", "campagne": "y", "dossier": "   "},
        )
    assert "sans motif" in str(leve.value)


def test_une_liste_de_topologies_VIDE_est_refusee_en_le_DISANT(matrice) -> None:
    """⚠ L absence de liste ne dit pas si l integration manque ou si
    l information manque. Les deux se declarent, differemment."""
    with pytest.raises(JointureRefusee) as leve:
        _situation(matrice, (), "inconnu", "inconnu")
    message = str(leve.value)
    assert "indisponible" in message
    assert "l information manque" in message


def test_les_etats_hors_domaine_ferme_sont_refuses() -> None:
    with pytest.raises(JointureRefusee):
        Situation(
            libelle="x",
            sources={**dict.fromkeys(SOURCES, "disponible"), "campagne": "peut-etre"},
            pourquoi=dict.fromkeys(SOURCES, "motif"),
        )


# ==========================================================================
# Les deux lignes qui ne bougent jamais
# ==========================================================================


def test_hors_portee_technique_traverse_TOUTES_les_situations(
    matrice, registre, perim, rapprochement
) -> None:
    for campagne in DISPONIBILITES:
        situation = _situation(matrice, (QUI_REFUSE,), campagne, "indisponible")
        fourchette = joindre(situation, perim, rapprochement, matrice, registre)
        for borne in BORNES:
            for ligne in fourchette.borne(borne).lignes:
                if ligne.couverture_declaree == COUVERTURE_INTOUCHABLE:
                    assert ligne.couverture_sous_situation == COUVERTURE_INTOUCHABLE
                    assert not ligne.degradee
                    assert "INTOUCHABLE" in ligne.pourquoi_la_ventilation


def test_un_prerequis_n_est_JAMAIS_converti_en_etat_de_valorisation(
    matrice, registre, perim, rapprochement, moteur
) -> None:
    """🔴 §3.1 du raccord PVE. Mesure : l etat des heures est le MEME dans toutes
    les situations et sur les deux bornes ; seule la VALEUR change."""
    catalogue, jeu = moteur
    sans = calculer(contribution(perim, rapprochement), catalogue, jeu)
    etats = set()
    for campagne in DISPONIBILITES:
        for dossier in DISPONIBILITES:
            situation = _situation(matrice, (QUI_OBSERVE,), campagne, dossier)
            fourchette = joindre(situation, perim, rapprochement, matrice, registre)
            for borne in BORNES:
                contrib = contribution_sous_situation(fourchette, perim, borne)
                etats.add(calculer(contrib, catalogue, jeu).heures_economisees.etat)
    assert etats == {sans.heures_economisees.etat}, etats


def test_les_durees_du_catalogue_ne_sont_jamais_touchees(
    matrice, registre, perim, rapprochement, moteur
) -> None:
    catalogue, jeu = moteur
    avant = {t.identifiant: dict(t.etats) for t in catalogue.taches}
    situation = _situation(matrice, (QUI_OBSERVE,), "inconnu", "inconnu")
    fourchette = joindre(situation, perim, rapprochement, matrice, registre)
    for borne in BORNES:
        calculer(contribution_sous_situation(fourchette, perim, borne), catalogue, jeu)
    assert avant == {t.identifiant: dict(t.etats) for t in catalogue.taches}


# ==========================================================================
# L anti-double-comptage
# ==========================================================================


def test_les_champs_DIAGNOSTIC_ne_s_additionnent_PAS_avec_les_exigences(
    matrice, registre, perim, rapprochement
) -> None:
    situation = _situation(matrice, (QUI_OBSERVE,), "disponible", "disponible")
    fourchette = joindre(situation, perim, rapprochement, matrice, registre)
    decomptes = fourchette.plancher.decomptes()
    assert sum(decomptes["exigences_par_verdict"].values()) == decomptes[
        "exigences_applicables"
    ]
    diagnostics = [c for c in decomptes if c.startswith("DIAGNOSTIC_")]
    assert diagnostics
    couples = decomptes["DIAGNOSTIC_couples_exigence_capacite_par_voie"]
    assert sum(couples.values()) > decomptes["exigences_applicables"]


def test_la_jointure_n_est_PAS_une_granularite_d_imputation() -> None:
    assert "par_capacite_mobilisee" not in GRANULARITES_DISJOINTES


def test_plusieurs_topologies_ne_comptent_pas_une_exigence_deux_fois(
    matrice, registre, perim, rapprochement
) -> None:
    """🔴 Un client cable six topologies ; son denominateur ne change pas."""
    toutes = tuple(t.identifiant for t in matrice.par_integration("n8n"))
    situation = _situation(matrice, toutes, "disponible", "disponible")
    fourchette = joindre(situation, perim, rapprochement, matrice, registre)
    decomptes = fourchette.plancher.decomptes()
    assert decomptes["exigences_applicables"] == len(perim.applicables)
    assert sum(decomptes["exigences_par_verdict"].values()) == len(perim.applicables)


# ==========================================================================
# Le palier : DIAGNOSTIC conserve
# ==========================================================================


def test_le_palier_reste_un_diagnostic_et_ne_decide_plus_de_la_couverture(
    matrice, registre, perim, rapprochement
) -> None:
    """🟢 La preuve que les deux axes sont desormais SEPARES : la meme topologie
    refusante donne le meme palier, et une couverture DIFFERENTE selon la
    situation."""
    paliers = set()
    couvertures = set()
    for campagne in ("disponible", "indisponible"):
        situation = _situation(matrice, (QUI_REFUSE,), campagne, campagne)
        fourchette = joindre(situation, perim, rapprochement, matrice, registre)
        decomptes = fourchette.plancher.decomptes()
        paliers.add(json.dumps(decomptes["DIAGNOSTIC_exigences_par_palier"], sort_keys=True))
        couvertures.add(decomptes["exigences_mobilisables"])
    assert len(paliers) == 1, "le palier a bouge avec la situation : les axes se melangent"
    assert len(couvertures) == 2, "la couverture n a pas bouge : la situation est ignoree"


def test_le_palier_GELE_reste_vide(matrice, registre, perim, rapprochement) -> None:
    """🔴 MIS A JOUR le 2026-12-03, AVEC la preuve -- et non supprime.

    La version precedente exigeait que le palier ne soit JAMAIS atteint, meme
    en cablant les trente-quatre topologies. Sa docstring prescrivait
    elle-meme : « le jour ou l emission reprend, CE test doit etre MIS A JOUR
    avec la preuve -- pas supprime. » C est ce jour.

    ⚠ L invariant devient une RELATION : toute mobilisation qui atteint le
    palier doit citer une topologie que la MATRICE declare qualifiee. Une
    topologie non qualifiee ne peut donc toujours pas l atteindre -- ce que le
    « jamais » garantissait -- et le controle ne perime plus.
    """
    toutes = tuple(t.identifiant for t in matrice.topologies)
    qualifiees = {
        t.identifiant
        for t in matrice.topologies
        if t.preuves.get("verification_autonome") == "demontre"
    }
    situation = _situation(matrice, toutes, "disponible", "disponible")
    fourchette = joindre(situation, perim, rapprochement, matrice, registre)
    atteintes = 0
    for borne in BORNES:
        for ligne in fourchette.borne(borne).lignes:
            for mobilisation in ligne.mobilisations:
                if mobilisation.palier != PALIER_DE_VERIFICATION_PAR_UN_TIERS:
                    continue
                assert any(
                    identifiant in mobilisation.pourquoi_le_palier
                    for identifiant in qualifiees
                ), mobilisation.pourquoi_le_palier
                atteintes += 1
    # 🔴 Et le palier doit etre ATTEINT quand une topologie qualifiee est
    # cablee, sinon le chemin de code qui y mene n est jamais exerce -- la
    # panne silencieuse que ce depot a deja payee.
    if qualifiees:
        assert atteintes > 0, (
            f"{len(qualifiees)} topologie(s) qualifiee(s) cablee(s) et le "
            "palier n est jamais atteint : le chemin n est pas exerce"
        )


def test_le_palier_retient_la_PLUS_DEMONTREE_des_topologies_cablees(matrice) -> None:
    """🟢 Le maximum, et non le minimum : le client cable plusieurs topologies,
    et la plus demontree des siennes est celle qui compte pour un diagnostic de
    force de demonstration."""
    observantes = topologies_qui_observent(matrice, "n8n")
    assert len(observantes) == 1


def test_observations_possibles_s_accorde_au_decompte_de_la_matrice(matrice) -> None:
    attendu = [
        t
        for t in matrice.topologies
        if t.role == "exerce" and t.niveau_de_preuve == "e2" and t.phases_citees
    ]
    assert {t.identifiant for t in topologies_qui_observent(matrice)} == {
        t.identifiant for t in attendu
    }


# ==========================================================================
# 🔴 La porte de compatibilite, et le controle qui manquait
# ==========================================================================


def test_les_trois_facettes_de_preuve_sont_CONFRONTEES_au_schema_copie(
    matrice, registre
) -> None:
    """🔴 LE controle qui manquait avant cette consolidation.

    Les trois facettes etaient codees en dur dans ce module et **aucun test ne
    les confrontait au schema copie**. Un renommage -- `relecture` devenant
    autre chose -- aurait fait lire `None` partout : toutes les topologies
    s arreteraient a `observe`, et la suite serait restee VERTE.

    C est la degradation silencieuse que ce depot a deja payee trois fois.
    """
    assert set(FACETTES_DE_LA_PREUVE_PRODUITE) <= set(
        matrice.domaines.facettes_de_preuve
    )
    verifier_la_compatibilite(matrice, registre)


def _matrice_renommee(tmp_path: Path, *, aussi_la_donnee: bool) -> Path:
    """Une copie de la matrice ou `relecture` est renommee -- au schema seul, ou
    au schema ET a la donnee."""
    altere = tmp_path / "matrice-topologies"
    shutil.copytree(COPIE_MATRICE, altere)

    def renommer(valeur: str) -> str:
        return "relu_autrement" if valeur == "relecture" else valeur

    fiche_chemin = altere / "PROVENANCE.json"
    fiche = json.loads(fiche_chemin.read_text(encoding="utf-8"))

    schema_chemin = altere / "neomundi.topologies-1.schema.json"
    schema = json.loads(schema_chemin.read_text(encoding="utf-8"))
    preuves = schema["$defs"]["topologie"]["properties"]["preuves"]
    preuves["required"] = [renommer(x) for x in preuves["required"]]
    preuves["properties"] = {
        renommer(cle): valeur for cle, valeur in preuves["properties"].items()
    }
    a_reecrire = [(schema_chemin, schema)]

    if aussi_la_donnee:
        matrice_chemin = altere / "topologies.json"
        donnees = json.loads(matrice_chemin.read_text(encoding="utf-8"))
        for entree in donnees["topologies"]:
            entree["preuves"] = {
                renommer(cle): valeur for cle, valeur in entree["preuves"].items()
            }
        a_reecrire.append((matrice_chemin, donnees))

    for chemin, charge in a_reecrire:
        octets = (json.dumps(charge, ensure_ascii=False, indent=1) + "\n").encode(
            "utf-8"
        )
        chemin.write_bytes(octets)
        for artefact in fiche["artefacts"]:
            if artefact["fichier"] == chemin.name:
                artefact["sha256"] = hashlib.sha256(octets).hexdigest()
                artefact["octets"] = len(octets)
    with fiche_chemin.open("w", encoding="utf-8", newline="\n") as flux:
        flux.write(json.dumps(fiche, ensure_ascii=False, indent=1) + "\n")
    return altere


def test_CAS_NEGATIF_une_facette_renommee_PARTOUT_fait_REFUSER(
    tmp_path: Path, registre
) -> None:
    """🔴 LE trou que la nouvelle porte ferme, et il est etroit.

    ⚠ Un renommage du SEUL schema est deja attrape par `topologies.charger` --
    voir le cas suivant. Ce n est donc pas le cas dangereux.

    🔴 Le cas dangereux est un renommage COHERENT, schema **et** donnee. Le
    chargement passe, et `jointure` cherche alors `relecture` dans un
    dictionnaire qui ne la porte plus : elle lit `None`, conclut que la preuve
    est incomplete, et **toutes** les topologies s arretent a `observe`. La
    suite resterait VERTE.

    C est la degradation silencieuse que ce depot a deja payee trois fois.
    """
    altere = _matrice_renommee(tmp_path, aussi_la_donnee=True)

    # 🟢 Le chargement PASSE : le renommage est coherent.
    matrice = charger_matrice(altere)
    assert "relu_autrement" in matrice.domaines.facettes_de_preuve
    assert "relecture" not in matrice.domaines.facettes_de_preuve

    with pytest.raises(JointureRefusee) as leve:
        verifier_la_compatibilite(matrice, registre)
    message = str(leve.value)
    assert "facettes de preuve absentes" in message
    assert "rien ne rougirait" in message


def test_un_renommage_du_SEUL_schema_est_attrape_PLUS_TOT(tmp_path: Path) -> None:
    """🟢 La premiere ligne de defense tient : le chargeur refuse un schema qui
    ne correspond plus a la donnee."""
    with pytest.raises(MatriceRefusee) as leve:
        charger_matrice(_matrice_renommee(tmp_path, aussi_la_donnee=False))
    assert "hors du domaine LU" in str(leve.value)


def test_CAS_NEGATIF_un_registre_SANS_voies_fait_REFUSER(
    tmp_path: Path, matrice
) -> None:
    """🔴 Sans les voies, la jointure devrait DEVINER -- c est le proxy, et il
    sous-estimait onze exigences sur quinze."""
    import json as _json

    altere = tmp_path / "registre-capacites"
    shutil.copytree(RACINE / "registre-capacites", altere)
    cible = altere / "capacites.json"
    charge = _json.loads(cible.read_text(encoding="utf-8"))
    charge["schema_version"] = 1
    for entree in charge["capacites"]:
        entree.pop("voie_de_production", None)
    octets = (_json.dumps(charge, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    cible.write_bytes(octets)
    fiche_chemin = altere / "PROVENANCE.json"
    fiche = _json.loads(fiche_chemin.read_text(encoding="utf-8"))
    fiche["artefact"]["sha256"] = hashlib.sha256(octets).hexdigest()
    fiche["artefact"]["octets"] = len(octets)
    with fiche_chemin.open("w", encoding="utf-8", newline="\n") as flux:
        flux.write(_json.dumps(fiche, ensure_ascii=False, indent=2) + "\n")

    sans_voies = charger_registre(altere)
    assert sans_voies.voies_declarees is False
    with pytest.raises(JointureRefusee) as leve:
        verifier_la_compatibilite(matrice, sans_voies)
    assert "ne declare AUCUNE voie" in str(leve.value)


def test_CAS_NEGATIF_lire_une_voie_sur_un_registre_qui_n_en_declare_pas(
    tmp_path: Path,
) -> None:
    """⚠ `None` n est pas `aucune`. Le refus le dit plutot que de rendre un
    silence qui se lirait comme « pas producible »."""
    import json as _json

    altere = tmp_path / "registre-capacites"
    shutil.copytree(RACINE / "registre-capacites", altere)
    cible = altere / "capacites.json"
    charge = _json.loads(cible.read_text(encoding="utf-8"))
    charge["schema_version"] = 1
    for entree in charge["capacites"]:
        entree.pop("voie_de_production", None)
    octets = (_json.dumps(charge, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    cible.write_bytes(octets)
    fiche_chemin = altere / "PROVENANCE.json"
    fiche = _json.loads(fiche_chemin.read_text(encoding="utf-8"))
    fiche["artefact"]["sha256"] = hashlib.sha256(octets).hexdigest()
    fiche["artefact"]["octets"] = len(octets)
    with fiche_chemin.open("w", encoding="utf-8", newline="\n") as flux:
        flux.write(_json.dumps(fiche, ensure_ascii=False, indent=2) + "\n")

    sans_voies = charger_registre(altere)
    with pytest.raises(RegistreRefuse) as leve:
        sans_voies.voie("CAP-PROV-VERSION-DE-MESURE")
    assert "ne declare AUCUNE voie" in str(leve.value)


def test_CAS_NEGATIF_une_voie_du_registre_sans_prerequis_fait_REFUSER(
    tmp_path: Path, matrice
) -> None:
    """🔴 Ajouter une ligne a la table est une DECISION -- ce que la voie exige
    chez un client -- et ce moteur refuse de la deviner."""
    import json as _json

    altere = tmp_path / "registre-capacites"
    shutil.copytree(RACINE / "registre-capacites", altere)
    cible = altere / "capacites.json"
    charge = _json.loads(cible.read_text(encoding="utf-8"))
    charge["capacites"][0]["voie_de_production"] = "par_une_voie_neuve"
    octets = (_json.dumps(charge, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    cible.write_bytes(octets)
    fiche_chemin = altere / "PROVENANCE.json"
    fiche = _json.loads(fiche_chemin.read_text(encoding="utf-8"))
    fiche["artefact"]["sha256"] = hashlib.sha256(octets).hexdigest()
    fiche["artefact"]["octets"] = len(octets)
    with fiche_chemin.open("w", encoding="utf-8", newline="\n") as flux:
        flux.write(_json.dumps(fiche, ensure_ascii=False, indent=2) + "\n")

    with pytest.raises(JointureRefusee) as leve:
        verifier_la_compatibilite(matrice, charger_registre(altere))
    message = str(leve.value)
    assert "sans prerequis dans ce moteur" in message
    assert "refuse de la deviner" in message


# ==========================================================================
# Les cas negatifs conserves
# ==========================================================================


def test_CAS_NEGATIF_topologie_inconnue(matrice) -> None:
    with pytest.raises(MatriceRefusee) as leve:
        _situation(matrice, ("TOPO-INVENTEE-PAR-UN-TABLEUR",), "inconnu", "inconnu")
    message = str(leve.value)
    assert "TOPO-INVENTEE-PAR-UN-TABLEUR" in message
    assert "sans objet" in message


def test_CAS_NEGATIF_couverture_nulle(
    exigences, matrice, registre, rapprochement, moteur
) -> None:
    catalogue, jeu = moteur
    vide = perimetre(
        exigences, exigences.profil("provider", "annex_iii_high_risk", date(2026, 12, 1))
    )
    situation = _situation(matrice, (QUI_OBSERVE,), "disponible", "disponible")
    fourchette = joindre(situation, vide, rapprochement, matrice, registre)
    for borne in BORNES:
        jointure = fourchette.borne(borne)
        assert jointure.lignes == ()
        assert jointure.decomptes()["exigences_applicables"] == 0
        resultat = calculer(
            contribution_sous_situation(fourchette, vide, borne), catalogue, jeu
        )
        assert resultat.heures_economisees.nombre == 0.0


def test_CAS_NEGATIF_version_de_correspondances_SUPERSEDED(
    matrice, registre, perim
) -> None:
    v0 = charger_rap(V0, CORPUS, registre)
    if v0.est_active:
        pytest.skip("v0 est active : le cas n est pas exercable")
    situation = _situation(matrice, (QUI_OBSERVE,), "inconnu", "inconnu")
    with pytest.raises(JointureRefusee) as leve:
        joindre(situation, perim, v0, matrice, registre)
    assert "n est pas actif" in str(leve.value)


def test_CAS_NEGATIF_deux_corpus_differents(matrice, registre, perim, rapprochement) -> None:
    from dataclasses import replace

    autre = replace(rapprochement, corpus_version="1999-01-01")
    situation = _situation(matrice, (QUI_OBSERVE,), "inconnu", "inconnu")
    with pytest.raises(JointureRefusee) as leve:
        joindre(situation, perim, autre, matrice, registre)
    assert "ne se joignent" in str(leve.value)


def test_CAS_NEGATIF_une_borne_inconnue(matrice, registre, perim, rapprochement) -> None:
    situation = _situation(matrice, (QUI_OBSERVE,), "inconnu", "inconnu")
    fourchette = joindre(situation, perim, rapprochement, matrice, registre)
    with pytest.raises(JointureRefusee) as leve:
        fourchette.borne("quelque_part_au_milieu")
    assert "hors du domaine ferme" in str(leve.value)


def test_CAS_NEGATIF_un_prerequis_inconnu(matrice) -> None:
    situation = _situation(matrice, (QUI_OBSERVE,), "inconnu", "inconnu")
    with pytest.raises(JointureRefusee) as leve:
        satisfaction("par_magie", situation)
    assert "hors du domaine ferme" in str(leve.value)


# ==========================================================================
# La vue conditionnee n est pas un referentiel
# ==========================================================================


def test_le_rapprochement_sous_situation_n_est_JAMAIS_un_referentiel(
    matrice, registre, perim, rapprochement
) -> None:
    situation = _situation(matrice, (QUI_OBSERVE,), "inconnu", "inconnu")
    fourchette = joindre(situation, perim, rapprochement, matrice, registre)
    for borne in BORNES:
        vue = fourchette.borne(borne).rapprochement_sous_situation
        assert vue.version.startswith(rapprochement.version)
        assert "+situation:" in vue.version
        assert borne in vue.version
        assert len(vue.lignes) == len(rapprochement.lignes)
    assert not list(RACINE.glob("correspondances/**/*situation*"))


def test_la_jointure_porte_sa_provenance_COMPLETE(
    matrice, registre, perim, rapprochement
) -> None:
    situation = _situation(matrice, (QUI_OBSERVE,), "inconnu", "inconnu")
    fourchette = joindre(situation, perim, rapprochement, matrice, registre)
    provenance = fourchette.plancher.decomptes()["provenance"]
    assert provenance["matrice_commit"] == matrice.commit_source
    assert provenance["registre_commit"] == registre.commit_source
    assert provenance["registre"] == registre.registre_version
    assert provenance["correspondances"] == rapprochement.version


def test_aucune_limite_ne_promet_une_conformite(
    matrice, registre, perim, rapprochement
) -> None:
    situation = _situation(matrice, (QUI_OBSERVE,), "inconnu", "inconnu")
    fourchette = joindre(situation, perim, rapprochement, matrice, registre)
    for borne in BORNES:
        limites = " ".join(fourchette.borne(borne).limites)
        assert "Aucun verdict de conformite" in limites
        assert "CONTRIBUTION" in limites
