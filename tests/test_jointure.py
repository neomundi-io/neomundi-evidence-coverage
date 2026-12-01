"""P7 — la jointure topologie × capacite × exigence, et ses cas negatifs.

🔴 **Ce que cette suite eprouve d abord : que la jointure CHANGE quelque chose.**

La premiere version du module prenait le minimum sur **toutes** les capacites
candidates. Mesure : les trois topologies eprouvees rendaient un resultat
**identique**, et la contre-preuve du contrat de raccord echouait. ⚠ Une regle
qui se declenche toujours n est pas de la prudence : c est du code mort habille
en prudence, et elle sous-estime sans le dire.

`test_la_contre_preuve_du_contrat_de_raccord_est_SATISFAITE` est donc le
premier cas de ce fichier, et le plus important.
"""

from __future__ import annotations

import hashlib
import json
import shutil
from datetime import date
from pathlib import Path
from typing import Any

import pytest

from neomundi_coverage.applicabilite import charger as charger_exigences
from neomundi_coverage.applicabilite import perimetre
from neomundi_coverage.contribution import GRANULARITES_DISJOINTES, contribution
from neomundi_coverage.correspondances import charger as charger_rap
from neomundi_coverage.economie import calculer, charger_catalogue, charger_jeux
from neomundi_coverage.jointure import (
    COUVERTURE_INTOUCHABLE,
    PALIER_GELE,
    PALIERS,
    PALIERS_EXCLUS_DU_MINIMUM,
    PALIERS_QUI_APPORTENT,
    JointureRefusee,
    contribution_sous_topologie,
    joindre,
    observations_possibles,
    topologies_qui_observent,
    verifier_la_compatibilite,
)
from neomundi_coverage.registre_capacites import charger as charger_registre
from neomundi_coverage.topologies import MatriceRefusee
from neomundi_coverage.topologies import charger as charger_matrice

RACINE = Path(__file__).resolve().parents[1]
CORPUS = RACINE / "corpus" / "eu-ai-act" / "2026-07-27"
V1 = RACINE / "correspondances" / "eu-ai-act" / "2026-07-27" / "v1"
V0 = RACINE / "correspondances" / "eu-ai-act" / "2026-07-27" / "v0"
TACHES = RACINE / "economie" / "taches" / "2026-12-01"
HYPOTHESES = RACINE / "economie" / "hypotheses" / "2026-12-01"
COPIE = RACINE / "matrice-topologies"

#: Une topologie qui OBSERVE, et une qui REFUSE -- le couple de la contre-preuve.
QUI_OBSERVE = "TOPO-N8N-HTTP-REQUEST-USAGE-FOURNISSEUR"
QUI_REFUSE = "TOPO-N8N-AI-AGENT-ET-SOUS-NOEUD"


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
    """Le perimetre de reference. ⚠ 2028 et non 2026 : au 2026-12-01 ce profil
    rend ZERO exigence applicable, et un zero se lit comme un resultat."""
    return perimetre(exigences, exigences.profil("provider", "annex_iii_high_risk",
                                                 date(2028, 1, 1)))


@pytest.fixture(scope="module")
def moteur():
    return charger_catalogue(TACHES), charger_jeux(HYPOTHESES)["prudent"]


def _matrice_altered(tmp_path: Path, mutation: Any) -> Path:
    """Une copie de la matrice avec UNE mutation, et sa provenance recalculee."""
    altere = tmp_path / "matrice-topologies"
    shutil.copytree(COPIE, altere)
    cible = altere / "topologies.json"
    charge = json.loads(cible.read_text(encoding="utf-8"))
    mutation(charge)
    octets = (json.dumps(charge, ensure_ascii=False, indent=1) + "\n").encode("utf-8")
    cible.write_bytes(octets)

    fiche_chemin = altere / "PROVENANCE.json"
    fiche = json.loads(fiche_chemin.read_text(encoding="utf-8"))
    for artefact in fiche["artefacts"]:
        if artefact["fichier"] == "topologies.json":
            artefact["sha256"] = hashlib.sha256(octets).hexdigest()
            artefact["octets"] = len(octets)
    with fiche_chemin.open("w", encoding="utf-8", newline="\n") as flux:
        flux.write(json.dumps(fiche, ensure_ascii=False, indent=1) + "\n")
    return altere


