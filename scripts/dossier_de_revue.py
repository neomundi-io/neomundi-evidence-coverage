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
    "3": {
        "titre": "annexes de documentation GPAI — XI, XII, XIII",
        "source": "annexes",
        "filtre": {"annexe": ("XI", "XII", "XIII")},
        "pourquoi_ce_lot_d_abord": (
            "Trois chapeaux `obligation` qui portent la documentation des "
            "modeles a usage general et les criteres de risque systemique. Leur "
            "regime est distinct de celui des systemes a haut risque."
        ),
    },
    "4": {
        "titre": "annexes de procedure d evaluation — V, VI, VII, IX",
        "source": "annexes",
        "filtre": {"annexe": ("V", "VI", "VII", "IX")},
        "pourquoi_ce_lot_d_abord": (
            "Deux chapeaux `obligation` et deux `autre` -- des titres NUS dont "
            "la force normative est a ETABLIR. C est la seule question qui "
            "commande leurs 31 elements."
        ),
    },
    "5": {
        "titre": "annexes d enumeration et de registre — I, II, VIII, X, XIV",
        "source": "annexes",
        "filtre": {"annexe": ("I", "II", "VIII", "X", "XIV")},
        "pourquoi_ce_lot_d_abord": (
            "Deux chapeaux `enumeration`, deux `autre`, un `obligation`. Les "
            "enumerations renvoient a des actes de l Union : la question est de "
            "savoir si un renvoi engendre une exigence, et elle se pose UNE "
            "fois pour 77 elements."
        ),
    },
    "6": {
        "titre": "articles — les exigences a destinataire NOMME",
        "source": "articles",
        "filtre": {"acteurs_contient": "operateur"},
        "pourquoi_ce_lot_d_abord": (
            "Les phrases dont le destinataire grammatical est l operateur SEUL. "
            "Leur porteur n est pas a lire : il est ecrit."
        ),
    },
    "7": {
        "titre": "articles — les exigences a destinataire INDETERMINE",
        "source": "articles",
        "filtre": {"acteurs_contient": "indetermine"},
        "pourquoi_ce_lot_d_abord": (
            "🔴 Le lot le plus lourd et le plus consequent : 340 phrases dont "
            "le porteur se LIT. Les articles 10 a 15 -- le coeur haut risque -- "
            "y sont, et c est l article 16 qui designe leur porteur."
        ),
    },
    "8": {
        "titre": "articles — les exigences pesant sur les AUTRES acteurs",
        "source": "articles",
        "filtre": {
            "acteurs_contient_l_un_de": (
                "institution_union",
                "organisme_notifie",
                "autorite_nationale",
                "plusieurs_classes",
                "etat_membre",
            )
        },
        "pourquoi_ce_lot_d_abord": (
            "🔴 CE LOT EXISTE PARCE QUE LES SEPT PRECEDENTS LAISSAIENT 328 "
            "ELEMENTS HORS DE TOUT LOT -- mesure du 2026-12-03. Les lots 6 et 7 "
            "ne prennent que `operateur` et `indetermine` ; restaient "
            "institution_union (146), organisme_notifie (57), "
            "autorite_nationale (47), plusieurs_classes (45) et etat_membre "
            "(33). "
            "⚠ Un plan de revue qui laisse 328 elements hors lot est un "
            "denominateur ampute, et c est le defaut que ce depot nomme depuis "
            "les six articles inseres. L invariant "
            "`test_les_lots_COUVRENT_les_993_elements` l interdit desormais. "
            "🔴 Et ces exigences ne pesent PAS sur NeoMundi ni sur ses clients : "
            "elles pesent sur la Commission, le Bureau de l IA, les organismes "
            "notifies, les autorites nationales et les Etats membres. Les "
            "instruire sert a savoir ce qui N EST PAS une obligation "
            "d operateur -- et donc ce qui ne doit JAMAIS entrer au "
            "denominateur de couverture."
        ),
    },
}


class RevueRefusee(Exception):
    """L'entrée est absente, altérée, ou le lot est inconnu."""


def _exiger(condition: bool, message: str) -> None:
    if not condition:
        raise RevueRefusee(message)


