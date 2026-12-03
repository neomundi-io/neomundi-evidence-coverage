"""Le corpus de conformite de `neomundi.topologies-raccord/1`, APRES consolidation.

## 🟢 Ce depot reste le premier implementeur -- et la consolidation l a RENFORCE

Les dix refus sont **LUS** du contrat copie, jamais retapes : un onzieme refus
ajoute au contrat et non eprouve fait rougir
`test_chaque_refus_du_contrat_est_EPROUVE_un_par_un`.

🔴 **Et deux refus sont desormais tenus plus serre qu avant :**

| refus | avant | apres |
|---|---|---|
| `REFUS-INCONNU-COMPTE-COMME-COUVERT` | une topologie `non_teste` apportait zero | **l inconnu d une SOURCE produit une fourchette**, et aucune borne ne se rend seule |
| `REFUS-DENOMINATEUR-IMPLICITE` | les effectifs etaient rendus | **la fourchette rend l ECART**, donc ce qu on ignore est chiffre |

⚠ Et le contrat lui-meme a gagne la trace de son premier echec : la
contre-preuve du §denominateur a rougi, et c est la regle du moteur qui a ete
refondue.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any

import pytest

from neomundi_coverage.applicabilite import charger as charger_exigences
from neomundi_coverage.applicabilite import perimetre
from neomundi_coverage.correspondances import charger as charger_rap
from neomundi_coverage.economie import calculer, charger_catalogue, charger_jeux
from neomundi_coverage.jointure import (
    BORNES,
    COUVERTURE_INTOUCHABLE,
    DISPONIBILITES,
    PALIER_DE_VERIFICATION_PAR_UN_TIERS,
    PALIERS_EXCLUS_DU_MINIMUM,
    PREREQUIS_PAR_VOIE,
    SOURCES,
    Situation,
    contribution_sous_situation,
    joindre,
)
from neomundi_coverage.registre_capacites import charger as charger_registre
from neomundi_coverage.topologies import charger as charger_matrice

RACINE = Path(__file__).resolve().parents[1]
CORPUS = RACINE / "corpus" / "eu-ai-act" / "2026-07-27"
V1 = RACINE / "correspondances" / "eu-ai-act" / "2026-07-27" / "v1"
TACHES = RACINE / "economie" / "taches" / "2026-12-01"
HYPOTHESES = RACINE / "economie" / "hypotheses" / "2026-12-01"
SORTIE = RACINE / "jointure" / "eu-ai-act" / "2026-12-02" / "jointure.json"

QUI_OBSERVE = "TOPO-N8N-HTTP-REQUEST-USAGE-FOURNISSEUR"
QUI_REFUSE = "TOPO-N8N-AI-AGENT-ET-SOUS-NOEUD"


@pytest.fixture(scope="module")
def matrice():
    return charger_matrice()


@pytest.fixture(scope="module")
def contrat(matrice) -> dict[str, Any]:
    """🔴 LU de la copie, jamais retape."""
    return matrice.raccord


@pytest.fixture(scope="module")
def registre():
    return charger_registre()


@pytest.fixture(scope="module")
def chaine(registre):
    exigences = charger_exigences(CORPUS)
    rapprochement = charger_rap(V1, CORPUS, registre)
    perim = perimetre(
        exigences, exigences.profil("provider", "annex_iii_high_risk", date(2028, 1, 1))
    )
    return (
        perim,
        rapprochement,
        charger_catalogue(TACHES),
        charger_jeux(HYPOTHESES)["prudent"],
    )


def _situation(matrice, topologies, campagne, dossier, libelle="conformite"):
    return Situation.depuis_topologies(
        matrice,
        topologies,
        campagne=campagne,
        dossier=dossier,
        libelle=libelle,
        pourquoi_campagne="declare pour le corpus de conformite",
        pourquoi_dossier="declare pour le corpus de conformite",
    )


REFUS_EPROUVES: tuple[str, ...] = (
    "REFUS-COUVERTURE-DOCUMENTAIRE-COMME-CONFORMITE",
    "REFUS-DENOMINATEUR-IMPLICITE",
    "REFUS-INCONNU-COMPTE-COMME-COUVERT",
    "REFUS-EXTRAPOLATION-DE-TOPOLOGIE",
    "REFUS-E2-COMME-VERIFIABILITE-AUTONOME",
    "REFUS-REFUS-COMPTE-COMME-COUVERTURE",
    "REFUS-DOUBLE-COMPTAGE-DE-TOPOLOGIE",
    "REFUS-COUVERTURE-SANS-TOPOLOGIE-NOMMEE",
    "REFUS-SECOND-CATALOGUE",
    "REFUS-LIEN-VIF-SUPPOSE",
)


def test_chaque_refus_du_contrat_est_EPROUVE_un_par_un(contrat) -> None:
    """🔴 LE controle qui garde les controles."""
    au_contrat = tuple(r["id"] for r in contrat["refus_obligatoires"])
    assert au_contrat == REFUS_EPROUVES, set(au_contrat) ^ set(REFUS_EPROUVES)


def test_le_contrat_porte_la_trace_de_son_PREMIER_ECHEC(contrat) -> None:
    """🟢 La contre-preuve du §denominateur a ROUGI, et le contrat le dit.

    ⚠ Une contre-preuve qui n a jamais rougi n a jamais rien garde.
    """
    limites = " ".join(contrat["limites"])
    assert "PREMIER IMPLEMENTEUR" in limites
    assert "contre-preuve de ce contrat a ECHOUE" in limites
    etat = contrat["ou_en_est_ce_contrat"]
    assert etat["implementeurs"]
    assert "SECOND implementeur" in etat["ce_qui_manque_encore"]


def test_REFUS_COUVERTURE_DOCUMENTAIRE_COMME_CONFORMITE(
    contrat, chaine, matrice, registre
) -> None:
    perim, rapprochement, _, _ = chaine
    situation = _situation(matrice, (QUI_OBSERVE,), "inconnu", "inconnu")
    fourchette = joindre(situation, perim, rapprochement, matrice, registre)
    for borne in BORNES:
        assert "Aucun verdict de conformite" in " ".join(
            fourchette.borne(borne).limites
        )
    brut = SORTIE.read_text(encoding="utf-8").lower()
    for interdit in ("conforme au reglement", "conformite etablie", "compliant"):
        assert interdit not in brut, interdit
    artefact = json.loads(SORTIE.read_text(encoding="utf-8"))
    assert any(
        "verdict de conformite" in x for x in artefact["ce_que_ce_fichier_N_EST_PAS"]
    )


def test_REFUS_DENOMINATEUR_IMPLICITE(contrat, chaine, matrice, registre) -> None:
    """🟢 Tenu plus serre qu avant : la fourchette rend l ECART, donc ce qu on
    ignore est CHIFFRE et non seulement mentionne."""
    perim, rapprochement, _, _ = chaine
    situation = _situation(matrice, (QUI_OBSERVE,), "inconnu", "inconnu")
    fourchette = joindre(situation, perim, rapprochement, matrice, registre)
    decomptes = fourchette.decomptes()

    assert "ecart_exigences_mobilisables" in decomptes
    assert decomptes["sources_inconnues"], "l ecart n aurait aucune cause nommee"
    for borne in BORNES:
        borne_decomptes = decomptes[borne]
        assert borne_decomptes["exigences_applicables"] == len(perim.applicables)
        assert borne_decomptes["situation"]
    # 🔴 Aucun taux n est publie : la chaine rend des EFFECTIFS.
    for borne in BORNES:
        for valeur in decomptes[borne].values():
            assert not (isinstance(valeur, float) and 0 < valeur < 1), valeur


def test_REFUS_INCONNU_COMPTE_COMME_COUVERT(contrat, chaine, matrice, registre) -> None:
    """🟢 Tenu plus serre : l inconnu d une SOURCE ne se tranche plus en silence.

    🔴 Avant, une source non renseignee etait traitee comme indisponible --
    donc l inconnu comptait comme NON couvert, ce qui est l erreur symetrique.
    Desormais il produit deux bornes, et aucune ne se rend seule.
    """
    perim, rapprochement, _, _ = chaine
    situation = _situation(matrice, (QUI_OBSERVE,), "inconnu", "inconnu")
    fourchette = joindre(situation, perim, rapprochement, matrice, registre)

    assert not fourchette.serree
    bas = fourchette.decomptes()["plancher"]["exigences_mobilisables"]
    haut = fourchette.decomptes()["plafond"]["exigences_mobilisables"]
    assert bas < haut, (bas, haut)
    # 🔴 Et le denominateur ne bouge dans aucune borne.
    for borne in BORNES:
        assert fourchette.decomptes()[borne]["exigences_applicables"] == len(
            perim.applicables
        )


def test_REFUS_EXTRAPOLATION_DE_TOPOLOGIE(contrat, chaine, matrice, registre) -> None:
    """🔴 Le refus central. MEME integration, topologies differentes, et des
    sources d observation differentes -- donc des resultats differents."""
    perim, rapprochement, _, _ = chaine
    observe = _situation(matrice, (QUI_OBSERVE,), "indisponible", "indisponible")
    refuse = _situation(matrice, (QUI_REFUSE,), "indisponible", "indisponible")
    assert observe.sources["connecteur"] == "disponible"
    assert refuse.sources["connecteur"] == "indisponible"

    a = joindre(observe, perim, rapprochement, matrice, registre)
    b = joindre(refuse, perim, rapprochement, matrice, registre)
    assert (
        a.decomptes()["plancher"]["exigences_mobilisables"]
        > b.decomptes()["plancher"]["exigences_mobilisables"]
    )
    # Et le motif NOMME le refus, pour qu un lecteur ne cherche pas ailleurs.
    hors = [
        m
        for ligne in b.plancher.lignes
        for m in ligne.mobilisations
        if m.palier == "hors_jointure"
    ]
    assert hors
    assert any("REFUS-EXTRAPOLATION-DE-TOPOLOGIE" in m.pourquoi_le_palier for m in hors)


def test_REFUS_E2_COMME_VERIFIABILITE_AUTONOME(
    contrat, chaine, matrice, registre
) -> None:
    perim, rapprochement, _, _ = chaine
    situation = _situation(matrice, (QUI_OBSERVE,), "disponible", "disponible")
    fourchette = joindre(situation, perim, rapprochement, matrice, registre)
    for borne in BORNES:
        jointure = fourchette.borne(borne)
        for ligne in jointure.lignes:
            for mobilisation in ligne.mobilisations:
                # 🔴 UNE RELATION, et non un « jamais ». La version precedente
                # exigeait que le palier ne soit JAMAIS atteint ; elle portait
                # une verite du 2026-11. La relation est plus FORTE : elle
                # interdit exactement ce que le « jamais » interdisait -- qu une
                # topologie NON qualifiee l atteigne -- et elle ne perime pas
                # quand une topologie l est.
                if mobilisation.palier == PALIER_DE_VERIFICATION_PAR_UN_TIERS:
                    qualifiees = {
                        topologie.identifiant
                        for topologie in matrice.topologies
                        if topologie.preuves.get("verification_autonome")
                        == "demontre"
                    }
                    assert any(
                        identifiant in mobilisation.pourquoi_le_palier
                        for identifiant in qualifiees
                    ), mobilisation.pourquoi_le_palier
                if mobilisation.palier == "demontre_par_preuve":
                    assert "EVPACK-040" in mobilisation.pourquoi_le_palier
        # ⚠ Et la limite doit NOMMER sa condition : une limite qui dirait
        # « reste vide » serait fausse, et une limite fausse est pire
        # qu absente.
        limites = " ".join(jointure.limites)
        assert PALIER_DE_VERIFICATION_PAR_UN_TIERS in limites
        assert "verification_autonome: demontre" in limites


def test_REFUS_REFUS_COMPTE_COMME_COUVERTURE(contrat, chaine, matrice, registre) -> None:
    """Un refus demontre n apporte aucune source d observation."""
    from neomundi_coverage.jointure import observations_possibles

    perim, rapprochement, _, _ = chaine
    protegeantes = [t for t in matrice.topologies if t.role == "protege"]
    assert protegeantes
    for topologie in protegeantes:
        assert observations_possibles(topologie)[0] is False, topologie.identifiant

    situation = _situation(
        matrice,
        tuple(t.identifiant for t in protegeantes),
        "indisponible",
        "indisponible",
    )
    assert situation.sources["connecteur"] == "indisponible"
    fourchette = joindre(situation, perim, rapprochement, matrice, registre)
    assert fourchette.serree


def test_REFUS_DOUBLE_COMPTAGE_DE_TOPOLOGIE(contrat, chaine, matrice, registre) -> None:
    """🔴 Un client cable PLUSIEURS topologies, et son denominateur ne bouge pas.

    🟢 C est un renforcement : la premiere version interrogeait une topologie a
    la fois, ce qui ne pouvait pas double-compter -- mais sous-estimait tout
    deploiement reel.
    """
    perim, rapprochement, _, _ = chaine
    toutes = tuple(t.identifiant for t in matrice.par_integration("n8n"))
    assert len(toutes) > 1
    situation = _situation(matrice, toutes, "disponible", "disponible")
    fourchette = joindre(situation, perim, rapprochement, matrice, registre)
    for borne in BORNES:
        decomptes = fourchette.decomptes()[borne]
        assert sum(decomptes["exigences_par_verdict"].values()) == len(
            perim.applicables
        )
        couples = decomptes["DIAGNOSTIC_couples_exigence_capacite_par_voie"]
        assert sum(couples.values()) > decomptes["exigences_applicables"]


def test_REFUS_COUVERTURE_SANS_TOPOLOGIE_NOMMEE(
    contrat, chaine, matrice, registre
) -> None:
    """🟢 Renforce : la situation nomme desormais les topologies **et** l etat
    de chaque source, avec son motif."""
    perim, rapprochement, _, _ = chaine
    situation = _situation(matrice, (QUI_OBSERVE,), "inconnu", "inconnu")
    fourchette = joindre(situation, perim, rapprochement, matrice, registre)
    decomptes = fourchette.decomptes()
    assert decomptes["situation"]
    assert set(decomptes["sources"]) == set(SOURCES)
    assert set(decomptes["pourquoi"]) == set(SOURCES)
    for motif in decomptes["pourquoi"].values():
        assert motif.strip()
    assert decomptes["plancher"]["topologies"] == [QUI_OBSERVE]

    artefact = json.loads(SORTIE.read_text(encoding="utf-8"))
    for ligne in artefact["jointures"]:
        assert ligne["situation"]
        assert set(ligne["sources"]) == set(SOURCES)


def test_REFUS_SECOND_CATALOGUE(contrat) -> None:
    interdits = [
        chemin
        for chemin in RACINE.rglob("*.json")
        if ".git" not in chemin.parts
        and "matrice-topologies" not in chemin.parts
        and "jointure" not in chemin.parts
        and "TOPO-" in chemin.read_text(encoding="utf-8", errors="replace")
    ]
    assert not interdits, interdits
    sens = contrat["autorite"]["sens_de_la_dependance"]
    assert "DEPEND de la matrice" in sens and "jamais l inverse" in sens


def test_REFUS_LIEN_VIF_SUPPOSE(contrat, matrice, registre) -> None:
    for sous_dossier, chemin_artefact in (
        ("matrice-topologies", "artefacts"),
        ("registre-capacites", "artefact"),
    ):
        fiche = json.loads(
            (RACINE / sous_dossier / "PROVENANCE.json").read_text(encoding="utf-8")
        )
        assert len(fiche["source"]["commit"]) == 40
        assert fiche["source"]["visibilite"] == "prive"
        assert chemin_artefact in fiche
        limites = " ".join(fiche["limites"])
        assert "COPIE" in limites and "lien vif" in limites

    # 🔴 Les deux copies viennent du MEME commit depuis la consolidation : la
    # recopie ordonnee a ete faite.
    assert matrice.commit_source == registre.commit_source

    for script, codes in (
        ("reconcilier_matrice_topologies.py", ("return 0", "return 1", "return 2", "return 3")),
        ("reconcilier_registre_capacites.py", ("return 0", "return 1", "return 2", "return 3")),
    ):
        source = (RACINE / "scripts" / script).read_text(encoding="utf-8")
        for code in codes:
            assert code in source, (script, code)
        # 🔴 Et les deux portent desormais un mode `--copier` : la recopie est
        # une DECISION d operateur, pas un geste a refaire a la main.
        assert "--copier" in source, script


# --------------------------------------------------------------------------
# Les six etapes de declaration de conformite
# --------------------------------------------------------------------------


def test_les_six_etapes_de_conformite_sont_toutes_FRANCHIES(
    contrat, matrice, registre
) -> None:
    etapes = contrat["comment_un_moteur_se_declare_CONFORME"]
    assert len(etapes) == 6
    assert len(matrice.empreintes) == 3
    assert all(len(e) == 64 for e in matrice.empreintes.values())
    assert Path(__file__).is_file()
    assert matrice.domaines.etats
    # 🟢 Et une etape de plus que le contrat n exigeait : les VOIES sont lues du
    # registre, pas devinees par ce moteur.
    assert registre.voies_declarees
    assert set(registre.voies.values()) <= set(PREREQUIS_PAR_VOIE)
    assert "A LA SOURCE" in contrat["autorite"]["source"]["ou_la_porte_est_tenue"]


def test_la_regle_des_etats_du_contrat_est_RESPECTEE(
    contrat, chaine, matrice, registre
) -> None:
    """🔴 Le contrat declare, par etat de topologie, ce qu elle apporte.

    ⚠ Et la consolidation precise ce que cela veut dire : un etat de topologie
    gouverne la SOURCE `connecteur`, pas la couverture entiere. Un client dont
    la topologie refuse mais dont les campagnes tournent est couvert -- et le
    contrat ne disait pas le contraire, il ne le disait pas du tout.
    """
    par_etat = contrat["ce_qu_une_topologie_apporte_a_une_couverture"]["par_etat"]
    assert set(par_etat) == {"demontre", "non_supporte", "non_teste", "theorique"}

    perim, rapprochement, _, _ = chaine
    for etat in ("non_supporte", "non_teste", "theorique"):
        concernees = [t for t in matrice.topologies if t.etat == etat]
        if not concernees:
            continue
        situation = _situation(
            matrice,
            tuple(t.identifiant for t in concernees),
            "indisponible",
            "indisponible",
        )
        assert situation.sources["connecteur"] == "indisponible", etat
        fourchette = joindre(situation, perim, rapprochement, matrice, registre)
        # 🔴 Zero source, donc zero exigence mobilisable par la voie connecteur.
        for ligne in fourchette.plancher.lignes:
            for mobilisation in ligne.mobilisations:
                if mobilisation.prerequis == "observation_par_connecteur":
                    assert mobilisation.verdict == "non", (etat, ligne.exigence)


def test_la_contre_preuve_exigee_par_le_contrat_est_PUBLIEE(contrat) -> None:
    assert contrat["denominateur"]["contre_preuve_exigee"].strip()
    artefact = json.loads(SORTIE.read_text(encoding="utf-8"))
    contre = artefact["la_contre_preuve_du_contrat_de_raccord"]
    assert contre["satisfaite"] is True
    assert len(contre["valeurs_distinctes_d_heures"]) > 1


def test_les_paliers_exclus_du_minimum_sont_JUSTIFIES_par_le_contrat(contrat) -> None:
    grain = contrat["ce_qu_une_topologie_apporte_a_une_couverture"]["grain"]
    assert "(exigence, topologie)" in grain
    assert PALIERS_EXCLUS_DU_MINIMUM == ("hors_perimetre_de_la_matrice",)


def test_UN_PALIER_NE_RECOUVRE_PAS_DEUX_ABSENCES(chaine, matrice, registre) -> None:
    """🔴 `aucune_capacite_rapprochee` et `hors_perimetre_de_la_matrice` ne
    disent PAS la meme chose, et une ligne doit porter celui qui est vrai.

    ⚠ Ce controle existe parce que le compte etait JUSTE et la lecture FAUSSE.
    Avant la scission du 2026-12-03, les deux cas tombaient sur le meme nom :
    17 exigences etaient dites « hors perimetre de la matrice » alors que 14
    n avaient AUCUNE capacite rapprochee -- la matrice n y avait aucune part.
    Un defaut qui ne fait bouger aucun total ne se rattrape par aucun controle
    de total.
    """
    perim, rapprochement, _, _ = chaine
    situation = _situation(
        matrice, (QUI_OBSERVE, QUI_REFUSE), "disponible", "disponible"
    )
    fourchette = joindre(situation, perim, rapprochement, matrice, registre)

    vus = {"aucune_capacite_rapprochee": 0, "hors_perimetre_de_la_matrice": 0}
    for borne in BORNES:
        for ligne in fourchette.borne(borne).lignes:
            if ligne.palier_atteint == "aucune_capacite_rapprochee":
                # 🔴 LA propriete : ce palier exige l absence TOTALE de
                # mobilisation. Une seule mobilisation suffit a le rendre faux.
                assert not ligne.mobilisations, (
                    f"{ligne.exigence} porte {len(ligne.mobilisations)} "
                    "mobilisation(s) et serait dite sans capacite rapprochee"
                )
                vus["aucune_capacite_rapprochee"] += 1
            elif ligne.palier_atteint == "hors_perimetre_de_la_matrice":
                # 🔴 Et celui-ci exige l INVERSE : des capacites existent, et
                # toutes ont ete exclues du minimum.
                assert ligne.mobilisations, (
                    f"{ligne.exigence} ne porte AUCUNE mobilisation et serait "
                    "dite hors perimetre de la matrice -- la matrice n y est "
                    "pour rien"
                )
                assert all(
                    m.palier in PALIERS_EXCLUS_DU_MINIMUM
                    for m in ligne.mobilisations
                ), f"{ligne.exigence} porte une mobilisation NON exclue"
                vus["hors_perimetre_de_la_matrice"] += 1

    # ⚠ Les DEUX doivent etre atteints par le corpus en service, sinon le
    # controle est vert sans avoir rien eprouve -- la panne silencieuse que ce
    # depot a deja payee.
    assert vus["aucune_capacite_rapprochee"] > 0, "cas jamais atteint"
    assert vus["hors_perimetre_de_la_matrice"] > 0, "cas jamais atteint"


def test_le_cas_intouchable_traverse_toutes_les_disponibilites(
    contrat, chaine, matrice, registre
) -> None:
    perim, rapprochement, _, _ = chaine
    for campagne in DISPONIBILITES:
        situation = _situation(matrice, (QUI_REFUSE,), campagne, "indisponible")
        fourchette = joindre(situation, perim, rapprochement, matrice, registre)
        for borne in BORNES:
            intouchables = [
                x
                for x in fourchette.borne(borne).lignes
                if x.couverture_declaree == COUVERTURE_INTOUCHABLE
            ]
            assert intouchables
            assert all(not x.degradee for x in intouchables)


def test_le_moteur_economique_reste_INCHANGE(chaine, matrice, registre) -> None:
    """🔴 `economie.py` n est pas touche : la situation entre par la ventilation.

    ⚠ Le controle porte sur l arbre syntaxique du moteur economique : il ne doit
    importer NI la jointure, NI la matrice, NI le registre.
    """
    import ast

    source = (RACINE / "src" / "neomundi_coverage" / "economie.py").read_text(
        encoding="utf-8"
    )
    arbre = ast.parse(source)
    importes: set[str] = set()
    for noeud in ast.walk(arbre):
        if isinstance(noeud, ast.ImportFrom):
            importes.add((noeud.module or "").lstrip("."))
    for interdit in ("jointure", "topologies", "registre_capacites"):
        assert interdit not in importes, interdit

    # Et la chaine tourne bien a travers lui, sans le modifier.
    perim, rapprochement, catalogue, jeu = chaine
    situation = _situation(matrice, (QUI_OBSERVE,), "disponible", "disponible")
    fourchette = joindre(situation, perim, rapprochement, matrice, registre)
    resultat = calculer(
        contribution_sous_situation(fourchette, perim, "plancher"), catalogue, jeu
    )
    assert resultat.heures_economisees.nombre > 0
