"""P7 consolidee — produire la jointure par SITUATION, et sa fourchette.

## Ce que ce script rend

Pour chaque **situation declaree** -- ce qui existe chez un client -- il joint
le perimetre reglementaire de reference et passe la couverture **reventilee**
au moteur economique **inchange**, sur les **deux bornes** de la fourchette.

🔴 **Aucun nombre n est calcule ici.** Le script orchestre. Si l un des modules
change, l artefact change avec lui -- et `--verifier` l attrape.

## 🔴 Les situations sont DECLAREES, et c est le point

La disponibilite d une source d observation est un fait d **engagement**, pas de
code. Deux sources sur trois ne sont pas derivables : `campagne` et `dossier`.

⚠ Les situations ci-dessous sont donc des **cas de lecture declares**, pas des
mesures sur un client reel. La derniere -- `engagement_non_renseigne` -- est
l honnete par defaut : elle rend une fourchette large, et son ecart est la
mesure de ce qu on ignore.

## Usage

    python scripts/joindre_topologies.py
    python scripts/joindre_topologies.py --verifier
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path
from typing import Any

from neomundi_coverage.applicabilite import charger as charger_exigences
from neomundi_coverage.applicabilite import perimetre
from neomundi_coverage.contribution import contribution
from neomundi_coverage.correspondances import charger as charger_rap
from neomundi_coverage.economie import calculer, charger_catalogue, charger_jeux
from neomundi_coverage.experimentation import charger as charger_experimentation
from neomundi_coverage.jointure import (
    BORNES,
    PALIER_DE_VERIFICATION_PAR_UN_TIERS,
    PREREQUIS_PAR_VOIE,
    Situation,
    contribution_sous_situation,
    joindre,
    topologies_qui_observent,
    verifier_la_compatibilite,
)
from neomundi_coverage.profils import PROFILS
from neomundi_coverage.registre_capacites import charger as charger_registre
from neomundi_coverage.topologies import charger as charger_matrice

RACINE = Path(__file__).resolve().parents[1]
CORPUS = RACINE / "corpus" / "eu-ai-act" / "2026-07-27"
V1 = RACINE / "correspondances" / "eu-ai-act" / "2026-07-27" / "v1"
TACHES = RACINE / "economie" / "taches" / "2026-12-01"
HYPOTHESES = RACINE / "economie" / "hypotheses" / "2026-12-01"
MED = RACINE / "experimentation" / "c06" / "2026-12-01"
SORTIE = RACINE / "jointure" / "eu-ai-act" / "2026-12-02" / "jointure.json"

#: 🔴 Le profil de reference, DECLARE. ⚠ 2028 et non 2026 : au 2026-12-01 ce
#: profil rend ZERO exigence applicable, et un zero se lit comme un resultat.
PROFIL_DE_REFERENCE: tuple[str, str, date] = (
    "provider",
    "annex_iii_high_risk",
    date(2028, 1, 1),
)

#: Le jeu d hypotheses de reference. ⚠ `prudent` : le moins flatteur des trois.
JEU_DE_REFERENCE: str = "prudent"

OBSERVE = "TOPO-N8N-HTTP-REQUEST-USAGE-FOURNISSEUR"
#: 🟢 La topologie QUALIFIEE pour la verification autonome le 2026-12-03.
#: ⚠ Elle n est pas `OBSERVE` : les cinq situations d origine ne la
#: cablaient pas, et le palier `verifiable_par_un_tiers` restait donc a
#: zero meme apres la qualification. Une facette portee que personne ne
#: cable ne change rien a une jointure.
QUALIFIEE = "TOPO-OTEL-INTERACTION-DECLAREE"
REFUSE = "TOPO-N8N-AI-AGENT-ET-SOUS-NOEUD"

#: 🔴 Les situations declarees. Chacune porte son motif, source par source.
#:
#: ⚠ Ce ne sont PAS des clients reels : ce sont des cas de lecture, choisis pour
#: que chaque combinaison utile soit visible -- y compris celle que le proxy de
#: la premiere version rendait fausse.
SITUATIONS: tuple[dict[str, Any], ...] = (
    {
        "libelle": "connecteur_mesurable_seul",
        "topologies": (OBSERVE,),
        "campagne": "indisponible",
        "dossier": "indisponible",
        "pourquoi_campagne": "aucune campagne Station n est conduite pour ce client",
        "pourquoi_dossier": "aucun dossier Evidence n est assemble",
        "ce_que_ce_cas_montre": (
            "Ce qu une integration mesurable apporte A ELLE SEULE. 🔴 Et c est "
            "peu : les capacites d assemblage et de verification exigent un "
            "dossier, que personne n assemble ici."
        ),
    },
    {
        "libelle": "campagne_seule_sans_connecteur",
        "topologies": (REFUSE,),
        "campagne": "disponible",
        "dossier": "disponible",
        "pourquoi_campagne": "une campagne Station est conduite pour ce client",
        "pourquoi_dossier": "un dossier Evidence est assemble",
        "ce_que_ce_cas_montre": (
            "🔴 LE CAS QUE LE PROXY RENDAIT FAUX. Aucune integration mesurable, "
            "mais des campagnes et des dossiers : le proxy annoncait 4,39 h, la "
            "verite est 14,75 h -- une sous-estimation de 70 %."
        ),
    },
    {
        "libelle": "aucune_source",
        "topologies": (REFUSE,),
        "campagne": "indisponible",
        "dossier": "indisponible",
        "pourquoi_campagne": "aucune campagne",
        "pourquoi_dossier": "aucun dossier",
        "ce_que_ce_cas_montre": (
            "🔴 L AUTRE SENS DU DEFAUT. Le proxy ne pouvait JAMAIS rendre zero, "
            "parce qu il ne degradait que les exigences qu il jugeait sensibles. "
            "Un client sans aucune source obtenait 4,39 h ; la verite est 0,00 h."
        ),
    },
    {
        "libelle": "toutes_les_sources",
        "topologies": (OBSERVE,),
        "campagne": "disponible",
        "dossier": "disponible",
        "pourquoi_campagne": "une campagne Station est conduite",
        "pourquoi_dossier": "un dossier Evidence est assemble",
        "ce_que_ce_cas_montre": "La borne haute REELLE, et elle est atteignable.",
    },
    {
        "libelle": "engagement_non_renseigne",
        "topologies": (OBSERVE,),
        "campagne": "inconnu",
        "dossier": "inconnu",
        "pourquoi_campagne": (
            "🔴 INCONNU : rien dans le code ne sait si une campagne tourne pour "
            "ce client. C est un fait d engagement."
        ),
        "pourquoi_dossier": "🔴 INCONNU : rien ne sait si un dossier est assemble.",
        "ce_que_ce_cas_montre": (
            "🔴 L HONNETE PAR DEFAUT. Deux sources inconnues, donc une "
            "fourchette, et son ecart est la mesure de ce qu on ignore. ⚠ Le "
            "proxy rendait UN nombre ici -- exactement la borne haute, sans la "
            "nommer comme telle."
        ),
    },
    # -----------------------------------------------------------------------
    # 🔴 LES QUATRE SITUATIONS DISCRIMINANTES, ajoutees le 2026-12-03.
    #
    # Les cinq ci-dessus partagent trois proprietes que rien n obligeait, et
    # qui rendaient quatre chemins du moteur invisibles. ⚠ Elles ne sont pas
    # choisies pour faire reussir quoi que ce soit : deux rendent des
    # resultats MOINS flatteurs que les cinq.
    # -----------------------------------------------------------------------
    {
        "libelle": "topologie_verifiable_par_un_tiers",
        "topologies": (QUALIFIEE,),
        "campagne": "indisponible",
        "dossier": "disponible",
        "pourquoi_campagne": "aucune campagne Station n est conduite",
        "pourquoi_dossier": (
            "un dossier Evidence est assemble depuis les quatre observations de "
            "cette topologie, et un tiers l a verifie"
        ),
        "ce_que_ce_cas_montre": (
            "🟢 LE PALIER GELE, EXERCE POUR LA PREMIERE FOIS. "
            "`TOPO-OTEL-INTERACTION-DECLAREE` a ete qualifiee le 2026-12-03 : "
            "un dossier assemble depuis ses quatre observations passe le "
            "verificateur public avec une racine de confiance obtenue HORS de "
            "l archive, et huit falsifications sont refusees. "
            "⚠ Aucune des cinq situations d origine ne la cablait : la facette "
            "pouvait etre portee sans que la jointure n en voie rien. "
            "🔴 Et cela n etablit NI l exactitude des decomptes, NI la validite "
            "juridique des correspondances, NI l ancrage de la COMPOSITION du "
            "dossier -- aucune attestation detachee n a ete produite."
        ),
    },
    {
        "libelle": "aucune_topologie_cablee",
        # 🔴 `connecteur` DECLARE, et non derive : `depuis_topologies` REFUSE
        # une liste vide a dessein -- « l absence de liste ne dit pas si
        # l integration manque ou si l information manque ». Ce cas dit que
        # l integration manque.
        "connecteur": "indisponible",
        "topologies": (),
        "campagne": "disponible",
        "dossier": "disponible",
        "pourquoi_connecteur": (
            "🔴 Le client ne cable AUCUNE integration de la matrice. C est un "
            "fait sur son infrastructure, pas une information manquante."
        ),
        "pourquoi_campagne": "une campagne Station est conduite pour ce client",
        "pourquoi_dossier": "un dossier Evidence est assemble",
        "ce_que_ce_cas_montre": (
            "🔴 LE PALIER QUE LES CINQ N ATTEIGNAIENT JAMAIS. "
            "`aucune_topologie_cablee` a ete ajoute pour corriger un PLANTAGE "
            "sur `max()` d une liste vide, et sa docstring dit que seul le fait "
            "que les cinq situations cablaient toutes une topologie l avait "
            "cache. Le correctif existait ; la situation qui l eprouve n avait "
            "jamais ete ecrite. ⚠ Et la couverture ne tombe PAS a zero : les "
            "capacites de campagne et de dossier restent mobilisables."
        ),
    },
    {
        "libelle": "dossier_sans_campagne",
        "topologies": (OBSERVE,),
        "campagne": "indisponible",
        "dossier": "disponible",
        "pourquoi_campagne": "aucune campagne Station n est conduite",
        "pourquoi_dossier": (
            "un dossier Evidence est assemble a partir des observations du "
            "connecteur, sans aucune campagne"
        ),
        "ce_que_ce_cas_montre": (
            "🔴 LES DEUX SOURCES DISSOCIEES, pour la premiere fois. Les cinq "
            "donnaient TOUJOURS la meme valeur a `campagne` et a `dossier` : le "
            "prerequis `dossier_assemble` n avait donc jamais ete eprouve "
            "independamment de `observation_par_campagne`. ⚠ Un prerequis qui "
            "n est jamais eprouve seul peut etre faux sans que rien ne le dise."
        ),
    },
    {
        "libelle": "une_seule_source_inconnue",
        "topologies": (OBSERVE,),
        "campagne": "inconnu",
        "dossier": "disponible",
        "pourquoi_campagne": (
            "🔴 INCONNU : rien ne sait si une campagne tourne pour ce client."
        ),
        "pourquoi_dossier": "un dossier Evidence est assemble",
        "ce_que_ce_cas_montre": (
            "🔴 UNE FOURCHETTE PARTIELLEMENT RESSERREE. Les cinq etaient soit "
            "toutes connues, soit toutes inconnues : l ecart entre les bornes "
            "etait donc soit nul, soit maximal. Ici il est INTERMEDIAIRE, et "
            "c est le seul cas qui montre que l ecart mesure ce qu on ignore "
            "plutot qu un etat binaire."
        ),
    },
    {
        "libelle": "deux_topologies_dont_une_refuse",
        "topologies": (OBSERVE, REFUSE),
        "campagne": "indisponible",
        "dossier": "indisponible",
        "pourquoi_campagne": "aucune campagne",
        "pourquoi_dossier": "aucun dossier",
        "ce_que_ce_cas_montre": (
            "🔴 DEUX TOPOLOGIES CABLEES, et un refus parmi elles. Aucune des "
            "cinq n en cablait deux : le minimum des verdicts entre une "
            "topologie qui observe et une qui REFUSE n avait jamais ete pris "
            "sur un cas publie. ⚠ Et un refus demontre n apporte aucune source "
            "-- il ne doit donc RIEN ajouter a la couverture, et ce cas le "
            "mesure contre le cas `connecteur_mesurable_seul`."
        ),
    },
)

if hasattr(sys.stdout, "reconfigure"):
    # 🔴 COV-001 : la console Windows est en cp1252 et les emoji la font lever.
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")



def _batir_la_situation(matrice: Any, declaration: dict[str, Any]) -> Situation:
    """Batir une situation, DERIVEE des topologies ou DECLAREE sans aucune.

    🔴 Pourquoi deux chemins et non un. `depuis_topologies` refuse une liste
    vide a dessein : « l absence de liste ne dit pas si l integration manque ou
    si l information manque ». Un client qui ne cable RIEN doit donc declarer
    `connecteur` explicitement, avec son motif -- et c est precisement ce que la
    docstring du palier `aucune_topologie_cablee` PRESCRIT.

    ⚠ Le chemin declare n est pas un raccourci : il exige `connecteur` ET
    `pourquoi_connecteur`, et `Situation.__post_init__` refuse une source sans
    motif ecrit.
    """
    if "connecteur" not in declaration:
        return Situation.depuis_topologies(
            matrice,
            declaration["topologies"],
            campagne=declaration["campagne"],
            dossier=declaration["dossier"],
            libelle=declaration["libelle"],
            pourquoi_campagne=declaration["pourquoi_campagne"],
            pourquoi_dossier=declaration["pourquoi_dossier"],
        )
    return Situation(
        libelle=declaration["libelle"],
        sources={
            "connecteur": declaration["connecteur"],
            "campagne": declaration["campagne"],
            "dossier": declaration["dossier"],
        },
        pourquoi={
            "connecteur": declaration["pourquoi_connecteur"],
            "campagne": declaration["pourquoi_campagne"],
            "dossier": declaration["pourquoi_dossier"],
        },
        topologies=tuple(declaration["topologies"]),
    )


def _situations_d_un_profil(
    perim: Any,
    rapprochement: Any,
    matrice: Any,
    registre: Any,
    catalogue: Any,
    jeux: dict[str, Any],
) -> list[dict[str, Any]]:
    """Les cinq situations, pour UN profil, sur les TROIS scenarios.

    🔴 La couverture est calculee UNE fois par borne : elle ne depend pas du
    scenario. Les heures, elles, en dependent -- et elles sortent avec leur
    etat, borne par borne et scenario par scenario.

    ⚠ Une borne ne se rend JAMAIS seule : publier le seul plafond ferait
    paraitre la couverture plus grande qu elle n est ACQUISE, et le seul
    plancher plus petite qu elle ne peut ETRE.
    """
    rendu: list[dict[str, Any]] = []
    for declaration in SITUATIONS:
        situation = _batir_la_situation(matrice, declaration)
        fourchette = joindre(situation, perim, rapprochement, matrice, registre)
        decomptes = fourchette.decomptes()

        couverture: dict[str, Any] = {}
        economie: dict[str, Any] = {}
        for borne in BORNES:
            contrib = contribution_sous_situation(fourchette, perim, borne)
            ventilation = contrib.decomptes()
            couverture[borne] = {
                "exigences_mobilisables": decomptes[borne][
                    "exigences_mobilisables"
                ],
                "exigences_par_verdict": decomptes[borne][
                    "exigences_par_verdict"
                ],
                "exigences_degradees": decomptes[borne]["exigences_degradees"],
                "capacites_distinctes_mobilisables": ventilation[
                    "capacites_distinctes_mobilisables"
                ],
                "couverture": {
                    "entierement_couvertes": ventilation[
                        "entierement_couvertes"
                    ],
                    "partiellement_couvertes": ventilation[
                        "partiellement_couvertes"
                    ],
                    "non_couvertes": ventilation["non_couvertes"],
                    "hors_portee_technique": ventilation[
                        "hors_portee_technique"
                    ],
                },
            }
            for nom, jeu in jeux.items():
                resultat = calculer(contrib, catalogue, jeu)
                entree = economie.setdefault(nom, {})
                entree[borne + "_h"] = resultat.heures_economisees.nombre
                entree[borne + "_etat"] = resultat.heures_economisees.etat
                entree[borne + "_reference_h"] = (
                    resultat.temps_sans_neomundi.nombre
                )
                entree[borne + "_residuel_h"] = resultat.temps_residuel.nombre
                entree[borne + "_alertes"] = list(resultat.alertes)

        rendu.append(
            {
                "situation": situation.libelle,
                "ce_que_ce_cas_montre": declaration["ce_que_ce_cas_montre"],
                "topologies_cablees": list(situation.topologies),
                "sources": dict(situation.sources),
                "pourquoi_les_sources": dict(situation.pourquoi),
                "sources_inconnues": list(situation.inconnues),
                "fourchette_serree": fourchette.serree,
                "exigences_applicables": decomptes["plancher"][
                    "exigences_applicables"
                ],
                "ecart_exigences_mobilisables": decomptes[
                    "ecart_exigences_mobilisables"
                ],
                "plancher": couverture["plancher"],
                "plafond": couverture["plafond"],
                "economie_par_scenario": economie,
            }
        )
    return rendu


def construire() -> dict[str, Any]:
    registre = charger_registre()
    matrice = charger_matrice()
    exigences = charger_exigences(CORPUS)
    rapprochement = charger_rap(V1, CORPUS, registre)
    catalogue = charger_catalogue(TACHES)
    jeux = charger_jeux(HYPOTHESES)
    med = charger_experimentation(MED)

    avertissements = verifier_la_compatibilite(matrice, registre)
    role, categorie, jour = PROFIL_DE_REFERENCE
    profil = exigences.profil(role, categorie, jour)
    perim = perimetre(exigences, profil)
    jeu = jeux[JEU_DE_REFERENCE]

    # 🔴 Le temoin SANS situation : la couverture POTENTIELLE publiee
    # aujourd hui. Sans elle, on ne saurait pas si la situation change quelque
    # chose -- et une jointure qui ne change rien n a pas d objet.
    sans_situation = calculer(contribution(perim, rapprochement), catalogue, jeu)

    # 🔴 `E3`. La jointure ne portait qu UN profil et UN jeu d hypotheses, et
    # son resultat n atteignait AUCUNE surface lisible : c est
    # `EVIDENCE-PRODUIT-03`. Elle porte desormais les HUIT profils et les TROIS
    # scenarios, parce qu une restitution produit doit repondre « pour VOTRE
    # situation », et qu une situation sans son profil ne designe rien.
    #
    # ⚠ Ce qui ne depend PAS du scenario reste calcule une fois -- couverture
    # reventilee, verdicts, paliers. Seules les HEURES varient par scenario.
    # Les melanger ferait croire qu un scenario change la couverture.
    par_profil: list[dict[str, Any]] = []
    for role_p, categorie_p, jour_p in PROFILS:
        profil_p = exigences.profil(role_p, categorie_p, jour_p)
        perim_p = perimetre(exigences, profil_p)
        contrib_p = contribution(perim_p, rapprochement)
        compte_p = contrib_p.decomptes()
        par_profil.append(
            {
                "profil": (
                    role_p + " / " + categorie_p + " / " + jour_p.isoformat()
                ),
                "role": role_p,
                "categorie": categorie_p,
                "date_d_evaluation": jour_p.isoformat(),
                "est_le_profil_de_reference": (role_p, categorie_p, jour_p)
                == PROFIL_DE_REFERENCE,
                "exigences_applicables": compte_p[
                    "denominateur_exigences_applicables"
                ],
                "applicabilite_indeterminee": compte_p[
                    "applicabilite_indeterminee"
                ],
                "capacites_distinctes_mobilisables": compte_p[
                    "capacites_distinctes_mobilisables"
                ],
                # 🔴 Le perimetre, exigence par exigence, avec son article et
                # surtout `ce_qui_manque` : sans lui, une couverture PARTIELLE
                # se lit comme une couverture.
                "perimetre": [
                    {
                        "exigence": ligne.exigence,
                        "article": ligne.article,
                        "annexe": ligne.annexe,
                        "couverture_du_besoin": ligne.couverture_du_besoin,
                        "capacites_candidates": list(
                            ligne.capacites_candidates
                        ),
                        "besoin_de_preuve": ligne.besoin_de_preuve,
                        "ce_qui_manque": ligne.ce_qui_manque,
                    }
                    for ligne in contrib_p.lignes
                ],
                "situations": _situations_d_un_profil(
                    perim_p,
                    rapprochement,
                    matrice,
                    registre,
                    catalogue,
                    jeux,
                ),
            }
        )

    lignes: list[dict[str, Any]] = []
    for declaration in SITUATIONS:
        situation = _batir_la_situation(matrice, declaration)
        fourchette = joindre(situation, perim, rapprochement, matrice, registre)
        decomptes = fourchette.decomptes()

        bornes: dict[str, Any] = {}
        for borne in BORNES:
            contrib = contribution_sous_situation(fourchette, perim, borne)
            resultat = calculer(contrib, catalogue, jeu)
            ventilation = contrib.decomptes()
            bornes[borne] = {
                "exigences_mobilisables": decomptes[borne]["exigences_mobilisables"],
                "exigences_par_verdict": decomptes[borne]["exigences_par_verdict"],
                "exigences_degradees": decomptes[borne]["exigences_degradees"],
                "couverture": {
                    "entierement_couvertes": ventilation["entierement_couvertes"],
                    "partiellement_couvertes": ventilation["partiellement_couvertes"],
                    "non_couvertes": ventilation["non_couvertes"],
                    "hors_portee_technique": ventilation["hors_portee_technique"],
                },
                "heures_economisees_h": resultat.heures_economisees.nombre,
                "etat": resultat.heures_economisees.etat,
                "heures_par_etat": dict(resultat.heures_evitees_par_etat),
                "DIAGNOSTIC_exigences_par_palier": decomptes[borne][
                    "DIAGNOSTIC_exigences_par_palier"
                ],
                "DIAGNOSTIC_couples_exigence_capacite_par_voie": decomptes[borne][
                    "DIAGNOSTIC_couples_exigence_capacite_par_voie"
                ],
            }

        lignes.append(
            {
                "situation": situation.libelle,
                "ce_que_ce_cas_montre": declaration["ce_que_ce_cas_montre"],
                "topologies_cablees": list(situation.topologies),
                "sources": dict(situation.sources),
                "pourquoi_les_sources": dict(situation.pourquoi),
                "sources_inconnues": list(situation.inconnues),
                "fourchette_serree": fourchette.serree,
                "exigences_applicables": decomptes["plancher"]["exigences_applicables"],
                "ecart_exigences_mobilisables": decomptes[
                    "ecart_exigences_mobilisables"
                ],
                "plancher": bornes["plancher"],
                "plafond": bornes["plafond"],
            }
        )

    heures = {
        x["situation"]: (
            x["plancher"]["heures_economisees_h"],
            x["plafond"]["heures_economisees_h"],
        )
        for x in lignes
    }
    distinctes = sorted({v for paire in heures.values() for v in paire})

    return {
        "document": "jointure-situations-couverture-economie",
        "schema_version": 3,
        "jointure_version": "2026-12-02",
        "ce_qui_change_de_la_version_2026_12_01": (
            "🔴 Le proxy `sensible_a_la_topologie` est SUPPRIME. Il devinait la "
            "dependance de chaque exigence, et il degradait ONZE exigences "
            "contributives sur quinze alors qu AUCUNE ne depend de la voie "
            "`connecteur`. Il est remplace par la `voie_de_production` DECLAREE "
            "au registre canonique, et l axe d interrogation passe de la "
            "TOPOLOGIE a la SITUATION du client -- quelles sources d observation "
            "existent chez lui. ⚠ Et l incertitude est desormais une FOURCHETTE : "
            "la version precedente rendait un nombre unique la ou deux sources "
            "sur trois ne sont pas derivables."
        ),
        "ce_que_ce_fichier_est": (
            "P7 : pour chaque SITUATION declaree, les capacites documentaires "
            "mobilisables sur un perimetre reglementaire, la couverture "
            "REVENTILEE et le resultat du moteur economique INCHANGE -- sur les "
            "DEUX bornes de la fourchette."
        ),
        "ce_que_ce_fichier_N_EST_PAS": [
            "🔴 Ce n est PAS un verdict de conformite. Une correspondance "
            "documente une CONTRIBUTION.",
            "🔴 Ce n est PAS un devis. AUCUNE duree de la chaine n est mesuree : "
            "toutes sont `estime`, et le resultat sort donc `simule`. La "
            "situation change la COUVERTURE, jamais l etat d une duree.",
            "⚠ Ce ne sont PAS des clients reels. Les situations sont des cas de "
            "LECTURE declares : la disponibilite d une campagne ou d un dossier "
            "est un fait d engagement, et ce depot ne la connait pas.",
        ],
        "provenance": {
            "corpus": "eu-ai-act/2026-07-27",
            "correspondances": rapprochement.version,
            "matrice": matrice.matrice_version,
            "matrice_commit": matrice.commit_source,
            "matrice_empreintes": matrice.empreintes,
            "registre": registre.registre_version,
            "registre_commit": registre.commit_source,
            "registre_schema": registre.schema_version,
            "catalogue_de_taches": catalogue.version,
            "jeu_d_hypotheses": JEU_DE_REFERENCE,
            "profil_de_reference": f"{role} / {categorie} / {jour.isoformat()}",
        },
        "les_voies_et_leurs_prerequis": {
            "pourquoi": (
                "🔴 La voie dit ce qui PRODUIT la preuve d une capacite ; elle est "
                "declaree au registre canonique. Le prerequis dit ce qui doit "
                "EXISTER chez le client ; c est une regle de ce moteur. Les deux "
                "sont separes a dessein : le registre ne connait aucun client."
            ),
            "table": dict(PREREQUIS_PAR_VOIE),
            "par_voie_au_registre": {
                voie: len(registre.par_voie(voie))
                for voie in sorted(set(registre.voies.values()))
            },
        },
        "le_terrain_MED_et_ce_qu_il_etablit": {
            "terrain": med.terrain,
            "protocole": med.version,
            "ce_qui_est_MESURE": (
                f"le temps MACHINE de {len(med.mesures)} outils, median sur 5 "
                "repetitions. 🔴 C est un PLANCHER du residuel, pas le residuel."
            ),
            "ce_qui_RESTE_a_mesurer": [
                f"{x['duree']} / {x['bras']} / {x['composante']}"
                for x in med.reste_a_mesurer
            ],
            "consequence_sur_cette_jointure": (
                "🔴 MED ne releve l etat d AUCUNE duree du catalogue : le temps "
                "humain actif n est pas mesure, et c est lui qu on paie. Les "
                "maillons MESURES de cette chaine sont l axe TOPOLOGIE -- 44 "
                "phases resolues contre des octets -- et la VOIE DE PRODUCTION, "
                "declaree capacite par capacite. Les heures restent `simule`."
            ),
        },
        "le_temoin_SANS_situation": {
            "pourquoi": (
                "🔴 Sans lui, on ne saurait pas si la situation change quelque "
                "chose -- et une jointure qui ne change rien n a pas d objet."
            ),
            "couverture": {
                "entierement_couvertes": sans_situation.entierement_couvertes,
                "partiellement_couvertes": sans_situation.partiellement_couvertes,
                "non_couvertes": sans_situation.non_couvertes,
                "hors_portee_technique": sans_situation.hors_portee_technique,
            },
            "heures_economisees_h": sans_situation.heures_economisees.nombre,
            "etat": sans_situation.heures_economisees.etat,
        },
        "la_contre_preuve_du_contrat_de_raccord": {
            "ce_qu_elle_exige": (
                "A exigences couvertes EGALES, un client executant une topologie "
                "`non_supporte` doit obtenir un resultat DIFFERENT d un client "
                "executant une topologie `demontre`. Si les deux sont identiques, "
                "le calcul ignore la topologie -- et il n a plus d objet."
            ),
            "valeurs_distinctes_d_heures": distinctes,
            "satisfaite": len(distinctes) > 1,
            "mesure": {
                "connecteur_mesurable_seul": heures["connecteur_mesurable_seul"],
                "aucune_source": heures["aucune_source"],
            },
            "⚠_et_elle_a_ECHOUE_a_la_premiere_implementation": (
                "La premiere version prenait le minimum sur TOUTES les capacites "
                "candidates : les trois topologies eprouvees rendaient un "
                "resultat identique. Une regle qui se declenche toujours n est "
                "pas de la prudence."
            ),
        },
        "l_AVANT_APRES": {
            "pourquoi": (
                "🔴 Les deux chiffres du proxy, figes depuis la CI du 2026-12-01 "
                "(run 46762567134). Ils ne sont pas recalcules : le proxy n existe "
                "plus."
            ),
            "proxy_connecteur_observe_h": 14.75,
            "proxy_connecteur_refuse_h": 4.39,
            "apres": {
                "campagne_seule_sans_connecteur": heures[
                    "campagne_seule_sans_connecteur"
                ],
                "aucune_source": heures["aucune_source"],
                "engagement_non_renseigne": heures["engagement_non_renseigne"],
            },
            "gains": [
                "🔴 Sous-estimation corrigee : un client sans connecteur mais avec "
                f"campagnes obtenait 4,39 h ; il obtient "
                f"{heures['campagne_seule_sans_connecteur'][0]} h -- le proxy "
                "sous-estimait de 70 %.",
                "🔴 Sur-estimation corrigee dans l autre sens : un client sans "
                "AUCUNE source obtenait 4,39 h ; il obtient "
                f"{heures['aucune_source'][0]} h. Le proxy ne pouvait jamais "
                "rendre zero.",
                "🟢 Incertitude rendue VISIBLE : un engagement non renseigne rend "
                f"{heures['engagement_non_renseigne']} au lieu d un nombre unique.",
            ],
        },
        "decomptes": {
            "situations": len(lignes),
            "topologies_de_la_matrice": len(matrice.topologies),
            "topologies_qui_observent": len(topologies_qui_observent(matrice)),
            "capacites_comptabilisees_au_registre": len(registre.comptabilisees),
            "capacites_liees_par_la_matrice": len(matrice.capacites_citees),
            "voies_declarees_au_registre": len(set(registre.voies.values())),
        },
        "jointures": lignes,
        # 🔴 `E3` : les HUIT profils, les CINQ situations, les TROIS
        # scenarios. C est ce que la surface lisible consomme desormais.
        "jointures_par_profil": par_profil,
        "limites": [
            "🔴 Aucune duree n est mesuree. Le resultat economique est `simule`, "
            "et la situation n y change rien : elle agit sur la COUVERTURE.",
            "🔴 Les situations sont DECLAREES. `campagne` et `dossier` ne sont pas "
            "derivables du code : ce sont des faits d engagement. Seule la source "
            "`connecteur` est derivee de la matrice.",
            f"🔴 Le palier {PALIER_DE_VERIFICATION_PAR_UN_TIERS!r} n est "
            "atteint que par une topologie dont la MATRICE declare "
            "`verification_autonome: demontre` -- UNE seule le fait au "
            "2026-12-03. ⚠ Il ne dit NI l exactitude des mesures, NI leur "
            "validite juridique, NI l ancrage de la COMPOSITION du dossier.",
            "⚠ Les champs prefixes `DIAGNOSTIC_` ne s additionnent PAS avec les "
            "effectifs d exigences : une exigence y tombe dans plusieurs cases.",
            "⚠ Un seul profil de reference et un seul jeu d hypotheses. Les huit "
            "profils et les trois jeux restent dans `economie/resultats/`.",
            "⚠ La table `voie -> prerequis` est une REGLE de ce moteur, revisable. "
            "Elle dit ce qu une voie exige chez un client, et le registre ne la "
            "connait pas -- a dessein.",
            *avertissements,
        ],
    }


def main(argv: list[str] | None = None) -> int:
    analyseur = argparse.ArgumentParser(description="produire la jointure P7")
    analyseur.add_argument(
        "--verifier",
        action="store_true",
        help=(
            "Ne rien ecrire : recalculer et COMPARER a l artefact archive. 🔴 C est "
            "l etape qui attrape une derive silencieuse."
        ),
    )
    arguments = analyseur.parse_args(argv)

    document = construire()
    rendu = json.dumps(document, ensure_ascii=False, indent=1) + "\n"

    if arguments.verifier:
        if not SORTIE.is_file():
            print(f"[ABSENT] {SORTIE} -- rien a comparer. Ce n est PAS un accord.")
            return 3
        if SORTIE.read_text(encoding="utf-8") == rendu:
            print(f"[A JOUR] {SORTIE.name} -- {len(document['jointures'])} situations")
            return 0
        print(
            f"[DERIVE] {SORTIE.name} ne correspond plus au recalcul. Une duree, un "
            "parametre, une correspondance, une voie ou un etat de topologie a "
            "change sans regeneration."
        )
        return 1

    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    with SORTIE.open("w", encoding="utf-8", newline="\n") as flux:
        flux.write(rendu)

    print(f"[ECRIT] {SORTIE}")
    for ligne in document["jointures"]:
        bas = ligne["plancher"]["heures_economisees_h"]
        haut = ligne["plafond"]["heures_economisees_h"]
        serree = "serree" if ligne["fourchette_serree"] else f"ecart {ligne['ecart_exigences_mobilisables']}"
        print(f"  {ligne['situation']:34} {bas:6.2f} .. {haut:6.2f} h   ({serree})")
    print()
    for gain in document["l_AVANT_APRES"]["gains"]:
        print(" ", gain)
    return 0


if __name__ == "__main__":
    sys.exit(main())
