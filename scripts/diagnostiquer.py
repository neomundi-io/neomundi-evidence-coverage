"""`E4` — produire la restitution d'un diagnostic déclaratif d'infrastructure.

## Ce que ce script fait

Il **orchestre**, il ne calcule pas. Pour chaque déclaration d'infrastructure,
il enchaîne les moteurs **existants** et rassemble leurs sorties :

```
six réponses
   → diagnostic.depuis_reponses()   refus, réserves, contradictions nommées
   → diagnostic.vers_profil()       le profil réglementaire
   → diagnostic.vers_situation()    la Situation que la jointure consomme
   → jointure.joindre()             les capacités mobilisables, par borne
   → contribution_sous_situation()  la couverture reventilée
   → economie.calculer()            les heures, par scénario et par borne
```

🔴 **Aucun moteur nouveau.** Le lot `E4` ajoute un **contrat d'entrée** et une
**restitution** ; tout le calcul existait avant lui, et le refaire aurait créé
une seconde implémentation — la faute déjà payée par le calculateur
JavaScript, dont la divergence n'est détectée que par un comparateur dédié.

## Les codes de retour

| code | sens |
|---|---|
| `0` | écrit, ou à jour en `--verifier` |
| `1` | `--verifier` : l'artefact ne correspond plus |
| `2` | une déclaration est **refusée** — et le refus la nomme |
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]

from neomundi_coverage.applicabilite import charger as charger_exigences  # noqa: E402
from neomundi_coverage.applicabilite import perimetre  # noqa: E402
from neomundi_coverage.contribution import contribution  # noqa: E402
from neomundi_coverage.correspondances import charger as charger_rap  # noqa: E402
from neomundi_coverage.diagnostic import (  # noqa: E402
    DiagnosticRefuse,
    topologies_compatibles,
    vers_profil,
)
from neomundi_coverage.diagnostic import (  # noqa: E402
    charger as charger_declaration,
)
from neomundi_coverage.economie import (  # noqa: E402
    calculer,
    charger_catalogue,
    charger_jeux,
)
from neomundi_coverage.inspection import (  # noqa: E402
    fusionner,
    inspecter_dossier,
    inspecter_releves,
)
from neomundi_coverage.jointure import (  # noqa: E402
    BORNES,
    contribution_sous_situation,
    joindre,
)
from neomundi_coverage.registre_capacites import charger as charger_registre  # noqa: E402
from neomundi_coverage.topologies import charger as charger_matrice  # noqa: E402

RACINE = Path(__file__).resolve().parents[1]
CORPUS = RACINE / "corpus" / "eu-ai-act" / "2026-07-27"
V1 = RACINE / "correspondances" / "eu-ai-act" / "2026-07-27" / "v1"
TACHES = RACINE / "economie" / "taches" / "2026-12-01"
HYPOTHESES = RACINE / "economie" / "hypotheses" / "2026-12-01"
DECLARATIONS = RACINE / "diagnostic" / "declarations" / "2026-12-02"
SORTIE = RACINE / "diagnostic" / "resultats" / "2026-12-02" / "diagnostics.json"

#: 🔴 `E5`. Les deux sources d inspection, versees a l octet avec leur
#: provenance. ⚠ Leurs PERIMETRES sont differents, et c est tout l objet du
#: lot : les releves disent ce que NeoMundi sait faire, le dossier dit ce qu un
#: dossier porte. Seul le second peut surclasser la declaration d un client.
RELEVES = RACINE / "inspection" / "releves-temoins"
DOSSIER_TEMOIN = RACINE / "inspection" / "dossier-temoin" / "observations.json"

#: ⚠ La date de reference des constats. Elle est un PARAMETRE et non
#: `date.today()` : un artefact qui lit l horloge n est pas reproductible, et
#: `--verifier` rougirait chaque jour sans qu aucune donnee ait bouge.
AUJOURD_HUI = date(2026, 12, 2)

#: 🔴 Les prochaines étapes, et chacune nomme ce qu'elle lèverait. Une liste
#: d'étapes sans l'effet de chacune est un argumentaire, pas un parcours.
PROCHAINES_ETAPES: tuple[dict[str, str], ...] = (
    {
        "etape": "connecter une intégration qualifiée",
        "ce_que_cela_leve": (
            "la source `connecteur` cesse d être déclarée pour devenir "
            "DÉRIVÉE de la matrice — et elle l est déjà aujourd hui, dès que "
            "l intégration est nommée"
        ),
        "ce_que_cela_ne_leve_PAS": (
            "🔴 que l intégration TOURNE chez vous. Une topologie `demontre` "
            "l est sur notre banc. Le niveau `inspecte` n existe pas encore — "
            "c est le lot `E5`"
        ),
    },
    {
        "etape": "conduire une campagne de mesure",
        "ce_que_cela_leve": (
            "la source `campagne` passe de `inconnu` à un état constaté, et la "
            "fourchette se resserre"
        ),
        "ce_que_cela_ne_leve_PAS": (
            "aucune heure ne devient mesurée pour autant : les durées du "
            "catalogue restent `estime`"
        ),
    },
    {
        "etape": "assembler un dossier de preuves",
        "ce_que_cela_leve": (
            "les capacités d assemblage et de vérification deviennent "
            "mobilisables — ce sont elles qui manquent le plus souvent"
        ),
        "ce_que_cela_ne_leve_PAS": (
            "⚠ un dossier bâti sur des identifiants explicites est un "
            "ÉCHANTILLON, jamais une période : `EVPACK-004` reste ouvert"
        ),
    },
    {
        "etape": "faire relire les correspondances par un juriste",
        "ce_que_cela_leve": (
            "la possibilité d une allégation publique. Aujourd hui : "
            "0 interprétation relue sur 119 articles"
        ),
        "ce_que_cela_ne_leve_PAS": (
            "🔴 rien d une conformité : une contribution documentaire n est "
            "pas une conformité réglementaire, et le domaine des niveaux ne "
            "contient aucun `compliant`"
        ),
    },
)


#: 🔴 `REFUS-SECOND-CATALOGUE` du contrat de raccord : aucun JSON hors de la
#: matrice et de la jointure ne doit porter un identifiant `TOPO-`. Un second
#: endroit qui NOMME les topologies pourrit en silence des qu une est renommee.
#:
#: ⚠ Le motif que la matrice DERIVE les cite nommement, et c est legitime la ou
#: il est produit. Ici, il est redacte -- le nombre est conserve, le nom renvoie
#: a la seule autorite qui a le droit de le porter. 🟢 Et la restitution n y
#: perd rien d utile : un prospect ne lit pas `TOPO-N8N-CLOUD`.
_MOTIF_TOPOLOGIE = re.compile(r"TOPO-[A-Z0-9-]+")


def _sans_identifiants_de_topologie(texte: str) -> str:
    """Redacter les identifiants de topologie, en DISANT qu on les redacte."""
    combien = len(set(_MOTIF_TOPOLOGIE.findall(texte)))
    if not combien:
        return texte
    redacte = _MOTIF_TOPOLOGIE.sub("<topologie>", texte)
    return (
        f"{redacte} ⚠ {combien} identifiant(s) de topologie redacte(s) ici : "
        f"`REFUS-SECOND-CATALOGUE` reserve leur nom a la matrice et a la "
        f"jointure, qui sont les seules a pouvoir les porter."
    )


def _declarations_triees() -> list[Path]:
    """Les declarations, dans un ordre identique sur TOUTE plateforme.

    🔴 `sorted()` sur des `Path` compare par `PurePath._str_normcase` :
    **minuscule sous Windows**, **sensible a la casse sous POSIX**. Avec un nom
    a majuscules, l ordre differe -- et comme l artefact publie la liste et les
    diagnostics dans cet ordre, il n est alors **pas reproductible**.

    ⚠ Mesure le 2026-12-02 : `--verifier` rendait 0 en local et 1 sur Linux,
    sur deux noms de declaration dont un portait `REELLEMENT`. La porte a fait
    exactement son travail -- sur l autre plateforme.
    """
    return sorted(DECLARATIONS.glob("*.json"), key=lambda c: c.as_posix())


def diagnostiquer(
    chemin: Path,
    *,
    exigences: Any,
    matrice: Any,
    registre: Any,
    rapprochement: Any,
    catalogue: Any,
    jeux: dict[str, Any],
    constats: tuple[Any, ...],
) -> dict[str, Any]:
    """La restitution d'une déclaration, point par point."""
    declaree = charger_declaration(chemin, exigences=exigences, matrice=matrice)
    # 🔴 `E5`. La fusion peut faire monter une source a `inspecte` -- et elle
    # ne le fait QUE si le perimetre du constat couvre le client. Un constat du
    # banc NeoMundi est ECARTE, nomme, et n agit pas.
    #
    # ⚠ La situation est derivee de la declaration FUSIONNEE, par le seul
    # chemin qui sait la batir : deux constructeurs de `Situation`
    # divergeraient.
    fusion = fusionner(
        declaree,
        constats,
        matrice=matrice,
        aujourd_hui=AUJOURD_HUI,
        # 🔴 QUELS artefacts sont ceux de CE client. Sans cette liaison,
        # aucun constat ne s applique -- et c est le bon defaut. La premiere
        # version l omettait, et le constat du dossier temoin s appliquait aux
        # SIX infrastructures synthetiques : `dossier_client` dit la NATURE du
        # sujet, jamais son IDENTITE.
        artefacts_du_client=declaree.artefacts_du_client,
    )
    declaration = fusion.declaration
    profil = vers_profil(declaration, exigences)
    situation = fusion.situation
    perim = perimetre(exigences, profil)
    potentiel = contribution(perim, rapprochement)
    fourchette = joindre(situation, perim, rapprochement, matrice, registre)
    decomptes = fourchette.decomptes()

    bornes: dict[str, Any] = {}
    economie: dict[str, Any] = {}
    for borne in BORNES:
        contrib = contribution_sous_situation(fourchette, perim, borne)
        ventilation = contrib.decomptes()
        bornes[borne] = {
            "sens": (
                "ce qui est ACQUIS — toute source inconnue comptée absente"
                if borne == "plancher"
                else "ce qui est AU MIEUX — toute source inconnue comptée disponible"
            ),
            "exigences_mobilisables": decomptes[borne]["exigences_mobilisables"],
            "exigences_degradees": decomptes[borne]["exigences_degradees"],
            "capacites_distinctes_mobilisables": ventilation[
                "capacites_distinctes_mobilisables"
            ],
            "couverture": {
                "entierement_couvertes": ventilation["entierement_couvertes"],
                "partiellement_couvertes": ventilation["partiellement_couvertes"],
                "non_couvertes": ventilation["non_couvertes"],
                "hors_portee_technique": ventilation["hors_portee_technique"],
            },
        }
        for nom, jeu in jeux.items():
            resultat = calculer(contrib, catalogue, jeu)
            # 🔴 On LIT le rendu du moteur, on ne le refait pas. Sa regle est
            # `etat if valeur.calculable else "non_calculable"` : la reecrire
            # ici aurait cree une SECONDE convention, et la premiere version de
            # ce script publiait `simule` pour un prix ABSENT -- ce qui se lit
            # comme un prix simule qui existe.
            publie = resultat.decomptes()
            entree = economie.setdefault(nom, {})
            for cle, source in (
                ("heures_evitees", "5_heures_economisees_h"),
                ("reference", "3_temps_sans_neomundi_h"),
                ("residuel", "4_temps_residuel_h"),
                ("etp_libere", "6_etp_libere"),
                ("economies_brutes_eur", "7_economies_brutes_eur"),
                ("prix_neomundi_eur", "8_prix_neomundi_eur"),
                ("economies_nettes_eur", "9_economies_nettes_eur"),
                ("roi", "9_roi"),
            ):
                rendu = publie[source]
                entree[f"{borne}_{cle}"] = rendu["valeur"]
                entree[f"{borne}_{cle}_etat"] = rendu["etat"]
            entree[borne + "_alertes"] = list(resultat.alertes)

    return {
        "declaration": declaration.pour_restitution(),
        "profil": {
            "libelle": (
                f"{declaration.role.valeur} / {declaration.categorie.valeur} "
                f"/ {declaration.date_d_evaluation.valeur}"
            ),
            "exigences_applicables": potentiel.decomptes()[
                "denominateur_exigences_applicables"
            ],
            "applicabilite_indeterminee": potentiel.decomptes()["applicabilite_indeterminee"],
        },
        "potentiel_theorique": {
            "pourquoi": (
                "🔴 Ce que NeoMundi POURRAIT documenter pour ce profil, toutes "
                "sources d observation supposées disponibles. Ce n est PAS "
                "votre situation — c est la borne haute du catalogue, et "
                "l écart avec votre situation est l information utile."
            ),
            "capacites_distinctes_mobilisables": potentiel.decomptes()[
                "capacites_distinctes_mobilisables"
            ],
            "couverture": {
                "entierement_couvertes": potentiel.decomptes()["entierement_couvertes"],
                "partiellement_couvertes": potentiel.decomptes()["partiellement_couvertes"],
                "non_couvertes": potentiel.decomptes()["non_couvertes"],
                "hors_portee_technique": potentiel.decomptes()["hors_portee_technique"],
            },
        },
        "situation_declaree": {
            "sources": dict(situation.sources),
            "pourquoi_les_sources": {
                source: _sans_identifiants_de_topologie(motif)
                for source, motif in situation.pourquoi.items()
            },
            "sources_inconnues": list(situation.inconnues),
            # 🔴 DECOMPTEES, et jamais NOMMEES. `REFUS-SECOND-CATALOGUE` du
            # contrat de raccord interdit qu un JSON hors de la matrice porte
            # un identifiant `TOPO-` : ce serait un second catalogue, et une
            # topologie renommee y laisserait une reference morte en silence.
            # ⚠ Un controle du depot le mesure, et il a refuse cet artefact a
            # sa premiere version -- le garde-fou a servi.
            # 🟢 Et la restitution n y perd rien : un prospect ne lit pas
            # `TOPO-N8N-CLOUD`, il lit « n8n, 6 topologies qualifiees, 1 qui
            # observe ».
            "topologies_cablees_decomptees": {
                "total": len(situation.topologies),
                "ou_les_nommer": (
                    "jointure/eu-ai-act/2026-12-02/jointure.json, et la "
                    "matrice elle-meme -- seules autorites a les nommer"
                ),
            },
            "fourchette_serree": fourchette.serree,
            "ecart_exigences_mobilisables": decomptes["ecart_exigences_mobilisables"],
        },
        "integrations": topologies_compatibles(declaration, matrice),
        # 🔴 `E5` : ce que les constats changent, et ce qu ils ne POUVAIENT pas
        # changer. Les ecartes sont rendus avec leur raison : une exclusion
        # qu on ne voit pas est une couverture qu on surestime.
        "inspection": fusion.pour_restitution(),
        "plancher": bornes["plancher"],
        "plafond": bornes["plafond"],
        "economie_par_scenario": economie,
        "exigences": [
            {
                "exigence": ligne.exigence,
                "article": ligne.article,
                "annexe": ligne.annexe,
                "couverture_du_besoin": ligne.couverture_du_besoin,
                "capacites_candidates": list(ligne.capacites_candidates),
                "besoin_de_preuve": ligne.besoin_de_preuve,
                "ce_qui_reste_a_votre_charge": ligne.ce_qui_manque,
            }
            for ligne in potentiel.lignes
        ],
        "taches_residuelles": [
            {
                "tache": tache.identifiant,
                "libelle": tache.libelle,
                "famille": tache.famille,
                "unite": tache.unite,
                "frequence_par_an": tache.frequence_par_an,
                "heures_de_reference": tache.reference_h,
                "heures_residuelles_couverture_totale": (tache.residuel_total_h),
                "heures_residuelles_couverture_partielle": (tache.residuel_partiel_h),
                "etat_par_duree": dict(tache.etats),
            }
            for tache in catalogue.taches
        ],
        "prochaines_etapes": [dict(x) for x in PROCHAINES_ETAPES],
    }