# --------------------------------------------------------------------------
# 🔴 LE CAS QUI COMPTE LE PLUS
# --------------------------------------------------------------------------


def test_la_contre_preuve_du_contrat_de_raccord_est_SATISFAITE(
    perim, rapprochement, matrice, registre, moteur
) -> None:
    """🔴 *« A exigences couvertes EGALES, un client executant une topologie
    `non_supporte` doit obtenir un resultat DIFFERENT. Si les deux sont
    identiques, le calcul ignore la topologie -- et il n a plus d objet. »*

    C est la contre-preuve que le contrat `neomundi.topologies-raccord-1` exige,
    et la premiere version de ce module ne la satisfaisait PAS.
    """
    catalogue, jeu = moteur
    resultats = {}
    for topologie in (QUI_OBSERVE, QUI_REFUSE):
        jointure = joindre(topologie, perim, rapprochement, matrice, registre)
        contrib = contribution_sous_topologie(jointure, perim)
        resultats[topologie] = (
            calculer(contrib, catalogue, jeu).heures_economisees.nombre,
            contrib.decomptes()["non_couvertes"],
        )

    heures_observe, non_couvertes_observe = resultats[QUI_OBSERVE]
    heures_refuse, non_couvertes_refuse = resultats[QUI_REFUSE]
    assert heures_observe != heures_refuse, resultats
    assert heures_observe > heures_refuse, resultats
    assert non_couvertes_refuse > non_couvertes_observe, resultats


# --------------------------------------------------------------------------
# Le bit que la topologie gouverne
# --------------------------------------------------------------------------


def test_observations_possibles_s_accorde_au_decompte_de_la_matrice(matrice) -> None:
    """🟢 Recoupement independant : `observations_possibles` doit rendre
    exactement les topologies que la matrice compte comme demontrees en reel --
    role `exerce`, niveau `e2`, phases soumises."""
    observantes = topologies_qui_observent(matrice)
    attendu = [
        t
        for t in matrice.topologies
        if t.role == "exerce" and t.niveau_de_preuve == "e2" and t.phases_citees
    ]
    assert {t.identifiant for t in observantes} == {t.identifiant for t in attendu}
    assert observantes, "aucune topologie n observe : la jointure ne mesurerait rien"


def test_un_refus_EPROUVE_ne_produit_AUCUNE_observation(matrice) -> None:
    """⚠ Un refus demontre sur un appel reel est un fait solide. Et il rend
    `False` : un refus ne produit aucune observation."""
    refus = [t for t in matrice.topologies if t.role == "protege"]
    assert refus
    for topologie in refus:
        possible, pourquoi = observations_possibles(topologie)
        assert possible is False, topologie.identifiant
        assert "protege" in pourquoi


def test_une_topologie_e1_ne_produit_AUCUNE_observation(matrice) -> None:
    e1 = [t for t in matrice.topologies if t.role == "exerce" and t.niveau_de_preuve == "e1"]
    assert e1, "aucune topologie e1 : le cas ne serait pas exercable"
    for topologie in e1:
        possible, pourquoi = observations_possibles(topologie)
        assert possible is False, topologie.identifiant
        assert "hors ligne" in pourquoi


# --------------------------------------------------------------------------
# Les deux lignes qui ne bougent JAMAIS
# --------------------------------------------------------------------------


def test_hors_portee_technique_traverse_TOUTES_les_topologies(
    perim, rapprochement, matrice, registre
) -> None:
    """🔴 Le degrader dirait « pas encore » la ou la verite est « jamais par la
    mesure ». Deux phrases differentes, et une seule est vraie."""
    for topologie in matrice.topologies:
        jointure = joindre(topologie.identifiant, perim, rapprochement, matrice, registre)
        for ligne in jointure.lignes:
            if ligne.couverture_declaree == COUVERTURE_INTOUCHABLE:
                assert ligne.couverture_sous_topologie == COUVERTURE_INTOUCHABLE, (
                    topologie.identifiant,
                    ligne.exigence,
                )
                assert not ligne.degradee
                assert "INTOUCHABLE" in ligne.pourquoi_la_ventilation


