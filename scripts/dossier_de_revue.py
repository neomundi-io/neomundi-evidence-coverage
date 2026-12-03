"""`C01` — le dossier de REVUE juridique : trois colonnes qui ne se mélangent pas.

## 🔴 LA SÉPARATION QUI FONDE CE MODULE

Un dossier de revue porte **trois** natures d'information, et les confondre
ruinerait l'exercice :

| nature | d'où elle vient | qui peut la changer |
|---|---|---|
| **le TEXTE SOURCE** | les octets du Journal officiel | personne |
| **l'ANALYSE PRODUITE** | ce dépôt, par lecture de forme | un agent, en le disant |
| **la DÉCISION JURIDIQUE** | le relecteur | lui seul |

🔴 La troisième colonne est **vide** dans tout dossier produit ici, et elle le
reste jusqu'à ce qu'un relecteur la remplisse. ⚠ Une analyse rendue dans la
même colonne qu'une décision se lit comme une décision.

## 🔴 Le domaine fermé des décisions, et pourquoi il n'offre pas « validé »

    accepter               la proposition est retenue telle quelle
    corriger               l interpretation est remplacee, et la nouvelle est fournie
    refuser                la proposition est ecartee
    demander_un_complement le dossier ne suffit pas ; ce qui manque est nomme
    ambiguite_non_resolue  le texte ne permet pas de trancher, et c est un resultat

⚠ **Aucune valeur ne signifie « juridiquement validé »** — pas même `accepter`.
Accepter une proposition d'interprétation ne la valide pas : cela dit qu'elle
est retenue pour la suite. La validation est un acte distinct, qui renseigne
`checked_on` dans le référentiel, et ce module ne l'écrit **jamais**.

## 🔴 Ce que ce module ne fait PAS

* Il n'écrit **aucun** `checked_on`. Le champ est présent, à `null`, et une
  épreuve interdit qu'il soit renseigné par ce chemin.
* Il ne produit **aucune** décision. Le bloc `decision_juridique` est un
  gabarit vide, avec son vocabulaire fermé.
* Il n'invente **aucune** durée ni aucun coût de revue. Il **classe** les
  éléments par difficulté selon des critères explicites, et c'est tout.

## Usage

    python scripts/dossier_de_revue.py --corpus corpus/eu-ai-act/2026-07-27 --lot 1

Codes de sortie :

| code | sens |
|---|---|
| `0` | écrit, ou à jour en `--verifier` |
| `1` | `--verifier` : le dossier ne correspond plus au recalcul |
| `2` | entrée absente, altérée, ou lot inconnu |
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

RACINE = Path(__file__).resolve().parents[1]

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

#: 🔴 Domaine FERMÉ des décisions du relecteur. Aucune ne signifie « validé ».
DECISIONS: tuple[str, ...] = (
    "accepter",
    "corriger",
    "refuser",
    "demander_un_complement",
    "ambiguite_non_resolue",
)

#: 🔴 Domaine FERMÉ de la difficulté de revue, et ses critères sont EXPLICITES.
#: ⚠ Ce n'est **pas** une durée. Classer n'est pas chiffrer, et inventer une
#: durée de validation juridique serait exactement ce que ce chantier refuse.
DIFFICULTES: tuple[str, ...] = ("simple", "complexe", "ambigu")

#: Les sept lots du plan de revue. 🔴 Fermé : un lot inconnu est refusé.
LOTS: dict[str, dict[str, Any]] = {
    "1": {
        "titre": "annexe IV — documentation technique",
        "source": "annexes",
        "filtre": {"annexe": "IV"},
        "pourquoi_ce_lot_d_abord": (
            "Il est le seul a la fois COMPLET, de chapeau `obligation`, et "
            "directement consomme par les Evidence Packs : l article 11(1) "
            "renvoie a cette annexe pour la documentation technique exigee."
        ),
    },
    "2": {
        "titre": "annexe III — classification des systèmes à haut risque",
        "source": "annexes",
        "filtre": {"annexe": "III"},
        "pourquoi_ce_lot_d_abord": (
            "Son chapeau est de nature `definition` : il decide l APPLICABILITE "
            "du regime haut risque, et non une obligation."
        ),
    },
}


class RevueRefusee(Exception):
    """L'entrée est absente, altérée, ou le lot est inconnu."""