def construire() -> dict[str, Any]:
    exigences = charger_exigences(CORPUS)
    matrice = charger_matrice()
    registre = charger_registre()
    rapprochement = charger_rap(V1, CORPUS, registre)
    catalogue = charger_catalogue(TACHES)
    jeux = charger_jeux(HYPOTHESES)

    # 🔴 Les constats sont releves UNE fois, sur des octets verses avec leur
    # provenance. ⚠ `inspecter_releves` lit le PERIMETRE dans l artefact --
    # `role: devrel-verify*`, `excluded_from` -- et c est lui qui interdit a
    # ces constats de surclasser la declaration d un client.
    constats = (
        *inspecter_releves(
            RELEVES,
            integrations=tuple(sorted(matrice.integrations)),
            date_declaree=AUJOURD_HUI.isoformat(),
        ),
        inspecter_dossier(
            DOSSIER_TEMOIN,
            identifiant="eu-ai-act-v1-2026-11",
            date_declaree=AUJOURD_HUI.isoformat(),
        ),
    )

    rendus = [
        diagnostiquer(
            chemin,
            exigences=exigences,
            matrice=matrice,
            registre=registre,
            rapprochement=rapprochement,
            catalogue=catalogue,
            jeux=jeux,
            constats=constats,
        )
        # 🔴 `key=` obligatoire : voir la note de `_declarations_triees`.
        for chemin in _declarations_triees()
    ]

    return {
        "document": "diagnostics-declaratifs-d-infrastructure",
        "schema_version": 1,
        "diagnostics_version": "2026-12-02",
        "ce_que_ce_fichier_est": (
            "`E4` : pour chaque infrastructure DÉCLARÉE, le périmètre "
            "réglementaire applicable, les intégrations potentiellement "
            "compatibles, les capacités mobilisables, la contribution "
            "documentaire et ses limites, les tâches restant à la charge de "
            "l organisation, et les heures en FOURCHETTE — sur les deux bornes "
            "et les trois scénarios."
        ),
        "ce_que_ce_fichier_N_EST_PAS": [
            "🔴 Ce ne sont PAS des clients réels. Les six infrastructures sont "
            "SYNTHÉTIQUES, choisies pour que chaque cas de lecture utile soit "
            "visible — y compris la contradiction et l intégration déclarée "
            "sans être opérationnelle.",
            "🔴 Ce n est PAS un verdict de conformité. Une correspondance "
            "documente une CONTRIBUTION, et le domaine des niveaux ne contient "
            "aucun `compliant`.",
            "🔴 Ce n est PAS une mesure. Les niveaux atteints sont `declare`, "
            "`derive` et -- depuis `E5` -- `inspecte` ; `mesure` reste hors "
            "périmètre (`E6`). Aucune heure n est chronométrée, et monter à "
            "`inspecte` ne change AUCUN état économique : les deux axes sont "
            "indépendants et ne se somment jamais.",
            "⚠ Ce n est PAS un devis : le prix NeoMundi est absent, donc les "
            "économies nettes et le ROI sortent `non_calculable`.",
        ],
        "les_quatre_niveaux_de_connaissance": {
            "declare": "dit par le client, et contestable auprès de lui",
            "derive": (
                "établi depuis un artefact à empreinte vérifiée — la matrice des topologies"
            ),
            "inspecte": (
                "🟢 ATTEINT depuis le lot `E5` : constate sur un artefact "
                "verse avec sa provenance, et un champ qui s en reclame doit "
                "NOMMER son temoin. ⚠ Atteint ne veut pas dire partout : sur "
                "la flotte de qualification, UNE declaration sur huit en "
                "porte, parce qu une seule nomme un artefact qui est le sien."
            ),
            "mesure": "🔴 INATTEIGNABLE aujourd hui : lot `E6`",
        },
        "provenance": {
            "corpus": "eu-ai-act/2026-07-27",
            # 🔴 LA TRIPLE DU REFERENTIEL, PROPAGEE. Ce bloc nommait le corpus
            # par son CHEMIN -- `eu-ai-act/2026-07-27` -- donc il ne disait pas
            # de quelle REVISION du referentiel ces diagnostics derivent. Le
            # meme angle mort que `verifier_provenances` avait un etage plus
            # haut : un accord de chemin n est pas une concordance de contenu.
            #
            # ⚠ Mesure le 2026-12-03 : les lots 3 et 4 du C01 ont change
            # 32 lignes de cet artefact -- dix `annexe: null` devenus `"IV"` --
            # sans qu aucun champ de provenance ne bouge. Un artefact qui change
            # sans que sa provenance change est un artefact dont on ne peut pas
            # dater le contenu.
            #
            # 🟢 La valeur n est pas recalculee ici : elle est RECOPIEE de
            # `exigences.json`, qui la tient de la source. Une seconde lecture
            # du referentiel donnerait une seconde verite.
            "corpus_referentiel_commit": exigences.provenance.get("commit"),
            "corpus_referentiel_sha256": exigences.provenance.get("sha256"),
            "corpus_referentiel_revision": exigences.provenance.get(
                "referential_content_revision"
            ),
            "correspondances": rapprochement.version,
            "matrice": matrice.matrice_version,
            "matrice_commit": matrice.commit_source,
            "registre": registre.registre_version,
            "registre_commit": registre.commit_source,
            "catalogue_de_taches": catalogue.version,
            "jeux_d_hypotheses": sorted(jeux),
            "declarations": [p.name for p in _declarations_triees()],
            # 🟢 Celui-ci etait deja correct : il trie des `str`, pas des
            # `Path`. La difference n est pas cosmetique -- c est exactement ce
            # qui separait l artefact Windows de l artefact Linux.
            "releves_d_inspection": sorted(
                p.name for p in RELEVES.glob("*.json") if p.name != "PROVENANCE.json"
            ),
            "dossier_temoin": DOSSIER_TEMOIN.name,
            "date_de_reference_des_constats": AUJOURD_HUI.isoformat(),
        },
        "decomptes": {
            "declarations": len(rendus),
            "integrations_qualifiees": len(matrice.integrations),
            "topologies_de_la_matrice": len(matrice.topologies),
            "capacites_comptabilisees": len(registre.comptabilisees),
            "constats_releves": len(constats),
        },
        "diagnostics": rendus,
        "limites": [
            "🔴 Les six infrastructures sont SYNTHÉTIQUES. Elles éprouvent le "
            "contrat et la chaîne, elles n établissent rien sur un marché.",
            "🔴 Une intégration DÉCLARÉE présente n est pas une intégration "
            "opérationnelle. La matrice dit si une topologie OBSERVE sur notre "
            "banc ; elle ne dit pas qu elle tourne chez ce client. Le cas "
            "`crewai` le montre : deux topologies qualifiées, ZÉRO observante.",
            "⚠ La matrice ne lie que 4 capacités sur 37. La granularité du "
            "diagnostic en dépend directement, et l élargir appartient au "
            "chantier `CAPABILITY-MATRIX`.",
            "🔴 Aucune heure n est mesurée. Toutes les durées sont `estime`, et "
            "le résultat sort `simule` dès qu un paramètre de modèle change une "
            "valeur.",
            "🔴 `E5` : les constats tirés des relevés d exécution portent le "
            "périmètre `banc_neomundi`. Ils établissent ce que NeoMundi sait "
            "faire, JAMAIS ce qui tourne chez un client, et le module refuse "
            "donc qu ils surclassent une déclaration. Les relevés le déclarent "
            "eux-mêmes : `role: devrel-verify*`, `excluded_from`.",
            "🔴 La source `connecteur` n est PAS inspectable depuis un dossier : "
            "sur 248 observations réelles, ZÉRO porte un champ `integration`. "
            "L attribution n est pas reprojetée, et la déduire serait "
            "exactement le proxy supprimé le 2026-12-02.",
            "⚠ `EVPACK-004` : un constat tiré d une projection de dossier est un "
            "ÉCHANTILLON. La clef `exhaustivite` du schéma est absente de la "
            "projection, et aucune affirmation de PÉRIODE n est permise.",
        ],
    }


