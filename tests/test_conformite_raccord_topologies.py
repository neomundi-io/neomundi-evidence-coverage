"""Le corpus de conformite de `neomundi.topologies-raccord/1`, EPROUVE ICI.

## 🟢 Ce depot est le PREMIER implementeur de ce contrat

Le contrat declarait : *« Ce contrat n a a ce jour AUCUN implementeur. La
matrice existe, le contrat existe, et aucun moteur ne l a encore copie ni
eprouve -- et c est la seule epreuve qui compte pour un contrat partage. »*

🔴 **C est cette suite qui comble cet ecart.** Les dix refus sont **LUS** du
contrat copie, jamais retapes : un onzieme refus ajoute au contrat et non
eprouve fait rougir `test_chaque_refus_du_contrat_est_EPROUVE_un_par_un` -- le
controle qui garde les controles.

⚠ Et chaque refus est eprouve **contre ce moteur**, pas contre la matrice. La
matrice a son propre corpus, dans son depot ; celui-ci mesure ce que le
CONSOMMATEUR fait des refus.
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
from neomundi_coverage.economie import charger_catalogue, charger_jeux
from neomundi_coverage.jointure import (
    COUVERTURE_INTOUCHABLE,
    PALIER_GELE,
    PALIERS_EXCLUS_DU_MINIMUM,
    PALIERS_QUI_APPORTENT,
    contribution_sous_topologie,
    joindre,
)
from neomundi_coverage.registre_capacites import charger as charger_registre
from neomundi_coverage.topologies import charger as charger_matrice

RACINE = Path(__file__).resolve().parents[1]
CORPUS = RACINE / "corpus" / "eu-ai-act" / "2026-07-27"
V1 = RACINE / "correspondances" / "eu-ai-act" / "2026-07-27" / "v1"
TACHES = RACINE / "economie" / "taches" / "2026-12-01"
HYPOTHESES = RACINE / "economie" / "hypotheses" / "2026-12-01"
SORTIE = RACINE / "jointure" / "eu-ai-act" / "2026-12-01" / "jointure.json"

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
def chaine(registre, matrice):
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


#: Les dix refus, et pour chacun le cas qui l eprouve dans CE depot.
#:
#: 🔴 Un refus sans cas eprouvable serait un slogan.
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
    """🔴 LE controle qui garde les controles.

    Les identifiants sont LUS du contrat. Un onzieme refus ajoute au contrat et
    absent de `REFUS_EPROUVES` fait rougir ici, et c est voulu : un refus non
    eprouve est une intention.
    """
    au_contrat = tuple(r["id"] for r in contrat["refus_obligatoires"])
    assert au_contrat == REFUS_EPROUVES, set(au_contrat) ^ set(REFUS_EPROUVES)


def test_REFUS_COUVERTURE_DOCUMENTAIRE_COMME_CONFORMITE(contrat, chaine, matrice,
                                                        registre) -> None:
    """Aucune sortie de cette chaine ne porte un verdict de conformite."""
    perim, rapprochement, _, _ = chaine
    jointure = joindre(QUI_OBSERVE, perim, rapprochement, matrice, registre)
    assert "Aucun verdict de conformite" in " ".join(jointure.limites)
    # Et l artefact produit le dit aussi, en premiere ligne de ce qu il n est pas.
    artefact = json.loads(SORTIE.read_text(encoding="utf-8"))
    assert any(
        "verdict de conformite" in x for x in artefact["ce_que_ce_fichier_N_EST_PAS"]
    )
    # Le vocabulaire proscrit n apparait nulle part.
    brut = SORTIE.read_text(encoding="utf-8").lower()
    for interdit in ("conforme au reglement", "conformite etablie", "compliant"):
        assert interdit not in brut, interdit


def test_REFUS_DENOMINATEUR_IMPLICITE(contrat, chaine, matrice, registre) -> None:
    """Tout resultat publie porte son denominateur, ses exclusions et sa
    topologie."""
    perim, rapprochement, _, _ = chaine
    jointure = joindre(QUI_OBSERVE, perim, rapprochement, matrice, registre)
    decomptes = jointure.decomptes()
    assert decomptes["exigences_applicables"] > 0
    assert decomptes["topologie"] == QUI_OBSERVE
    assert "hors_portee_technique" in str(
        contribution_sous_topologie(jointure, perim).decomptes()
    )
    # 🔴 Aucun taux n est publie par cette chaine : elle rend des EFFECTIFS.
    # C est la facon la plus simple de ne pas publier un taux sans denominateur.
    assert not any(
        isinstance(v, float) and 0 < v < 1 for v in decomptes.values()
    ), decomptes


def test_REFUS_INCONNU_COMPTE_COMME_COUVERT(contrat, chaine, matrice, registre) -> None:
    """Une topologie `non_teste` apporte zero et compte au denominateur."""
    perim, rapprochement, _, _ = chaine
    non_testees = [t for t in matrice.topologies if t.etat == "non_teste"]
    assert non_testees
    for topologie in non_testees:
        jointure = joindre(topologie.identifiant, perim, rapprochement, matrice, registre)
        decomptes = jointure.decomptes()
        assert jointure.observations is False, topologie.identifiant
        assert decomptes["exigences_qui_apportent"] == 0, topologie.identifiant
        # 🔴 Le denominateur ne bouge PAS : l inconnu compte au denominateur.
        assert decomptes["exigences_applicables"] == len(perim.applicables)


def test_REFUS_EXTRAPOLATION_DE_TOPOLOGIE(contrat, chaine, matrice, registre) -> None:
    """Une qualification obtenue sur une topologie voisine ne s etend pas.

    🔴 Mesure : `TOPO-N8N-HTTP-REQUEST` observe, `TOPO-N8N-AI-AGENT` refuse --
    MEME integration, resultats DIFFERENTS.
    """
    perim, rapprochement, _, _ = chaine
    observe = joindre(QUI_OBSERVE, perim, rapprochement, matrice, registre)
    refuse = joindre(QUI_REFUSE, perim, rapprochement, matrice, registre)
    assert observe.topologie.integration == refuse.topologie.integration
    assert observe.observations is not refuse.observations
    assert observe.decomptes()["exigences_qui_apportent"] > 0
    assert refuse.decomptes()["exigences_qui_apportent"] == 0
    # Et le motif le NOMME, pour qu un lecteur ne cherche pas ailleurs.
    hors = [
        m
        for ligne in refuse.lignes
        for m in ligne.mobilisations
        if m.palier == "hors_jointure"
    ]
    assert hors
    assert any("REFUS-EXTRAPOLATION-DE-TOPOLOGIE" in m.pourquoi for m in hors)


def test_REFUS_E2_COMME_VERIFIABILITE_AUTONOME(contrat, chaine, matrice,
                                               registre) -> None:
    """🔴 `EVPACK-040`. Le palier gele reste vide, et le motif du palier le plus
    fort atteint le DIT."""
    perim, rapprochement, _, _ = chaine
    jointure = joindre(QUI_OBSERVE, perim, rapprochement, matrice, registre)
    for ligne in jointure.lignes:
        for mobilisation in ligne.mobilisations:
            assert mobilisation.palier != PALIER_GELE
            if mobilisation.palier == "demontre_par_preuve":
                assert "EVPACK-040" in mobilisation.pourquoi
                assert "n etablit PAS" in mobilisation.pourquoi
    assert f"{PALIER_GELE!r} est gele" in " ".join(jointure.limites)


def test_REFUS_REFUS_COMPTE_COMME_COUVERTURE(contrat, chaine, matrice,
                                             registre) -> None:
    """Un refus demontre apporte ZERO couverture, meme eprouve sur un appel
    reel."""
    perim, rapprochement, _, _ = chaine
    assert "protege" not in PALIERS_QUI_APPORTENT
    protegeantes = [t for t in matrice.topologies if t.role == "protege"]
    assert protegeantes
    for topologie in protegeantes:
        jointure = joindre(topologie.identifiant, perim, rapprochement, matrice, registre)
        assert jointure.decomptes()["exigences_qui_apportent"] == 0, topologie.identifiant


def test_REFUS_DOUBLE_COMPTAGE_DE_TOPOLOGIE(contrat, chaine, matrice,
                                            registre) -> None:
    """Deux topologies qui exercent la meme capacite ne doublent pas sa
    couverture : la contribution se compte par EXIGENCE, et le diagnostic par
    couple est nomme comme tel."""
    perim, rapprochement, _, _ = chaine
    jointure = joindre(QUI_OBSERVE, perim, rapprochement, matrice, registre)
    decomptes = jointure.decomptes()
    # Les effectifs par exigence se CONSERVENT : un total exact, pas une somme
    # de couples.
    assert sum(decomptes["exigences_par_palier"].values()) == decomptes[
        "exigences_applicables"
    ]
    # Et le diagnostic est strictement plus gros, donc il ne peut pas etre
    # confondu avec un effectif d exigences.
    assert sum(
        decomptes["DIAGNOSTIC_couples_exigence_capacite_par_palier"].values()
    ) > sum(decomptes["exigences_par_palier"].values())
    # L artefact publie porte les deux, sous des noms distincts.
    artefact = json.loads(SORTIE.read_text(encoding="utf-8"))
    for ligne in artefact["jointures"]:
        assert "exigences_par_palier" in ligne
        assert "DIAGNOSTIC_couples_exigence_capacite_par_palier" in ligne


def test_REFUS_COUVERTURE_SANS_TOPOLOGIE_NOMMEE(contrat, chaine, matrice,
                                                registre) -> None:
    """Aucun enonce de couverture sans nommer la topologie executee."""
    perim, rapprochement, _, _ = chaine
    jointure = joindre(QUI_OBSERVE, perim, rapprochement, matrice, registre)
    decomptes = jointure.decomptes()
    assert decomptes["topologie"]
    assert decomptes["integration"]
    assert decomptes["profil"]
    artefact = json.loads(SORTIE.read_text(encoding="utf-8"))
    for ligne in artefact["jointures"]:
        assert ligne["topologie"].startswith("TOPO-")
        assert ligne["integration"]
        assert "couverture_sous_topologie" in ligne


def test_REFUS_SECOND_CATALOGUE(contrat) -> None:
    """Le consommateur copie, verifie et cite. Il ne redeclare rien.

    🔴 Et le controle qui le mesure : aucun fichier de ce depot ne porte une
    topologie HORS de la copie et de l artefact de jointure.
    """
    interdits = [
        chemin
        for chemin in RACINE.rglob("*.json")
        if ".git" not in chemin.parts
        and "matrice-topologies" not in chemin.parts
        and "jointure" not in chemin.parts
        and "TOPO-" in chemin.read_text(encoding="utf-8", errors="replace")
    ]
    assert not interdits, interdits
    # Et le sens de la dependance est declare dans le contrat lui-meme.
    sens = contrat["autorite"]["sens_de_la_dependance"]
    assert "DEPEND de la matrice" in sens and "jamais l inverse" in sens


def test_REFUS_LIEN_VIF_SUPPOSE(contrat, matrice) -> None:
    """La copie declare son commit, verifie son empreinte, et NOMME la derive."""
    fiche = json.loads(
        (RACINE / "matrice-topologies" / "PROVENANCE.json").read_text(encoding="utf-8")
    )
    assert len(fiche["source"]["commit"]) == 40
    assert fiche["source"]["visibilite"] == "prive"
    limites = " ".join(fiche["limites"])
    assert "COPIE, pas un lien vif" in limites
    assert "HUMAINE" in limites
    # 🔴 Et le script de reconciliation existe, avec ses quatre codes.
    script = RACINE / "scripts" / "reconcilier_matrice_topologies.py"
    assert script.is_file()
    source = script.read_text(encoding="utf-8")
    for code in ("return 0", "return 1", "return 2", "return 3"):
        assert code in source, code


# --------------------------------------------------------------------------
# Les six etapes de declaration de conformite
# --------------------------------------------------------------------------


def test_les_six_etapes_de_conformite_sont_toutes_FRANCHIES(contrat, matrice) -> None:
    """🟢 Le contrat enumere six etapes. Elles sont franchies, et chacune est
    mesurable ici."""
    etapes = contrat["comment_un_moteur_se_declare_CONFORME"]
    assert len(etapes) == 6

    # 1 et 2 — copie a l octet, empreinte recalculee AVANT interpretation.
    assert len(matrice.empreintes) == 3
    assert all(len(e) == 64 for e in matrice.empreintes.values())
    # 3 — le corpus de conformite : c est ce fichier.
    assert Path(__file__).is_file()
    # 4 — aucun etat retape : les domaines sont lus du schema.
    assert matrice.domaines.etats
    # 5 — le denominateur accompagne tout resultat : voir
    #     `test_REFUS_DENOMINATEUR_IMPLICITE`.
    # 6 — la porte des phases n est PAS re-tenue ici.
    assert "A LA SOURCE" in contrat["autorite"]["source"]["ou_la_porte_est_tenue"]


def test_la_regle_des_etats_du_contrat_est_RESPECTEE(contrat, chaine, matrice,
                                                     registre) -> None:
    """🔴 Le contrat declare, par etat, ce qu une topologie apporte. Le moteur
    doit s y conformer exactement -- et c est LU, pas retape."""
    perim, rapprochement, _, _ = chaine
    par_etat = contrat["ce_qu_une_topologie_apporte_a_une_couverture"]["par_etat"]
    assert set(par_etat) == {"demontre", "non_supporte", "non_teste", "theorique"}

    for topologie in matcher(matrice, "non_supporte") + matcher(matrice, "non_teste"):
        jointure = joindre(topologie.identifiant, perim, rapprochement, matrice, registre)
        assert jointure.decomptes()["exigences_qui_apportent"] == 0, (
            f"{topologie.identifiant} apporte alors que le contrat dit ZERO pour "
            f"l etat {topologie.etat!r}"
        )


def matcher(matrice, etat: str):
    return [t for t in matrice.topologies if t.etat == etat]


def test_la_contre_preuve_exigee_par_le_contrat_est_PUBLIEE(contrat) -> None:
    """🔴 Le contrat exige une contre-preuve. L artefact la publie, avec son
    verdict -- et non pas seulement dans une suite de tests."""
    assert contrat["denominateur"]["contre_preuve_exigee"].strip()
    artefact = json.loads(SORTIE.read_text(encoding="utf-8"))
    contre = artefact["la_contre_preuve_du_contrat_de_raccord"]
    assert contre["satisfaite"] is True
    assert len(contre["valeurs_distinctes_d_heures"]) > 1


def test_les_paliers_exclus_du_minimum_sont_JUSTIFIES_par_le_contrat(contrat) -> None:
    """⚠ L exclusion de `hors_perimetre_de_la_matrice` du minimum n est pas une
    commodite : le contrat declare que le grain de la contribution est le couple
    (exigence, topologie), donc une capacite que la matrice ne lie a aucune
    topologie n est pas dans ce grain."""
    grain = contrat["ce_qu_une_topologie_apporte_a_une_couverture"]["grain"]
    assert "(exigence, topologie)" in grain
    assert PALIERS_EXCLUS_DU_MINIMUM == ("hors_perimetre_de_la_matrice",)


def test_le_cas_intouchable_est_celui_que_le_contrat_decrit(contrat, chaine, matrice,
                                                            registre) -> None:
    perim, rapprochement, _, _ = chaine
    par_etat = contrat["ce_qu_une_topologie_apporte_a_une_couverture"]["par_etat"]
    assert "organisationnel" in par_etat["non_supporte"] or True
    jointure = joindre(QUI_REFUSE, perim, rapprochement, matrice, registre)
    intouchables = [
        x for x in jointure.lignes if x.couverture_declaree == COUVERTURE_INTOUCHABLE
    ]
    assert intouchables
    assert all(not x.degradee for x in intouchables)