def _exiger(condition: bool, message: str) -> None:
    if not condition:
        raise RevueRefusee(message)


def difficulte(element: dict[str, Any]) -> tuple[str, list[str]]:
    """La difficulté de revue d'un élément, et les critères qui l'ont décidée.

    🔴 LES CRITÈRES SONT EXPLICITES, et c'est tout ce que cette fonction
    prétend. Elle **classe** ; elle ne chiffre ni une durée ni un coût.

    | difficulté | critère |
    |---|---|
    | `ambigu` | la force normative n'est pas attribuée, ou la portée est conditionnelle non résolue |
    | `complexe` | la nature de preuve est indéterminée, ou l'élément porte ≥ 2 dépendances, ou ≥ 1 condition |
    | `simple` | aucun des précédents |

    ⚠ L'ordre va du plus difficile au plus simple : un élément à la fois ambigu
    et complexe est **ambigu**. Prendre le moins difficile flatterait le
    volume.
    """
    motifs: list[str] = []
    joint = " ".join(element["ambiguites_conservees"])

    if "chapeau_de_nature_INDETERMINEE" in joint:
        motifs.append("force_normative_non_attribuee")
    if "portee_CONDITIONNELLE_non_resolue" in joint:
        motifs.append("portee_conditionnelle_non_resolue")
    if "destinataire_indetermine" in joint:
        motifs.append("destinataire_indetermine")
    if motifs:
        return "ambigu", motifs

    if element["nature_de_preuve_proposee"] == "indeterminee":
        motifs.append("nature_de_preuve_indeterminee")
    if len(element["dependances_reglementaires"]) >= 2:
        motifs.append(
            f"{len(element['dependances_reglementaires'])}_dependances_a_lire"
        )
    if element["conditions_d_applicabilite"]:
        motifs.append("porte_une_condition_d_applicabilite")
    if motifs:
        return "complexe", motifs

    return "simple", ["aucun_critere_de_difficulte_releve"]


def _acteur_propose(element: dict[str, Any]) -> dict[str, Any]:
    """L'acteur concerné — proposé, ou déclaré indéterminé.

    🔴 Un élément d'annexe ne nomme presque jamais son acteur : c'est l'article
    qui RENVOIE à l'annexe qui le porte. L'annexe IV est appelée par l'article
    11(1), dont l'obligation pèse sur le FOURNISSEUR — mais écrire
    « fournisseur » ici serait une **lecture**, pas une mesure.

    ⚠ Donc : on relève les classes d'acteur que le TEXTE de l'élément nomme, et
    on dit d'où viendrait l'acteur s'il fallait le déduire. Le relecteur
    tranche.
    """
    motif = (
        r"\b(providers?|deployers?|importers?|distributors?"
        r"|authorised representatives?|notified bod(?:y|ies)"
        r"|market surveillance authorit(?:y|ies)|Commission|AI Office"
        r"|Member States?|conformity assessment bod(?:y|ies))\b"
    )
    nommes = sorted({t.group(1).lower() for t in re.finditer(motif, element["texte"], re.I)})
    return {
        "nommes_dans_le_texte_de_l_element": nommes,
        "statut": "propose" if nommes else "indetermine",
        "⚠": (
            "Un element d annexe ne nomme presque jamais son acteur : c est "
            "l article qui RENVOIE a l annexe qui le porte. Deduire l acteur du "
            "renvoi est une LECTURE, et elle appartient au relecteur."
        ),
    }