def test_une_exigence_INSENSIBLE_traverse_sans_etre_touchee(
    perim, rapprochement, matrice, registre
) -> None:
    """⚠ Quatre exigences contributives reposent sur les campagnes Station ou
    l assemblage de dossier : aucune topologie de connecteur ne les gouverne."""
    jointure = joindre(QUI_REFUSE, perim, rapprochement, matrice, registre)
    insensibles = [x for x in jointure.lignes if not x.sensible_a_la_topologie]
    assert insensibles, "aucune exigence insensible : le proxy ne serait pas exercable"
    for ligne in insensibles:
        assert ligne.couverture_sous_topologie == ligne.couverture_declaree
        assert not ligne.degradee


def test_une_capacite_hors_matrice_n_AFFAIBLIT_pas_le_palier(
    perim, rapprochement, matrice, registre
) -> None:
    """🔴 Le §3.2 du raccord PVE : *« un parametre neutre ne doit pas affaiblir
    un etat »*. C est la correction centrale de ce module."""
    assert PALIERS_EXCLUS_DU_MINIMUM == ("hors_perimetre_de_la_matrice",)
    jointure = joindre(QUI_OBSERVE, perim, rapprochement, matrice, registre)
    exercee = [x for x in jointure.lignes if x.apporte]
    assert exercee, (
        "aucune exigence n apporte : le palier serait a nouveau toujours le "
        "meme, et la jointure n aurait pas d objet"
    )
    for ligne in exercee:
        exclues = [m for m in ligne.mobilisations if not m.compte_au_minimum]
        assert exclues, ligne.exigence
        # 🟢 La preuve que l exclusion sert : sans elle, le minimum serait
        # `hors_perimetre_de_la_matrice` et l exigence n apporterait rien.
        assert ligne.palier_atteint in PALIERS_QUI_APPORTENT


# --------------------------------------------------------------------------
# L anti-double-comptage
# --------------------------------------------------------------------------


def test_le_DIAGNOSTIC_ne_s_additionne_PAS_avec_les_exigences(
    perim, rapprochement, matrice, registre
) -> None:
    """🔴 Une exigence tombe dans PLUSIEURS cases du diagnostic, parce qu elle
    cite plusieurs capacites. Un total melangeant les deux compterait des
    exigences plusieurs fois -- soit exactement le defaut qu il corrigerait."""
    jointure = joindre(QUI_OBSERVE, perim, rapprochement, matrice, registre)
    decomptes = jointure.decomptes()
    par_exigence = decomptes["exigences_par_palier"]
    diagnostic = decomptes["DIAGNOSTIC_couples_exigence_capacite_par_palier"]

    assert sum(par_exigence.values()) == decomptes["exigences_applicables"]
    # Le diagnostic compte des COUPLES : strictement plus nombreux.
    assert sum(diagnostic.values()) > sum(par_exigence.values())
    # Et le nom le dit, pour qu un lecteur ne les additionne pas par megarde.
    assert any("DIAGNOSTIC" in cle for cle in decomptes)


def test_la_jointure_n_est_PAS_une_granularite_d_imputation() -> None:
    """🔴 `contribution.py` declare `par_capacite_mobilisee` NON disjointe, donc
    diagnostic. La jointure herite de cette regle : elle ne doit jamais servir
    de base d imputation."""
    assert "par_capacite_mobilisee" not in GRANULARITES_DISJOINTES


# --------------------------------------------------------------------------
# 🔴 Les deux axes ne se confondent pas
# --------------------------------------------------------------------------


def test_un_palier_n_est_JAMAIS_converti_en_etat_de_valorisation(
    perim, rapprochement, matrice, registre, moteur
) -> None:
    """🔴 Le §3.1 du raccord PVE : un etat ne remonte que par les entrees QUI
    COMPOSENT la sortie. Un palier ne compose aucune heure.

    Mesure : l etat des heures est le MEME avec et sans topologie, pour toutes
    les topologies. Seule la VALEUR change.
    """
    catalogue, jeu = moteur
    sans = calculer(contribution(perim, rapprochement), catalogue, jeu)
    etats_vus = set()
    for topologie in matrice.topologies:
        jointure = joindre(topologie.identifiant, perim, rapprochement, matrice, registre)
        resultat = calculer(
            contribution_sous_topologie(jointure, perim), catalogue, jeu
        )
        assert resultat.heures_economisees.etat == sans.heures_economisees.etat, (
            topologie.identifiant
        )
        etats_vus.add(resultat.heures_economisees.etat)
        assert set(resultat.heures_evitees_par_etat) <= set(
            sans.heures_evitees_par_etat
        ), topologie.identifiant
    assert len(etats_vus) == 1, etats_vus