def main(argv: list[str] | None = None) -> int:
    analyseur = argparse.ArgumentParser(description="Diagnostic declaratif E4")
    analyseur.add_argument("--verifier", action="store_true")
    arguments = analyseur.parse_args(argv)

    try:
        document = construire()
    except DiagnosticRefuse as refus:
        print(f"🔴 DECLARATION REFUSEE : {refus}")
        return 2

    rendu = json.dumps(document, ensure_ascii=False, indent=2) + "\n"

    if arguments.verifier:
        if not SORTIE.is_file():
            print(f"🔴 ABSENT : {SORTIE.relative_to(RACINE)}")
            return 2
        if SORTIE.read_text(encoding="utf-8") == rendu:
            print(f"🟢 A JOUR : {SORTIE.relative_to(RACINE)}")
            return 0
        print(f"🔴 DERIVE : {SORTIE.relative_to(RACINE)} ne correspond plus")
        return 1

    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    SORTIE.write_text(rendu, encoding="utf-8", newline="\n")
    print(f"ecrit : {SORTIE.relative_to(RACINE)} ({len(rendu)} caracteres)")
    for diag in document["diagnostics"]:
        situation = diag["situation_declaree"]
        eco = diag["economie_par_scenario"]["median"]
        bas = eco["plancher_heures_evitees"]
        haut = eco["plafond_heures_evitees"]
        serree = "serree" if situation["fourchette_serree"] else "OUVERTE"
        reserves = len(diag["declaration"]["reserves"])
        contra = len(diag["declaration"]["contradictions"])
        # ⚠ Les DEUX axes, separes. Une contradiction DECLARATIVE oppose
        # deux reponses du client ; une contradiction d INSPECTION oppose sa
        # parole a un constat. Les additionner ferait perdre laquelle est
        # laquelle -- et seule la seconde porte un temoin opposable.
        insp = diag["inspection"]
        contra_i = len(insp["contradictions_declaration_constat"])
        monte = len(insp["surclassees"])
        print(
            f"  {diag['declaration']['libelle']:42} "
            f"{bas:8.2f} .. {haut:8.2f} h  ({serree})"
            f"  reserves={reserves} contradictions={contra}"
            f"  | inspecte={monte} desaccords={contra_i} "
            f"ecartes={len(insp['constats_ecartes'])}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