#: 🔴 Domaine FERMÉ des genres de question. La mutualisation se fait par GENRE,
#: jamais par ressemblance de texte.
#:
#: ⚠ Ma première version rapprochait les 48 premiers caractères de deux
#: formulations de la même question de fond — « Cet element est-il un element
#: ATTENDU… » et « Les points de cette annexe sont-ils des elements ATTENDUS… ».
#: Elle ne retirait **rien**, et j'annonçais pourtant une mutualisation. Un
#: rapprochement par le TEXTE de deux formulations est fragile par nature.
GENRES_DE_QUESTION: tuple[str, ...] = (
    "nature_du_chapeau",
    "porteur_de_l_obligation",
    "nature_de_la_preuve",
    "portee_d_une_condition",
    "portee_d_un_renvoi",
)


def normaliser(element: dict[str, Any], source: str) -> dict[str, Any]:
    """Ramener un élément d'annexe OU une exigence d'article à une forme unique.

    🔴 POURQUOI UN NORMALISEUR, ET NON DEUX BÂTISSEURS. Les deux instructions
    portent la même substance sous des noms différents :

    | notion | annexes | articles |
    |---|---|---|
    | le texte | `texte` | `phrase` |
    | son empreinte | `empreinte_du_texte` | `empreinte_de_phrase` |
    | la position | `annexe`·`point`·`sous_point` | `article`·`rang_de_la_disposition` |
    | la force | `force_normative_heritee` | *(propre à la phrase)* |

    ⚠ Écrire deux bâtisseurs garantirait qu'ils divergent un jour, et un
    relecteur recevrait deux dossiers aux champs différents pour le même
    exercice. Le normaliseur déclare la correspondance **une** fois.

    🔴 Et il ne FABRIQUE rien : une exigence d'article n'a pas de chapeau, donc
    sa force est déclarée `propre_a_la_phrase` — pas héritée d'un chapeau qui
    n'existe pas.
    """
    if source == "annexes":
        return {
            "texte": element["texte"],
            "empreinte": element["empreinte_du_texte"],
            "position": {
                "annexe": element["annexe"],
                "intitule_officiel": element.get("intitule_officiel_de_l_annexe"),
                "point": element["point"],
                "sous_point": element["sous_point"],
            },
            "force": element["force_normative_heritee"],
        }
    return {
        "texte": element["phrase"],
        "empreinte": element["empreinte_de_phrase"],
        "position": {
            "article": element["article"],
            "intitule_officiel": element.get("intitule_officiel_de_l_article"),
            "rang_de_la_disposition": element["rang_de_la_disposition"],
        },
        # 🔴 Une phrase d article porte son marqueur normatif ELLE-MEME. Rien
        # n est herite, et le dire evite de laisser croire qu un chapeau manque.
        "force": {
            "origine": "propre_a_la_phrase",
            "nature": (
                "interdiction"
                if element["marqueur_normatif"] == "shall not"
                else "obligation"
            ),
            "marqueur_normatif": element["marqueur_normatif"],
            "obligations_dans_la_phrase": element["obligations_dans_la_phrase"],
            "⚠": (
                "Une phrase d article porte son marqueur normatif. Aucune force "
                "n est heritee, et la nature est lue sur la FORME du marqueur."
            ),
        },
    }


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


def _acteur_propose(norme: dict[str, Any]) -> dict[str, Any]:
    """L'acteur concerné — proposé, ou déclaré indéterminé.

    🔴 Un élément d'annexe ne nomme presque jamais son acteur : c'est l'article
    qui RENVOIE à l'annexe qui le porte. L'annexe IV est appelée par l'article
    11(1), dont l'obligation pèse sur le FOURNISSEUR — mais écrire
    « fournisseur » ici serait une **lecture**, pas une mesure.

    ⚠ Donc : on relève les classes d'acteur que le TEXTE nomme, et on dit d'où
    viendrait l'acteur s'il fallait le déduire. Le relecteur tranche.
    """
    motif = (
        r"\b(providers?|deployers?|importers?|distributors?"
        r"|authorised representatives?|notified bod(?:y|ies)"
        r"|market surveillance authorit(?:y|ies)|Commission|AI Office"
        r"|Member States?|conformity assessment bod(?:y|ies))\b"
    )
    nommes = sorted(
        {t.group(1).lower() for t in re.finditer(motif, norme["texte"], re.I)}
    )
    return {
        "nommes_dans_le_texte_de_l_element": nommes,
        "statut": "propose" if nommes else "indetermine",
        "⚠": (
            "Un element d annexe ne nomme presque jamais son acteur : c est "
            "l article qui RENVOIE a l annexe qui le porte. Deduire l acteur du "
            "renvoi est une LECTURE, et elle appartient au relecteur."
        ),
    }