def test_les_durees_du_catalogue_ne_sont_jamais_touchees(
    perim, rapprochement, matrice, registre, moteur
) -> None:
    catalogue, jeu = moteur
    avant = {t.identifiant: dict(t.etats) for t in catalogue.taches}
    jointure = joindre(QUI_OBSERVE, perim, rapprochement, matrice, registre)
    calculer(contribution_sous_topologie(jointure, perim), catalogue, jeu)
    apres = {t.identifiant: dict(t.etats) for t in catalogue.taches}
    assert avant == apres


# --------------------------------------------------------------------------
# Les paliers : atteints, ou declares inatteignables AVEC leur raison
# --------------------------------------------------------------------------


def test_chaque_palier_est_ATTEINT_ou_declare_inatteignable(
    perim, rapprochement, matrice, registre
) -> None:
    """⚠ Une valeur inatteignable est du vocabulaire decoratif. Les trois
    paliers non atteints sur les donnees reelles ont chacun une raison MESUREE,
    et deux d entre eux sont exerces sur une matrice alteree (cas suivants).

    | palier non atteint | raison mesuree |
    |---|---|
    | `qualifie` | les topologies `exerce`/`e1` citent des capacites qu AUCUNE correspondance ne cite |
    | `observe` | les 12 topologies qui observent ont TOUTES leurs trois facettes de preuve a `demontre` -- bonne nouvelle |
    | `verifiable_par_un_tiers` | 🔴 gele par `EVPACK-040` |
    """
    atteints: set[str] = set()
    for topologie in matrice.topologies:
        jointure = joindre(topologie.identifiant, perim, rapprochement, matrice, registre)
        atteints |= {x.palier_atteint for x in jointure.lignes}
        for ligne in jointure.lignes:
            atteints |= {m.palier for m in ligne.mobilisations}

    non_atteints = set(PALIERS) - atteints
    assert non_atteints == {"qualifie", "observe", PALIER_GELE}, non_atteints
    # 🔴 Et le gele doit le RESTER.
    assert PALIER_GELE in non_atteints


def test_le_palier_GELE_reste_vide_sur_toutes_les_topologies(
    perim, rapprochement, matrice, registre
) -> None:
    """🔴 `EVPACK-040`. Le jour ou l emission du contrat RGC reprend, CE test
    doit etre MIS A JOUR avec la preuve -- pas supprime."""
    for topologie in matrice.topologies:
        jointure = joindre(topologie.identifiant, perim, rapprochement, matrice, registre)
        for ligne in jointure.lignes:
            assert ligne.palier_atteint != PALIER_GELE
            for mobilisation in ligne.mobilisations:
                assert mobilisation.palier != PALIER_GELE


def test_le_palier_observe_est_ATTEIGNABLE_quand_une_preuve_manque(
    tmp_path: Path, perim, rapprochement, registre
) -> None:
    """🔴 CAS NEGATIF — PREUVE MANQUANTE, et les deux axes se separent.

    Une topologie qui observe mais dont la relecture n est pas demontree
    s arrete a `observe` : une observation n est demontree par sa preuve que si
    elle est produite, persistee ET relue.

    🟢 Et la couverture n est PAS degradee pour autant : la topologie produit
    bien des observations. **Les deux axes sont independants, et ce cas le
    prouve.**
    """

    def sans_relecture(charge: dict[str, Any]) -> None:
        for entree in charge["topologies"]:
            if entree["id"] == QUI_OBSERVE:
                entree["preuves"]["relecture"] = "non_teste"
                entree["preuves"]["persistance"] = "non_teste"

    altere = _matrice_altered(tmp_path, sans_relecture)
    matrice = charger_matrice(altere)
    jointure = joindre(QUI_OBSERVE, perim, rapprochement, matrice, registre)

    assert jointure.observations is True
    paliers = {m.palier for x in jointure.lignes for m in x.mobilisations}
    assert "observe" in paliers
    assert "demontre_par_preuve" not in paliers
    assert not any(x.degradee for x in jointure.lignes)