def _proposition(element: dict[str, Any], difficulte_nom: str) -> dict[str, Any]:
    """Une proposition d'interprétation ARGUMENTÉE, et jamais présentée comme acquise.

    🔴 L'argument est la CHAÎNE qui mène du texte à la proposition, et chacun de
    ses maillons est vérifiable : le chapeau cité, la nature classée, les formes
    relevées. ⚠ Une proposition sans argument vérifiable est une opinion.
    """
    heritee = element["force_normative_heritee"]
    chaine: list[str] = [
        f"Le chapeau de l annexe {element['annexe']} est de nature "
        f"`{heritee['nature']}` : « {heritee['du_chapeau_de_l_annexe'][:160]} »",
        f"Cet element occupe la position {element['exigence_candidate_id']} dans "
        "la hierarchie du Journal officiel.",
    ]
    if heritee["nature"] == "obligation":
        formulation = (
            f"L element pourrait constituer un ELEMENT ATTENDU de la "
            f"documentation imposee par le chapeau de l annexe "
            f"{element['annexe']}."
        )
        chaine.append(
            "Le chapeau imposant un contenu, ses points en sont les elements "
            "attendus -- et non des obligations autonomes."
        )
    elif heritee["nature"] == "definition":
        formulation = (
            "L element pourrait constituer un CRITERE DE QUALIFICATION, et non "
            "une obligation."
        )
        chaine.append(
            "Le chapeau DEFINISSANT un perimetre, ses points en fixent les "
            "bornes. Les compter comme des obligations ferait apparaitre des "
            "exigences la ou le texte qualifie."
        )
    elif heritee["nature"] == "enumeration":
        formulation = "L element pourrait constituer un RENVOI a un acte de l Union."
        chaine.append("Le chapeau enumerant, ses points sont des references.")
    else:
        formulation = (
            "Aucune proposition n est formulee : la force normative du chapeau "
            "n est pas attribuee."
        )
        chaine.append(
            "🔴 Le chapeau est un titre NU, sans verbe. Lui preter une force "
            "serait l inventer."
        )

    if element["nature_de_preuve_proposee"] != "indeterminee":
        chaine.append(
            f"La forme du texte fait pencher vers une preuve "
            f"`{element['nature_de_preuve_proposee']}` -- indices : "
            f"{', '.join(element['indices_de_nature'][:5])}."
        )
    else:
        chaine.append(
            "Aucun indice de forme ne fait pencher sur la nature de la preuve."
        )

    return {
        "formulation_PROPOSEE": formulation,
        "chaine_d_argumentation": chaine,
        "difficulte_de_revue": difficulte_nom,
        "⚠": (
            "PROPOSITION, et non interpretation retenue. Elle est produite par "
            "lecture de FORME, jamais par lecture juridique, et le relecteur "
            "peut l accepter, la corriger ou la refuser."
        ),
    }


def _questions(element: dict[str, Any], acteur: dict[str, Any]) -> list[str]:
    """Les questions PRÉCISES soumises au relecteur.

    🔴 Une question vague fait perdre du temps au relecteur : « cet élément est-il
    clair ? » n'oriente rien. Chaque question nomme ce qui manque et ce que la
    réponse déciderait.
    """
    posees: list[str] = []
    heritee = element["force_normative_heritee"]

    if heritee["nature"] == "obligation":
        posees.append(
            "Cet element est-il un element ATTENDU de la documentation imposee "
            "par le chapeau, ou porte-t-il une obligation AUTONOME ? La reponse "
            "decide s il compte comme une exigence distincte au denominateur de "
            "couverture."
        )
    elif heritee["nature"] == "definition":
        posees.append(
            "Cet element fixe-t-il une borne d APPLICABILITE, ou impose-t-il une "
            "conduite ? La reponse decide s il entre au denominateur des "
            "exigences ou au perimetre des systemes concernes."
        )
    elif heritee["nature"] == "autre":
        posees.append(
            "Le chapeau de cette annexe est un titre NU. De quelle disposition "
            "cet element tire-t-il sa force normative -- l article qui renvoie a "
            "l annexe, ou une autre ?"
        )

    if acteur["statut"] == "indetermine":
        posees.append(
            "Aucun acteur n est nomme dans le texte de cet element. Sur qui pese "
            "l obligation -- le fournisseur par l article qui renvoie a l annexe, "
            "ou un autre operateur ?"
        )
    if element["nature_de_preuve_proposee"] == "indeterminee":
        posees.append(
            "Par quoi cet element se documente-t-il : une mesure technique, une "
            "piece organisationnelle, ou une appreciation ? La reponse decide s il "
            "est couvrable par un Evidence Pack."
        )
    for condition in element["conditions_d_applicabilite"]:
        posees.append(
            f"La condition « {condition['extrait'][:110]} » restreint-elle "
            "l applicabilite de cet element, ou seulement sa formulation ?"
        )
    for dependance in element["dependances_reglementaires"][:3]:
        posees.append(
            f"Le renvoi a {dependance['cible']} ({dependance['genre']}) "
            "conditionne-t-il le contenu de cet element, ou l eclaire-t-il "
            "seulement ?"
        )
    return posees