def _proposition(
    norme: dict[str, Any], element: dict[str, Any], difficulte_nom: str
) -> dict[str, Any]:
    """Une proposition d'interprétation ARGUMENTÉE, jamais présentée comme acquise.

    🔴 L'argument est la CHAÎNE qui mène du texte à la proposition, et chacun de
    ses maillons est vérifiable : le chapeau cité, la nature classée, les formes
    relevées. ⚠ Une proposition sans argument vérifiable est une opinion.
    """
    force = norme["force"]
    chaine: list[str] = []

    if force.get("origine") == "propre_a_la_phrase":
        chaine.append(
            f"La phrase porte son marqueur normatif : "
            f"`{force['marqueur_normatif']}`, soit une {force['nature']}."
        )
        if force["obligations_dans_la_phrase"] > 1:
            chaine.append(
                f"🔴 Elle porte {force['obligations_dans_la_phrase']} marqueurs : "
                "la phrase n est PAS decoupee, et savoir quel marqueur gouverne "
                "quoi est une lecture."
            )
        formulation = (
            f"La phrase pourrait constituer une {force['nature']} autonome, "
            "portee par l acteur que son prefixe designe."
        )
    else:
        chaine.append(
            f"Le chapeau de l annexe est de nature `{force['nature']}` : "
            f"« {str(force['du_chapeau_de_l_annexe'])[:160]} »"
        )
        if force["nature"] == "obligation":
            formulation = (
                "L element pourrait constituer un ELEMENT ATTENDU de la "
                "documentation imposee par le chapeau."
            )
            chaine.append(
                "Le chapeau imposant un contenu, ses points en sont les "
                "elements attendus -- et non des obligations autonomes."
            )
        elif force["nature"] == "definition":
            formulation = (
                "L element pourrait constituer un CRITERE DE QUALIFICATION, et "
                "non une obligation."
            )
            chaine.append(
                "Le chapeau DEFINISSANT un perimetre, ses points en fixent les "
                "bornes. Les compter comme des obligations ferait apparaitre "
                "des exigences la ou le texte qualifie."
            )
        elif force["nature"] == "enumeration":
            formulation = "L element pourrait constituer un RENVOI a un acte de l Union."
            chaine.append("Le chapeau enumerant, ses points sont des references.")
        else:
            formulation = (
                "Aucune proposition n est formulee : la force normative du "
                "chapeau n est pas attribuee."
            )
            chaine.append(
                "🔴 Le chapeau est un titre NU, sans verbe. Lui preter une force "
                "serait l inventer."
            )

    chaine.append(
        f"Cet element occupe la position {element['exigence_candidate_id']} dans "
        "la hierarchie du Journal officiel."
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
def _questions(
    element: dict[str, Any], acteur: dict[str, Any], norme: dict[str, Any]
) -> list[dict[str, str]]:
    """Les questions PRÉCISES soumises au relecteur, chacune avec son GENRE.

    🔴 Une question vague fait perdre du temps au relecteur : « cet élément
    est-il clair ? » n'oriente rien. Chaque question nomme ce qui manque **et ce
    que la réponse déciderait**.

    🔴 Et chacune porte un GENRE, parce que la mutualisation se fait par genre —
    jamais par ressemblance de texte.
    """
    posees: list[dict[str, str]] = []
    force = norme["force"]

    # 🔴 La question de NATURE DU CHAPEAU ne se pose que pour un element
    # d annexe : une phrase d article porte sa force elle-meme.
    if force.get("origine") != "propre_a_la_phrase":
        if force["nature"] == "obligation":
            posees.append(
                {
                    "genre": "nature_du_chapeau",
                    "question": (
                        "Cet element est-il un element ATTENDU de la "
                        "documentation imposee par le chapeau, ou porte-t-il "
                        "une obligation AUTONOME ? La reponse decide s il compte "
                        "comme une exigence distincte au denominateur de "
                        "couverture."
                    ),
                }
            )
        elif force["nature"] == "definition":
            posees.append(
                {
                    "genre": "nature_du_chapeau",
                    "question": (
                        "Cet element fixe-t-il une borne d APPLICABILITE, ou "
                        "impose-t-il une conduite ?"
                    ),
                }
            )
        else:
            posees.append(
                {
                    "genre": "nature_du_chapeau",
                    "question": (
                        "De quelle disposition cet element tire-t-il sa force "
                        "normative -- l article qui renvoie a l annexe, ou une "
                        "autre ?"
                    ),
                }
            )

    # 🔴 LA QUESTION DU PORTEUR SE POSE DANS DEUX CAS, et le second est le plus
    # instructif :
    #
    #   1. aucun acteur n est nomme dans le texte               -> statut `indetermine`
    #   2. le classement du niveau 2 dit `indetermine` alors que
    #      le texte NOMME un acteur -- parce qu il le nomme APRES
    #      le marqueur, et non dans le prefixe
    #
    # ⚠ Mesure : `AIA-ART9-D08` etait classe ambigu pour destinataire
    # indetermine, nommait pourtant un acteur dans son texte, et ne recevait
    # AUCUNE question. C est exactement le cas qui en merite une : le texte
    # nomme quelqu un, mais pas la ou la grammaire designe le porteur.
    ambigu_sur_le_porteur = "destinataire_indetermine" in " ".join(
        element["ambiguites_conservees"]
    )
    if acteur["statut"] == "indetermine":
        posees.append(
            {
                "genre": "porteur_de_l_obligation",
                "question": (
                    "Aucun acteur n est nomme dans le texte de cet element. Sur "
                    "qui pese l obligation ?"
                ),
            }
        )
    elif ambigu_sur_le_porteur:
        posees.append(
            {
                "genre": "porteur_de_l_obligation",
                "question": (
                    "Le texte nomme "
                    + ", ".join(acteur["nommes_dans_le_texte_de_l_element"])
                    + ", mais APRES le marqueur normatif : la grammaire ne "
                    "designe donc aucun porteur. L un de ces acteurs porte-t-il "
                    "l obligation, ou le porteur est-il designe ailleurs -- par "
                    "l article 16, par exemple ?"
                ),
            }
        )
    if element["nature_de_preuve_proposee"] == "indeterminee":
        posees.append(
            {
                "genre": "nature_de_la_preuve",
                "question": (
                    "Par quoi cet element se documente-t-il : une mesure "
                    "technique, une piece organisationnelle, ou une "
                    "appreciation ? La reponse decide s il est couvrable par un "
                    "Evidence Pack."
                ),
            }
        )
    for condition in element["conditions_d_applicabilite"]:
        posees.append(
            {
                "genre": "portee_d_une_condition",
                "question": (
                    f"La condition « {condition['extrait'][:110]} » "
                    "restreint-elle l applicabilite de cet element, ou "
                    "seulement sa formulation ?"
                ),
            }
        )
    for dependance in element["dependances_reglementaires"][:3]:
        posees.append(
            {
                "genre": "portee_d_un_renvoi",
                "question": (
                    f"Le renvoi a {dependance['cible']} ({dependance['genre']}) "
                    "conditionne-t-il le contenu de cet element, ou "
                    "l eclaire-t-il seulement ?"
                ),
            }
        )
    return posees
#: 🔴 Le GENRE que la question de chapeau mutualise. La fiche retire ce
#: genre, et SEULEMENT lui.
GENRE_MUTUALISE_PAR_LE_CHAPEAU = "nature_du_chapeau"


def _question_de_chapeau(nature: str) -> str | None:
    """La question que la NATURE d un chapeau pose, et qui vaut pour tous ses points.

    🔴 C EST LE LEVIER DU PLAN. Mesure : **14 chapeaux gouvernent 199
    elements** d annexe. Une decision sur la nature d un chapeau vaut pour tous
    ses points -- donc 14 lectures ouvrent 199 elements.

    ⚠ Et elle ne remplace AUCUNE question propre. Un element peut partager la
    question de son chapeau et porter en plus une condition, une exception ou
    un renvoi qui n appartiennent qu a lui. Mutualiser une question propre
    serait perdre une difficulte, et le volume paraitrait plus petit qu il est.
    """
    if nature == "obligation":
        return (
            "Les points de cette annexe sont-ils des elements ATTENDUS de la "
            "documentation imposee par son chapeau, ou portent-ils des "
            "obligations AUTONOMES ? La reponse vaut pour TOUS les points de "
            "l annexe, et decide s ils comptent comme des exigences distinctes "
            "au denominateur de couverture."
        )
    if nature == "definition":
        return (
            "Les points de cette annexe fixent-ils des bornes d APPLICABILITE, "
            "ou imposent-ils une conduite ? La reponse vaut pour TOUS les "
            "points, et decide s ils entrent au denominateur des exigences ou "
            "au perimetre des systemes concernes."
        )
    if nature == "enumeration":
        return (
            "Un renvoi a un acte de l Union engendre-t-il une exigence propre, "
            "ou se lit-il seulement comme une reference ? La reponse vaut pour "
            "TOUS les points de cette annexe."
        )
    if nature == "autre":
        return (
            "🔴 Le chapeau de cette annexe est un titre NU, sans verbe "
            "normatif. De quelle disposition ses points tirent-ils leur force "
            "-- l article qui renvoie a l annexe, ou une autre ? La reponse "
            "vaut pour TOUS les points, et sans elle aucun ne peut etre "
            "qualifie."
        )
    return None


def _grouper_par_chapeau(
    fiches: list[dict[str, Any]], annexes: dict[str, Any]
) -> list[dict[str, Any]]:
    """Les groupes de chapeau d un lot, avec leur question MUTUALISEE.

    🔴 Le groupe porte la question COMMUNE ; la fiche garde les siennes. Et le
    groupe DIT combien d elements il gouverne : un groupe qui ne le dirait pas
    laisserait croire qu une decision coute autant qu une autre.
    """
    from collections import defaultdict

    par_annexe: dict[str, list[str]] = defaultdict(list)
    for fiche in fiches:
        numero = fiche["texte_source"]["position_hierarchique"].get("annexe")
        if numero is None:
            # ⚠ Un lot d ARTICLES n a pas de chapeau d annexe : on ne le groupe
            # pas, et le groupage ne s applique qu aux lots d annexes.
            continue
        par_annexe[str(numero)].append(fiche["identifiant_stable"])

    groupes: list[dict[str, Any]] = []
    for numero in sorted(par_annexe, key=lambda n: (len(n), n)):
        annexe = annexes.get(numero, {})
        nature = str(annexe.get("nature_du_chapeau", "autre"))
        groupes.append(
            {
                "annexe": numero,
                "intitule_officiel": annexe.get("intitule_officiel"),
                "chapeau": annexe.get("chapeau"),
                "nature_du_chapeau": nature,
                "forme_qui_a_tranche": annexe.get("forme_qui_a_tranche"),
                "empreinte_du_texte_de_l_annexe": annexe.get("empreinte_du_texte"),
                # 🔴 LA QUESTION MUTUALISEE, hissee au niveau du groupe.
                "question_MUTUALISEE": _question_de_chapeau(nature),
                "elements_gouvernes": len(par_annexe[numero]),
                "identifiants_gouvernes": par_annexe[numero],
                "decision_de_chapeau": {
                    "decision": None,
                    "vocabulaire_ferme": list(DECISIONS),
                    "justification": None,
                    "auteur": None,
                    "date": None,
                    "referential_content_revision_visee": None,
                    "🔴": (
                        "VIDE par construction, comme toute decision. ⚠ Une "
                        "decision de chapeau ne DECIDE PAS les points : elle "
                        "fixe la question commune. Chaque point garde ses "
                        "questions propres."
                    ),
                },
            }
        )
    return groupes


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
    def _retenu(element: dict[str, Any]) -> bool:
        """🔴 Trois formes de filtre, et aucune n est devinee.

        * `{"annexe": "IV"}`                    egalite
        * `{"annexe": ("XI", "XII", "XIII")}`   appartenance
        * `{"acteurs_contient": "operateur"}`   la liste `acteurs` le contient
        * `{"acteurs_contient_l_un_de": (...)}`  elle en contient l un quelconque

        ⚠ La troisieme existe parce qu une exigence d article porte ses acteurs
        dans une LISTE : comparer la liste a une chaine ne rendrait jamais vrai,
        et le lot sortirait VIDE sans erreur.
        """
        for clef_filtre, attendu in description["filtre"].items():
            if clef_filtre == "acteurs_contient":
                if attendu not in element.get("acteurs", []):
                    return False
            elif clef_filtre == "acteurs_contient_l_un_de":
                # 🔴 QUATRIEME forme : l un quelconque d un ensemble. Elle
                # existe pour le lot 8, qui ramasse tout ce que les lots 6 et 7
                # ne prennent pas -- et sans elle 328 elements restaient hors
                # de tout lot.
                if not set(element.get("acteurs", [])) & set(attendu):
                    return False
            elif isinstance(attendu, tuple):
                if element.get("annexe") not in attendu:
                    return False
            elif element.get(clef_filtre) != attendu:
                return False
        return True

    retenus = [element for element in instruction[clef] if _retenu(element)]
    _exiger(
        bool(retenus),
        f"le lot {lot} ne retient AUCUN element avec le filtre "
        f"{description['filtre']}. Un dossier vide se lirait comme un lot traite.",
    )

    fiches: list[dict[str, Any]] = []
    for element in retenus:
        difficulte_nom, criteres = difficulte(element)
        # 🔴 LA FORME NORMALISEE, et non le dictionnaire brut. Une exigence
        # d article porte `phrase` la ou un element d annexe porte `texte` : le
        # normaliseur declare la correspondance UNE fois, et tout ce qui suit
        # travaille sur une seule forme.
        norme = normaliser(element, description["source"])
        acteur = _acteur_propose(norme)
        fiches.append(
            {
                "identifiant_stable": element["exigence_candidate_id"],
                # ---------- colonne 1 : LE TEXTE SOURCE, intouchable
                "texte_source": {
                    "texte_reglementaire_exact": norme["texte"],
                    "reference_officielle_eli": element["localisateur_officiel"],
                    "empreinte_sha256": norme["empreinte"],
                    "fichier_source": element["source_fichier"],
                    "position_hierarchique": norme["position"],
                    "⚠": "Octets du Journal officiel. Personne ne les modifie.",
                },
                # ---------- colonne 2 : L ANALYSE PRODUITE, revisable
                "analyse_produite": {
                    "force_normative_et_heritage": norme["force"],
                    "nature_de_l_exigence_proposee": norme["force"]["nature"],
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
                        norme, element, difficulte_nom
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
                "questions_au_relecteur": _questions(element, acteur, norme),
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

    # 🔴 LE GROUPAGE PAR CHAPEAU, et il ne s applique qu aux lots d annexes :
    # une exigence d article n a pas de chapeau d annexe.
    groupes = (
        _grouper_par_chapeau(fiches, instruction.get("annexes", {}))
        if description["source"] == "annexes"
        else []
    )

    # 🔴 LA MUTUALISATION RETIRE DE LA FICHE ce que le GROUPE porte desormais,
    # et SEULEMENT cela. Une question propre -- une condition, une exception, un
    # renvoi -- reste sur la fiche.
    #
    # ⚠ Mutualiser une question propre serait perdre une difficulte, et le
    # volume paraitrait plus petit qu il est.
    gouvernees = {
        identifiant
        for groupe in groupes
        if groupe["question_MUTUALISEE"]
        for identifiant in groupe["identifiants_gouvernes"]
    }
    retirees = 0
    for fiche in fiches:
        if fiche["identifiant_stable"] not in gouvernees:
            continue
        avant = len(fiche["questions_au_relecteur"])
        # 🔴 LA MUTUALISATION SE FAIT PAR GENRE, exactement.
        #
        # ⚠ Ma premiere version rapprochait les 48 premiers caracteres de deux
        # formulations de la meme question de fond. Elle ne retirait RIEN, et
        # j annonçais pourtant une mutualisation : la question de fiche dit
        # « Cet element est-il... » et celle du groupe « Les points de cette
        # annexe sont-ils... ». Un rapprochement par le TEXTE de deux
        # formulations est fragile par nature.
        #
        # 🔴 Et SEUL le genre `nature_du_chapeau` est retire. Les conditions,
        # les exceptions et les renvois restent sur la fiche : mutualiser une
        # question propre serait perdre une difficulte, et le volume paraitrait
        # plus petit qu il est.
        fiche["questions_au_relecteur"] = [
            q
            for q in fiche["questions_au_relecteur"]
            if q["genre"] != GENRE_MUTUALISE_PAR_LE_CHAPEAU
        ]
        retirees += avant - len(fiche["questions_au_relecteur"])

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
            "groupes_de_chapeau": len(groupes),
            "questions_MUTUALISEES": len(
                [g for g in groupes if g["question_MUTUALISEE"]]
            ),
            "questions_retirees_des_fiches_par_mutualisation": retirees,
            "questions_posees": sum(len(f["questions_au_relecteur"]) for f in fiches),
            "decisions_renseignees": sum(
                1 for f in fiches if f["decision_juridique"]["decision"] is not None
            ),
            "decisions_de_chapeau_renseignees": sum(
                1 for g in groupes if g["decision_de_chapeau"]["decision"] is not None
            ),
        },
        "groupes_de_chapeau": groupes,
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