def test_le_palier_qualifie_est_ATTEIGNABLE_pour_une_topologie_e1(
    tmp_path: Path, perim, rapprochement, registre
) -> None:
    """Le palier `qualifie` n est pas atteint sur les donnees reelles parce que
    les topologies `e1` citent des capacites hors correspondances. Exerce ici
    sur une matrice alteree, pour que le chemin de code soit prouve."""

    def e1_sur_une_capacite_citee(charge: dict[str, Any]) -> None:
        for entree in charge["topologies"]:
            if entree["id"] == QUI_OBSERVE:
                entree["etat_de_qualification"]["niveau_de_preuve"] = "e1"
                entree["references"].pop("temoin", None)

    altere = _matrice_altered(tmp_path, e1_sur_une_capacite_citee)
    matrice = charger_matrice(altere)
    jointure = joindre(QUI_OBSERVE, perim, rapprochement, matrice, registre)

    assert jointure.observations is False
    paliers = {m.palier for x in jointure.lignes for m in x.mobilisations}
    assert "qualifie" in paliers
    # ⚠ `qualifie` APPORTE, mais la topologie n observe pas : la couverture
    # degrade quand meme. Les deux axes, encore une fois, sont distincts.
    assert any(x.degradee for x in jointure.lignes)


# --------------------------------------------------------------------------
# 🔴 Les cas negatifs exiges
# --------------------------------------------------------------------------


def test_CAS_NEGATIF_topologie_inconnue(perim, rapprochement, matrice, registre) -> None:
    with pytest.raises(MatriceRefusee) as leve:
        joindre("TOPO-INVENTEE-PAR-UN-TABLEUR", perim, rapprochement, matrice, registre)
    message = str(leve.value)
    assert "TOPO-INVENTEE-PAR-UN-TABLEUR" in message
    assert "sans objet" in message


def test_CAS_NEGATIF_couverture_nulle(
    exigences, rapprochement, matrice, registre, moteur
) -> None:
    """🔴 Au 2026-12-01 ce profil rend ZERO exigence applicable : les
    obligations arrivent au 2027-12-02. Une economie annoncee serait fausse, et
    un zero se lit comme un resultat."""
    catalogue, jeu = moteur
    vide = perimetre(
        exigences, exigences.profil("provider", "annex_iii_high_risk", date(2026, 12, 1))
    )
    jointure = joindre(QUI_OBSERVE, vide, rapprochement, matrice, registre)
    assert jointure.lignes == ()
    assert jointure.palier_de_la_chaine == "hors_perimetre_de_la_matrice"
    decomptes = jointure.decomptes()
    assert decomptes["exigences_applicables"] == 0
    assert decomptes["exigences_qui_apportent"] == 0
    resultat = calculer(
        contribution_sous_topologie(jointure, vide), catalogue, jeu
    )
    assert resultat.heures_economisees.nombre == 0.0


def test_CAS_NEGATIF_absence_de_capacite_liee(tmp_path: Path, perim, rapprochement,
                                              registre) -> None:
    """🔴 ABSENCE DE DONNEES : une matrice qui ne lie plus aucune capacite citee
    par les correspondances. La jointure doit le dire, pas rendre un zero muet."""

    def aucune_capacite_citee(charge: dict[str, Any]) -> None:
        for entree in charge["topologies"]:
            entree["references"]["capacites"] = ["CAP-INTEG-SPAN-SANS-AFFIRMER-LE-SERVI"]

    altere = _matrice_altered(tmp_path, aucune_capacite_citee)
    matrice = charger_matrice(altere)
    jointure = joindre(QUI_OBSERVE, perim, rapprochement, matrice, registre)

    assert all(not x.sensible_a_la_topologie for x in jointure.lignes)
    assert not any(x.degradee for x in jointure.lignes)
    # 🟢 Et la lacune est NOMMEE dans les limites, pas deduite par le lecteur.
    limites = " ".join(jointure.limites)
    assert "LACUNE CENTRALE" in limites