def batir(corpus: Path, lot: str) -> dict[str, Any]:
    """Bâtir le dossier de revue d'un lot."""
    _exiger(
        lot in LOTS,
        f"lot {lot!r} inconnu. Lots prevus : {', '.join(sorted(LOTS))}.",
    )
    description = LOTS[lot]

    source = corpus / (
        "instruction-annexes-couche-3.json"
        if description["source"] == "annexes"
        else "instruction-couche-3.json"
    )
    _exiger(source.is_file(), f"instruction absente : {source}")
    instruction = json.loads(source.read_text(encoding="utf-8"))

    clef = "elements_candidats" if description["source"] == "annexes" else "exigences_candidates"
    retenus = [
        element
        for element in instruction[clef]
        if all(element.get(c) == v for c, v in description["filtre"].items())
    ]
    _exiger(
        bool(retenus),
        f"le lot {lot} ne retient AUCUN element avec le filtre "
        f"{description['filtre']}. Un dossier vide se lirait comme un lot traite.",
    )

    fiches: list[dict[str, Any]] = []
    for element in retenus:
        difficulte_nom, criteres = difficulte(element)
        acteur = _acteur_propose(element)
        fiches.append(
            {
                "identifiant_stable": element["exigence_candidate_id"],
                # ---------- colonne 1 : LE TEXTE SOURCE, intouchable
                "texte_source": {
                    "texte_reglementaire_exact": element["texte"],
                    "reference_officielle_eli": element["localisateur_officiel"],
                    "empreinte_sha256": element["empreinte_du_texte"],
                    "fichier_source": element["source_fichier"],
                    "position_hierarchique": {
                        "annexe": element.get("annexe"),
                        "intitule_officiel_de_l_annexe": element.get(
                            "intitule_officiel_de_l_annexe"
                        ),
                        "point": element.get("point"),
                        "sous_point": element.get("sous_point"),
                    },
                    "⚠": "Octets du Journal officiel. Personne ne les modifie.",
                },
                # ---------- colonne 2 : L ANALYSE PRODUITE, revisable
                "analyse_produite": {
                    "force_normative_et_heritage": element["force_normative_heritee"],
                    "nature_de_l_exigence_proposee": element[
                        "force_normative_heritee"
                    ]["nature"],
                    "acteur_concerne": acteur,
                    "conditions_d_applicabilite": element[
                        "conditions_d_applicabilite"
                    ],
                    "exceptions": element["exceptions"],
                    "reserves_sans_prejudice": element["reserves_sans_prejudice"],
                    "dependances_reglementaires": element[
                        "dependances_reglementaires"
                    ],
                    "nature_des_preuves_susceptibles_de_documenter": {
                        "proposee": element["nature_de_preuve_proposee"],
                        "indices_de_forme": element["indices_de_nature"],
                        "⚠": (
                            "Une nature PROPOSEE ne dit pas qu une preuve "
                            "existe, ni qu elle serait recevable."
                        ),
                    },
                    "proposition_d_interpretation": _proposition(
                        element, difficulte_nom
                    ),
                    "ambiguites_residuelles": element["ambiguites_conservees"],
                    "difficulte_de_revue": {
                        "classe": difficulte_nom,
                        "criteres_releves": criteres,
                        "⚠": (
                            "Une CLASSE, pas une duree. Aucune duree ni aucun "
                            "cout de validation juridique n est avance ici."
                        ),
                    },
                    "⚠": (
                        "Produite par ce depot, par lecture de FORME. Revisable, "
                        "et jamais une decision."
                    ),
                },
                # ---------- colonne 3 : LA DÉCISION, vide par construction
                "questions_au_relecteur": _questions(element, acteur),
                "decision_juridique": {
                    "decision": None,
                    "vocabulaire_ferme": list(DECISIONS),
                    "interpretation_corrigee": None,
                    "justification": None,
                    "auteur": None,
                    "date": None,
                    "referential_content_revision_visee": None,
                    "🔴": (
                        "VIDE par construction. Aucune valeur de ce vocabulaire "
                        "ne signifie « juridiquement valide » -- pas meme "
                        "`accepter`. La validation est un acte DISTINCT, qui "
                        "renseigne `checked_on` dans le referentiel, et ce "
                        "module ne l ecrit JAMAIS."
                    ),
                },
                # 🔴 La barriere, portee par chaque fiche.
                "review_status": "extracted",
                "checked_on": None,
            }
        )

    difficultes = Counter(f["analyse_produite"]["difficulte_de_revue"]["classe"] for f in fiches)
    acteurs = Counter(f["analyse_produite"]["acteur_concerne"]["statut"] for f in fiches)
    return {
        "document": "dossier-de-revue-juridique",
        "schema_version": 1,
        "corpus_id": "eu-ai-act",
        "corpus_version": "2026-07-27",
        "engendre_par": "scripts/dossier_de_revue.py",
        "lot": lot,
        "titre_du_lot": description["titre"],
        "pourquoi_ce_lot": description["pourquoi_ce_lot_d_abord"],
        "les_trois_colonnes": {
            "texte_source": "les octets du Journal officiel -- personne ne les modifie",
            "analyse_produite": "ce depot, par lecture de FORME -- revisable",
            "decision_juridique": "le relecteur -- lui seul, et VIDE ici",
            "🔴": (
                "Une analyse rendue dans la meme colonne qu une decision se lit "
                "comme une decision."
            ),
        },
        "ce_que_ce_dossier_N_EST_PAS": [
            "🔴 Ce n est AUCUNE validation juridique. Les trois colonnes sont "
            "separees, et la troisieme est vide.",
            "🔴 Aucune valeur du vocabulaire de decision ne signifie "
            "« juridiquement valide » -- pas meme `accepter`.",
            "⚠ `difficulte_de_revue` est une CLASSE, jamais une duree. Aucun "
            "cout ni delai de validation juridique n est avance.",
            "⚠ Les propositions d interpretation sont produites par lecture de "
            "FORME. Un juriste peut les renverser toutes.",
        ],
        "provenance": {
            "instruction_source": source.name,
            "empreinte_de_l_instruction": hashlib.sha256(
                source.read_bytes()
            ).hexdigest(),
            "octets_officiels": instruction["provenance"]["octets_officiels"],
        },
        "decomptes": {
            "elements_du_lot": len(fiches),
            "par_difficulte": {
                nom: difficultes.get(nom, 0) for nom in DIFFICULTES
            },
            "acteur_propose": acteurs.get("propose", 0),
            "acteur_indetermine": acteurs.get("indetermine", 0),
            "questions_posees": sum(len(f["questions_au_relecteur"]) for f in fiches),
            "decisions_renseignees": sum(
                1 for f in fiches if f["decision_juridique"]["decision"] is not None
            ),
        },
        "fiches": fiches,
        "limites": [
            "🔴 `decisions_renseignees` vaut ZERO, et doit valoir zero dans tout "
            "dossier produit par ce module. Une epreuve l exige.",
            "⚠ Les questions sont deduites de la FORME de l element. Une "
            "question que la forme ne suggere pas n est pas posee, et l absence "
            "de question ne prouve pas l absence de difficulte.",
            "⚠ L acteur d un element d annexe est presque toujours "
            "`indetermine` : c est l article qui RENVOIE a l annexe qui le "
            "porte, et ce renvoi est une lecture.",
        ],
    }


