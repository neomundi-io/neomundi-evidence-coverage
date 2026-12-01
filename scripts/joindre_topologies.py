"""P7 — produire la jointure topologie × couverture × economie, et la verifier.

## Ce que ce script rend, et ce qu il ne rend pas

Il joint, pour **chacune des topologies de la matrice**, un perimetre
reglementaire de reference, et il passe la couverture **reventilee** au moteur
economique **inchange**.

🔴 **Aucun nombre n est calcule ici.** Le script orchestre : `applicabilite`,
`correspondances`, `jointure`, `contribution`, `economie`. Si l un change,
l artefact change avec lui -- et `--verifier` l attrape.

## 🔴 `--verifier` : la porte contre la derive silencieuse

Le mode `--verifier` recalcule tout et **compare a l artefact archive**. Une
duree, un parametre ou un etat de topologie qui change sans regeneration fait
rougir. ⚠ C est la meme discipline que `simuler_economie.py --verifier`.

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
    PALIER_GELE,
    contribution_sous_topologie,
    joindre,
    topologies_qui_observent,
    verifier_la_compatibilite,
)
from neomundi_coverage.registre_capacites import charger as charger_registre
from neomundi_coverage.topologies import charger as charger_matrice

RACINE = Path(__file__).resolve().parents[1]
CORPUS = RACINE / "corpus" / "eu-ai-act" / "2026-07-27"
V1 = RACINE / "correspondances" / "eu-ai-act" / "2026-07-27" / "v1"
TACHES = RACINE / "economie" / "taches" / "2026-12-01"
HYPOTHESES = RACINE / "economie" / "hypotheses" / "2026-12-01"
MED = RACINE / "experimentation" / "c06" / "2026-12-01"
SORTIE = RACINE / "jointure" / "eu-ai-act" / "2026-12-01" / "jointure.json"

#: 🔴 Le profil de reference de la demonstration, et il est DECLARE.
#:
#: ⚠ `provider / annex_iii_high_risk` au 2026-12-01 rend ZERO exigence
#: applicable -- les obligations arrivent au 2027-12-02. Une demonstration a
#: cette date ne montrerait rien, et un zero se lit comme un resultat. La date
#: de reference est donc posterieure, et elle est ecrite ici.
PROFIL_DE_REFERENCE: tuple[str, str, date] = (
    "provider",
    "annex_iii_high_risk",
    date(2028, 1, 1),
)

#: Le jeu d hypotheses de reference. ⚠ `prudent` : le moins flatteur des trois.
JEU_DE_REFERENCE: str = "prudent"

if hasattr(sys.stdout, "reconfigure"):
    # 🔴 COV-001 : la console Windows est en cp1252 et les emoji la font lever.
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")


def construire() -> dict[str, Any]:
    """Assembler la jointure complete. Rien n est calcule ici."""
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

    # Le temoin SANS topologie : la couverture POTENTIELLE, telle qu elle est
    # publiee aujourd hui. 🔴 Sans elle, on ne saurait pas si la topologie
    # change quelque chose -- et une jointure qui ne change rien n a pas d objet.
    sans_topologie = calculer(contribution(perim, rapprochement), catalogue, jeu)

    lignes: list[dict[str, Any]] = []
    for topologie in matrice.topologies:
        jointure = joindre(topologie.identifiant, perim, rapprochement, matrice, registre)
        contrib = contribution_sous_topologie(jointure, perim)
        resultat = calculer(contrib, catalogue, jeu)
        decomptes = jointure.decomptes()
        ventilation = contrib.decomptes()
        lignes.append(
            {
                "topologie": topologie.identifiant,
                "libelle": topologie.libelle,
                "integration": topologie.integration,
                "etat": topologie.etat,
                "niveau_de_preuve": topologie.niveau_de_preuve,
                "role": topologie.role,
                "observations_possibles": jointure.observations,
                "pourquoi_les_observations": jointure.pourquoi_les_observations,
                "exigences_applicables": decomptes["exigences_applicables"],
                "exigences_sensibles_a_la_topologie": decomptes[
                    "exigences_sensibles_a_la_topologie"
                ],
                "exigences_qui_apportent": decomptes["exigences_qui_apportent"],
                "exigences_par_palier": decomptes["exigences_par_palier"],
                "DIAGNOSTIC_couples_exigence_capacite_par_palier": decomptes[
                    "DIAGNOSTIC_couples_exigence_capacite_par_palier"
                ],
                "exigences_degradees_par_la_topologie": decomptes[
                    "exigences_degradees_par_la_topologie"
                ],
                "palier_de_la_chaine": decomptes["palier_de_la_chaine"],
                "couverture_sous_topologie": {
                    "entierement_couvertes": ventilation["entierement_couvertes"],
                    "partiellement_couvertes": ventilation["partiellement_couvertes"],
                    "non_couvertes": ventilation["non_couvertes"],
                    "hors_portee_technique": ventilation["hors_portee_technique"],
                },
                "economie": {
                    "heures_economisees_h": resultat.heures_economisees.nombre,
                    "etat": resultat.heures_economisees.etat,
                    "par_etat": dict(resultat.heures_evitees_par_etat),
                },
            }
        )

    observantes = topologies_qui_observent(matrice)
    heures = {x["topologie"]: x["economie"]["heures_economisees_h"] for x in lignes}
    distinctes = sorted(set(heures.values()))

    return {
        "document": "jointure-topologies-couverture-economie",
        "schema_version": 1,
        "jointure_version": "2026-12-01",
        "ce_que_ce_fichier_est": (
            "P7 : pour chaque topologie de la matrice, les capacites documentaires "
            "mobilisables sur un perimetre reglementaire, leur palier de "
            "demonstration, la couverture REVENTILEE et le resultat du moteur "
            "economique INCHANGE."
        ),
        "ce_que_ce_fichier_N_EST_PAS": [
            "🔴 Ce n est PAS un verdict de conformite. Une correspondance documente "
            "une CONTRIBUTION, et un palier dit ou cette contribution a ete "
            "demontree.",
            "🔴 Ce n est PAS un devis. AUCUNE duree de la chaine n est mesuree : "
            "toutes sont `estime`, et le resultat sort donc `simule`. La topologie "
            "change la COUVERTURE, jamais l etat d une duree.",
            "⚠ Ce n est PAS une mesure de ce que fait un client : c est ce que la "
            "matrice etablit pour une topologie, sur UN profil de reference.",
        ],
        "provenance": {
            "corpus": "eu-ai-act/2026-07-27",
            "correspondances": rapprochement.version,
            "matrice": matrice.matrice_version,
            "matrice_commit": matrice.commit_source,
            "matrice_empreintes": matrice.empreintes,
            "registre_de_capacites_commit": registre.commit_source,
            "catalogue_de_taches": catalogue.version,
            "jeu_d_hypotheses": JEU_DE_REFERENCE,
            "profil_de_reference": f"{role} / {categorie} / {jour.isoformat()}",
        },
        "le_terrain_MED_et_ce_qu_il_etablit": {
            "terrain": med.terrain,
            "protocole": med.version,
            "ce_qui_est_MESURE": (
                "le temps MACHINE de chaque outil de production documentaire "
                f"assistee, median sur 5 repetitions -- {len(med.mesures)} mesures. "
                "🔴 C est un PLANCHER du residuel, pas le residuel."
            ),
            "ce_qui_RESTE_a_mesurer": [
                f"{x['duree']} / {x['bras']} / {x['composante']}"
                for x in med.reste_a_mesurer
            ],
            "consequence_sur_cette_jointure": (
                "🔴 MED ne releve l etat d AUCUNE duree du catalogue : le temps "
                "humain actif n est pas mesure, et c est lui qu on paie. Le seul "
                "maillon MESURE de cette chaine est l axe TOPOLOGIE -- 44 phases "
                "resolues contre les octets de releves d execution reels. Les "
                "heures, elles, restent `simule`."
            ),
        },
        "le_temoin_SANS_topologie": {
            "pourquoi": (
                "🔴 Sans lui, on ne saurait pas si la topologie change quelque "
                "chose -- et une jointure qui ne change rien n a pas d objet."
            ),
            "couverture": {
                "entierement_couvertes": sans_topologie.entierement_couvertes,
                "partiellement_couvertes": sans_topologie.partiellement_couvertes,
                "non_couvertes": sans_topologie.non_couvertes,
                "hors_portee_technique": sans_topologie.hors_portee_technique,
            },
            "heures_economisees_h": sans_topologie.heures_economisees.nombre,
            "etat": sans_topologie.heures_economisees.etat,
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
            "exemple": {
                "topologie_qui_observe": "TOPO-N8N-HTTP-REQUEST-USAGE-FOURNISSEUR",
                "heures": heures.get("TOPO-N8N-HTTP-REQUEST-USAGE-FOURNISSEUR"),
                "topologie_qui_refuse": "TOPO-N8N-AI-AGENT-ET-SOUS-NOEUD",
                "heures_": heures.get("TOPO-N8N-AI-AGENT-ET-SOUS-NOEUD"),
            },
        },
        "decomptes": {
            "topologies": len(lignes),
            "topologies_qui_observent": len(observantes),
            "topologies_qui_n_observent_pas": len(lignes) - len(observantes),
            "capacites_liees_par_la_matrice": len(matrice.capacites_citees),
            "capacites_comptabilisees_au_registre": len(registre.comptabilisees),
            "capacites_du_registre_SANS_topologie": len(
                registre.comptabilisees - matrice.capacites_citees
            ),
        },
        "jointures": lignes,
        "limites": [
            "🔴 `sensible_a_la_topologie` est un PROXY : rien dans les "
            "correspondances ne declare de quelle voie d observation une "
            "contribution depend -- connecteur, campagne Station, assemblage de "
            "dossier. Cette donnee MANQUE.",
            "🔴 L INCOMPATIBILITE DE GRANULARITE, mesuree : la matrice lie "
            f"{len(matrice.capacites_citees)} capacites, les correspondances en "
            "citent 25, et AUCUNE exigence contributive n a toutes ses capacites "
            "liees -- au mieux 2 sur 5. Quatre exigences contributives n en ont "
            "aucune : elles reposent sur les campagnes Station ou l assemblage de "
            "dossier, et aucune topologie de connecteur ne les gouverne.",
            f"🔴 Le palier {PALIER_GELE!r} est GELE par `EVPACK-040` et reste vide "
            "sur toutes les topologies. La chaine ne peut pas depasser "
            "`demontre_par_preuve`.",
            "🔴 Aucune duree n est mesuree. Le resultat economique est `simule`, et "
            "la topologie n y change rien : elle agit sur la COUVERTURE.",
            "⚠ `DIAGNOSTIC_couples_exigence_capacite_par_palier` ne s additionne "
            "PAS avec `exigences_par_palier` : une exigence y tombe dans plusieurs "
            "cases, parce qu elle cite plusieurs capacites.",
            "⚠ Un seul profil de reference et un seul jeu d hypotheses. Les huit "
            "profils et les trois jeux restent dans `economie/resultats/`.",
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
        archive = SORTIE.read_text(encoding="utf-8")
        if archive == rendu:
            print(f"[A JOUR] {SORTIE.name} -- {len(document['jointures'])} jointures")
            return 0
        print(
            f"[DERIVE] {SORTIE.name} ne correspond plus au recalcul. Une duree, un "
            "parametre, une correspondance ou un etat de topologie a change sans "
            "regeneration."
        )
        return 1

    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    with SORTIE.open("w", encoding="utf-8", newline="\n") as flux:
        flux.write(rendu)

    decomptes = document["decomptes"]
    contre = document["la_contre_preuve_du_contrat_de_raccord"]
    print(f"[ECRIT] {SORTIE}")
    print(f"  topologies            : {decomptes['topologies']}")
    print(f"  dont OBSERVENT        : {decomptes['topologies_qui_observent']}")
    print(f"  capacites liees       : {decomptes['capacites_liees_par_la_matrice']}")
    print(
        f"  capacites du registre SANS topologie : "
        f"{decomptes['capacites_du_registre_SANS_topologie']}"
    )
    print(f"  contre-preuve du contrat satisfaite  : {contre['satisfaite']}")
    print(f"  valeurs distinctes d heures          : {contre['valeurs_distinctes_d_heures']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