def test_CAS_NEGATIF_incompatibilite_de_versions_capacite_inconnue(
    tmp_path: Path, registre
) -> None:
    """🔴 La matrice cite un `CAP-…` absent du registre copie : joindre sur un
    identifiant qui n existe plus rendrait un resultat qui a l air d un
    resultat."""

    def capacite_inventee(charge: dict[str, Any]) -> None:
        charge["topologies"][0]["references"]["capacites"] = ["CAP-QUI-N-EXISTE-PAS"]

    altere = _matrice_altered(tmp_path, capacite_inventee)
    matrice = charger_matrice(altere)
    with pytest.raises(JointureRefusee) as leve:
        verifier_la_compatibilite(matrice, registre)
    message = str(leve.value)
    assert "ABSENTES du registre copie" in message
    assert "Incompatibilite de versions" in message


def test_CAS_NEGATIF_incompatibilite_de_versions_capacite_sans_temoin(
    tmp_path: Path, registre
) -> None:
    """🔴 La matrice cite une capacite que le registre declare SANS TEMOIN : elle
    la presenterait comme exercee alors que rien ne la temoigne."""
    sans_temoin = sorted(registre.sans_temoin)[0]

    def capacite_sans_temoin(charge: dict[str, Any]) -> None:
        charge["topologies"][0]["references"]["capacites"] = [sans_temoin]

    altere = _matrice_altered(tmp_path, capacite_sans_temoin)
    matrice = charger_matrice(altere)
    with pytest.raises(JointureRefusee) as leve:
        verifier_la_compatibilite(matrice, registre)
    assert "SANS TEMOIN au registre" in str(leve.value)


def test_CAS_NEGATIF_une_version_de_correspondances_SUPERSEDED_est_refusee(
    perim, matrice, registre
) -> None:
    """🔴 Joindre sur une version superseded ferait lire un etat ANTERIEUR comme
    l etat courant."""
    v0 = charger_rap(V0, CORPUS, registre)
    if v0.est_active:
        pytest.skip("v0 est active : le cas n est pas exercable sur ces donnees")
    with pytest.raises(JointureRefusee) as leve:
        joindre(QUI_OBSERVE, perim, v0, matrice, registre)
    assert "n est pas actif" in str(leve.value)


def test_CAS_NEGATIF_deux_corpus_differents_ne_se_joignent_pas(
    perim, rapprochement, matrice, registre
) -> None:
    from dataclasses import replace

    autre = replace(rapprochement, corpus_version="1999-01-01")
    with pytest.raises(JointureRefusee) as leve:
        joindre(QUI_OBSERVE, perim, autre, matrice, registre)
    assert "ne se joignent" in str(leve.value)


# --------------------------------------------------------------------------
# La vue conditionnee n est pas un referentiel
# --------------------------------------------------------------------------


def test_le_rapprochement_sous_topologie_n_est_JAMAIS_un_referentiel(
    perim, rapprochement, matrice, registre
) -> None:
    """🔴 `REFUS-SECOND-CATALOGUE` : la vue porte un nom qui dit qu elle est
    conditionnee, et elle n est ecrite nulle part sur disque."""
    jointure = joindre(QUI_OBSERVE, perim, rapprochement, matrice, registre)
    vue = jointure.rapprochement_sous_topologie
    assert vue.version.startswith(rapprochement.version)
    assert "+topologie:" in vue.version
    assert vue.corpus_id == rapprochement.corpus_id
    # Le denominateur ne bouge pas : les exigences non applicables sont
    # conservees telles quelles.
    assert len(vue.lignes) == len(rapprochement.lignes)
    # Et aucun fichier de correspondances n a ete ecrit.
    assert not list(RACINE.glob("correspondances/**/*topologie*"))


def test_la_jointure_porte_sa_provenance_complete(
    perim, rapprochement, matrice, registre
) -> None:
    jointure = joindre(QUI_OBSERVE, perim, rapprochement, matrice, registre)
    provenance = jointure.decomptes()["provenance"]
    assert provenance["matrice_commit"] == matrice.commit_source
    assert provenance["registre_commit"] == registre.commit_source
    assert provenance["correspondances"] == rapprochement.version
    assert provenance["corpus"].startswith("eu-ai-act/")


def test_aucune_limite_de_la_jointure_ne_promet_une_conformite(
    perim, rapprochement, matrice, registre
) -> None:
    jointure = joindre(QUI_OBSERVE, perim, rapprochement, matrice, registre)
    limites = " ".join(jointure.limites)
    assert "Aucun verdict de conformite" in limites
    assert "CONTRIBUTION" in limites