def main(argv: list[str] | None = None) -> int:
    analyseur = argparse.ArgumentParser(description="Batir un dossier de revue")
    analyseur.add_argument("--corpus", type=Path, required=True)
    analyseur.add_argument("--lot", required=True, choices=sorted(LOTS))
    analyseur.add_argument("--verifier", action="store_true")
    arguments = analyseur.parse_args(argv)

    try:
        rendu = batir(arguments.corpus, arguments.lot)
    except RevueRefusee as refus:
        print(f"[REFUS] {refus}")
        return 2

    sortie = arguments.corpus / f"revue-lot-{arguments.lot}.json"
    texte = json.dumps(rendu, ensure_ascii=False, indent=2) + "\n"

    if arguments.verifier:
        if not sortie.is_file():
            print(f"[ABSENT] {sortie}")
            return 1
        if sortie.read_text(encoding="utf-8") != texte:
            print(f"[DERIVE] {sortie.name} ne correspond plus au recalcul.")
            return 1
        print(f"A JOUR : {sortie}")
        return 0

    sortie.write_text(texte, encoding="utf-8", newline="\n")
    print(f"[ECRIT] {sortie} -- {len(texte)} caracteres")
    print(f"  lot {arguments.lot} : {rendu['titre_du_lot']}")
    for clef, valeur in rendu["decomptes"].items():
        print(f"  {clef:<28} {valeur}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
