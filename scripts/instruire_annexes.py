"""`C01` couche 3 — instruire les ANNEXES : le point, pas la phrase.

## 🔴 LE CONSTAT QUI JUSTIFIE CE MODULE, et il est mesuré

L'extracteur d'articles exige un marqueur `shall` **par phrase**. Confronté aux
annexes, il est **structurellement aveugle** :

| annexe | caractères | `shall` | phrases vues | ce qu'elle porte |
|---|---|---|---|---|
| **I** | 5 920 | **0** | **0** | la liste de la législation d'harmonisation |
| **II** | 878 | **0** | **0** | la liste des infractions pénales |
| **III** | 7 350 | **1** | **1** | **la classification des systèmes à haut risque** |
| **IV** | 5 773 | **1** | **1** | **la documentation technique attendue** |
| **VI** | 728 | **0** | **0** | la procédure d'évaluation par contrôle interne |
| **X** | 5 313 | **0** | **0** | la liste des actes sur les systèmes d'information |

🔴 **Les annexes III et IV portent UNE phrase normative chacune** — leur
chapeau — et toute leur substance vit dans des **éléments de liste sans
verbe**. Or l'annexe III détermine l'**applicabilité** de tout le régime haut
risque, et l'annexe IV est la **cible directe** des Evidence Packs.

⚠ Imposer l'unité de la phrase à une annexe produirait **44 unités pour les
treize annexes**, là où leur structure en porte **plus de deux cents**.

## 🟢 L'unité réglementaire d'une annexe est le POINT

Structure relevée — et c'est une mesure, pas une hypothèse :

    chapeau                      le texte avant le point `1.`
    point `N.`                   sequence CROISSANTE, sans trou
    sous-point `(a)`             sequence CROISSANTE, qui REDEMARRE a chaque point

Aucun sous-sous-point `(i)` dans les treize annexes de l'acte de base : zéro
occurrence relevée. La hiérarchie est donc à **deux** niveaux, et on n'en
invente pas un troisième.

## 🔴 LA FORCE NORMATIVE EST HÉRITÉE, ET CETTE HÉRITAGE EST DÉCLARÉ

Un élément de liste ne porte aucun verbe : sa force vient du **chapeau** qui le
gouverne. Et les chapeaux ne disent pas tous la même chose :

    annexe IV   « shall contain at least the following information »   -> OBLIGATION
    annexe III  « are the AI systems listed in any of the following »  -> DEFINITION
    annexe I    « List of Union harmonisation legislation »            -> ENUMERATION

⚠ **Un point d'annexe III n'est pas une obligation** : c'est un critère de
qualification. Le traiter comme une obligation ferait apparaître vingt-quatre
« exigences » là où le texte définit un périmètre. Le chapeau est donc
**cité**, sa nature **classée dans un domaine fermé**, et l'héritage **nommé**
— jamais présenté comme une obligation propre à l'item.

## 🔴 Ce que ce fichier n'établit PAS

* **Aucune validation juridique.** `review_status: extracted`,
  `checked_on: null`, et aucune clé `requirements`.
* **Aucune résolution d'ambiguïté.** Un chapeau de nature `autre`, un item dont
  la portée dépend d'un renvoi, un « as applicable » sont **conservés et
  nommés**.
* **Aucune obligation inférée d'une énumération.** Un point d'annexe I est une
  référence à un acte de l'Union, pas une exigence.

## Usage

    python scripts/instruire_annexes.py --corpus corpus/eu-ai-act/2026-07-27

Codes de sortie :

| code | sens |
|---|---|
| `0` | écrit, ou à jour en `--verifier` |
| `1` | `--verifier` : l'artefact ne correspond plus au recalcul |
| `2` | une entrée est absente, altérée, ou le rapprochement échoue |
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
ELI_BASE = "http://data.europa.eu/eli/reg/2024/1689/oj"
ELI_AMENDEMENT = "http://data.europa.eu/eli/reg/2026/1744/oj"

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# 🔴 Les extracteurs sont REUTILISES, jamais reecrits : `_plat` pour la mise a
# plat, `_texte_des_annexes` pour le decoupage par ancre `anx_`, et le jeu de
# motifs d instruction des articles pour les conditions, exceptions,
# dependances et natures de preuve. Deux lectures du meme texte ne doivent pas
# avoir deux vocabulaires.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyser_dispositions import _plat  # noqa: E402
from collationner_exigences import _texte_des_annexes  # noqa: E402
from instruire_articles import (  # noqa: E402
    MOTIF_RESERVE,
    MOTIFS_D_EXCEPTION,
    MOTIFS_DE_CONDITION,
    _dependances,
    _nature_de_preuve,
    _releves,
)

#: 🔴 Domaine FERMÉ de la nature d'un chapeau d'annexe. Il décide de ce que ses
#: points sont, et les trois ne se confondent pas.
#:
#:   `obligation`  « shall contain », « shall include »  -> annexe IV, VII
#:   `definition`  « are the AI systems listed »         -> annexe III
#:   `enumeration` « List of ... »                       -> annexes I, II, X
#:   `autre`       aucune forme reconnue                 -> conservé, non tranché
#:
#: ⚠ `autre` n'est pas un échec : c'est un refus de deviner. Un chapeau dont la
#: forme n'est pas reconnue laisse ses points sans force attribuée, et c'est
#: plus honnête que de leur en prêter une.
NATURES_DE_CHAPEAU: tuple[str, ...] = (
    "obligation",
    "definition",
    "enumeration",
    "autre",
)

MOTIFS_DE_CHAPEAU: tuple[tuple[str, str], ...] = (
    (
        "obligation",
        # ⚠ `take into account` AJOUTE le 2026-12-03, et SEULEMENT lui.
        # L annexe XIII dit « the Commission shall take into account the
        # following criteria » : une obligation que le motif manquait. Mesure
        # apres ajout : une seule annexe change de nature, et c est la XIII.
        #
        # 🔴 Les chapeaux des annexes VI, VII et X restent `autre`, et c est
        # JUSTE : ce sont des titres NUS, sans aucun verbe. Leur contenu
        # normatif vit dans leurs points. Leur preter une force serait
        # l inventer -- une correction dont le perimetre depasse le defaut est
        # une seconde erreur.
        r"\bshall\s+(?:contain|include|be\s+\w+|comprise|set\s+out|provide"
        r"|take\s+into\s+account)",
    ),
    ("definition", r"\b(?:are|is)\s+the\s+\w+|\bmeans\b|\bare\s+considered\b"),
    ("enumeration", r"^(?:ANNEX\s+[IVX]+\s+)?List\s+of\b"),
)


class AnnexesRefusees(Exception):
    """Les octets d'entrée sont absents, altérés, ou le rapprochement échoue."""


def _exiger(condition: bool, message: str) -> None:
    if not condition:
        raise AnnexesRefusees(message)


def _annexes_ajoutees(texte_modificatif: str) -> dict[str, str]:
    """Le corps de chaque annexe AJOUTEE, borne dans la citation qui l ajoute.

    🔴 MEME BORNE QUE LES ARTICLES INSERES, et pour la meme raison : le JO
    entoure de guillemets le texte ajoute, et ce qui suit le guillemet fermant
    appartient a l acte modificatif. Mesure : sans la borne, le corps de
    l annexe XIV se terminait par « ... referred to in Article 29.'. Article 2 »
    -- l article 2 de 2026/1744, qui n est pas dans l annexe.

    ⚠ L extracteur d items est REUTILISE (`construire_corpus`), jamais reecrit.
    """
    from construire_corpus import _items_d_amendement

    ajoutees: dict[str, str] = {}
    for item in _items_d_amendement(texte_modificatif):
        brut = str(item["texte"])
        chapeau = re.split(r"[‘“«]", brut, maxsplit=1)[0]
        if not re.search(r"following Annex(?:es)? (?:is|are) added", chapeau, re.I):
            continue
        for trouve in re.finditer(r"[‘“«]\s*Annex\s+([IVX]+)", brut):
            numero = trouve.group(1)
            reste = brut[trouve.start() :]
            ferme = re.search(r"[’”»]", reste[1:])
            corps = reste[1 : 1 + ferme.start()] if ferme else reste[1:]
            ajoutees[numero] = _plat(corps)
    return ajoutees


def nature_du_chapeau(chapeau: str) -> tuple[str, str | None]:
    """La nature d'un chapeau et la forme qui l'a fait pencher.

    🔴 L'ORDRE COMPTE, et il va du plus contraignant au moins contraignant :
    `obligation` d'abord, parce qu'un chapeau qui dit « shall contain » est une
    obligation même s'il contient aussi le mot « list ». L'inverse classerait
    l'annexe VII — « shall contain at least the following » — comme une simple
    énumération.
    """
    for nature, motif in MOTIFS_DE_CHAPEAU:
        trouve = re.search(motif, chapeau, re.IGNORECASE)
        if trouve:
            return nature, _plat(trouve.group(0))
    return "autre", None


#: 🔴 Domaine FERMÉ des formes de numérotation relevées dans les annexes.
#: Chacune est une forme du JO, mesurée, pas une devinette.
#:
#:   `point_numerote`   `1.` `2.` `3.`        annexes I, III, IV, V, VI, …
#:   `point_lettre`     `(a)` `(b)` `(c)`     annexe XIII -- AUCUN point englobant
#:   `tiret`            `—`                   annexe II -- aucune numerotation
#:
#: ⚠ Les deux dernières sont des REPLIS : elles ne s'appliquent que lorsque la
#: forme principale ne trouve rien. Les appliquer toujours découperait deux
#: fois les annexes qui portent les deux formes.
FORMES_DE_NUMEROTATION: tuple[str, ...] = (
    "point_numerote",
    "point_lettre",
    "tiret",
)

#: 🔴 Domaine FERMÉ des formes de SOUS-numérotation, et il en faut deux.
#:
#:   `paren`  `(a)` `(b)` `(c)`   les treize annexes de l acte de base
#:   `point`  `a.` `b.` `c.`      l annexe XIV, ajoutee par 2026/1744
#:
#: ⚠ L annexe XIV emploie `a.` et non `(a)`. Chercher la seule forme `(a)` y
#: rendait ZERO sous-point, et ses six categories de codes de designation
#: etaient perdues. La seconde forme est un REPLI : elle ne s applique que si
#: la premiere ne trouve rien, sans quoi un `a.` cite dans une phrase de l acte
#: de base deviendrait un sous-point.
FORMES_DE_SOUS_NUMEROTATION: tuple[str, ...] = ("paren", "point")


def _sequence_croissante(
    plat: str, motif: str, premier: str, suivant: Any
) -> list[tuple[int, str]]:
    """Les bornes d'une séquence croissante SANS TROU, et elles seules.

    🔴 Même idiome que `construire_corpus._items_d_amendement` : le corps d'une
    annexe porte des marqueurs cités dans son texte, et seule la suite sans
    trou identifie le niveau de structure. Un comptage naïf en trouverait des
    dizaines de trop, et le décompte paraîtrait précis.
    """
    gardees: list[tuple[int, str]] = []
    attendu = premier
    for trouve in re.finditer(motif, plat):
        if trouve.group(1) == attendu:
            gardees.append((trouve.start(), attendu))
            attendu = suivant(attendu)
    return gardees


def segmenter(plat: str) -> tuple[str, list[dict[str, Any]]]:
    """Le chapeau d'une annexe, puis ses points et leurs sous-points.

    🔴 LA SÉQUENCE CROISSANTE, et non une expression régulière seule. Le corps
    d'une annexe porte des `(a)` imbriqués et des nombres cités dans son texte.
    Seule la suite `1. 2. 3. …` **sans trou** identifie les points de premier
    niveau, et seule la suite `(a) (b) (c) …` **qui redémarre** identifie les
    sous-points d'un point.

    ⚠ Même idiome que `construire_corpus._items_d_amendement`, pour la même
    raison : un comptage naïf en trouverait des dizaines de trop, et le
    décompte paraîtrait précis.
    """
    # --- forme PRINCIPALE : les points numerotes `1.` `2.` `3.`
    gardees = _sequence_croissante(
        plat, r"(?:^|\s)(\d{1,2})\.\s+[A-Z(]", "1", lambda n: str(int(n) + 1)
    )
    forme = "point_numerote"

    # --- REPLI 1 : les points en LETTRES, au premier niveau. L annexe XIII
    # porte `(a)` a `(g)` sans aucun point englobant : ses sept criteres de
    # designation des modeles a risque systemique etaient perdus.
    if not gardees:
        gardees = _sequence_croissante(
            plat, r"\(([a-z])\)\s", "a", lambda lettre: chr(ord(lettre) + 1)
        )
        forme = "point_lettre"

    # --- REPLI 2 : les TIRETS CADRATINS. L annexe II liste seize infractions
    # penales sans aucune numerotation.
    #
    # ⚠ Le tiret n est pas une sequence : il n a pas de numero a verifier. On
    # le NUMEROTE par son rang, et la forme le dit -- pour qu un lecteur ne
    # prenne pas ce rang pour une numerotation du JO.
    if not gardees:
        tirets = [t.start() for t in re.finditer(r"(?:^|\s)[—–]\s+", plat)]
        gardees = [(position, str(rang + 1)) for rang, position in enumerate(tirets)]
        forme = "tiret"

    chapeau = _plat(plat[: gardees[0][0]]) if gardees else _plat(plat)

    points: list[dict[str, Any]] = []
    for rang, (position, numero) in enumerate(gardees):
        fin = gardees[rang + 1][0] if rang + 1 < len(gardees) else len(plat)
        corps = _plat(plat[position:fin])

        # 🔴 Les sous-points ne se cherchent QUE sous un point numerote. Sous un
        # point en lettres, un `(a)` serait le point lui-meme ; sous un tiret, il
        # n y a pas de second niveau dans les annexes mesurees.
        sous: list[dict[str, str]] = []
        if forme == "point_numerote":
            retenues = _sequence_croissante(
                corps, r"\(([a-z])\)\s", "a", lambda lettre: chr(ord(lettre) + 1)
            )
            forme_sous = "paren"
            # 🔴 REPLI : la forme `a.` de l annexe XIV. Chercher la seule forme
            # `(a)` y rendait ZERO sous-point, et ses six categories de codes
            # de designation etaient perdues.
            if not retenues:
                retenues = _sequence_croissante(
                    corps,
                    r"(?:^|\s)([a-z])\.\s+[A-Z]",
                    "a",
                    lambda lettre: chr(ord(lettre) + 1),
                )
                forme_sous = "point"
            for rang2, (pos2, lettre2) in enumerate(retenues):
                fin2 = (
                    retenues[rang2 + 1][0] if rang2 + 1 < len(retenues) else len(corps)
                )
                sous.append(
                    {
                        "lettre": lettre2,
                        "texte": _plat(corps[pos2:fin2]),
                        "forme": forme_sous,
                    }
                )

        points.append(
            {
                "numero": numero,
                "texte": corps,
                "sous_points": sous,
                "forme_de_numerotation": forme,
            }
        )
    return chapeau, points


def _ambiguites_d_annexe(
    texte: str, nature_chapeau: str, nature_preuve: str, conditions: list[dict[str, str]]
) -> list[str]:
    """Les ambiguïtés d'un élément d'annexe. 🔴 Nommées, jamais tranchées."""
    gardees: list[str] = []
    if nature_chapeau == "autre":
        gardees.append(
            "chapeau_de_nature_INDETERMINEE : la forme du chapeau n est pas "
            "reconnue, donc la force normative de cet element n est pas "
            "attribuee. Lui en preter une serait l inventer."
        )
    if nature_chapeau == "definition":
        gardees.append(
            "force_DEFINITIONNELLE_et_non_obligatoire : le chapeau DEFINIT un "
            "perimetre au lieu d imposer une conduite. Compter cet element "
            "comme une obligation ferait apparaitre une exigence la ou le "
            "texte qualifie."
        )
    if nature_chapeau == "enumeration":
        gardees.append(
            "simple_ENUMERATION : le chapeau enumere des references sans en "
            "tirer d obligation. Cet element est un renvoi, pas une exigence."
        )
    if re.search(r"\bas applicable\b|\bwhere relevant\b|\bif applicable\b", texte, re.I):
        gardees.append(
            "portee_CONDITIONNELLE_non_resolue : l element porte « as "
            "applicable » ou equivalent. Ce qui le rend applicable n est pas "
            "dit par la forme."
        )
    if nature_preuve == "indeterminee":
        gardees.append(
            "nature_de_preuve_indeterminee : aucun indice de forme ne fait "
            "pencher. Proposer une nature serait l inventer."
        )
    if len(conditions) > 2:
        gardees.append(
            f"conditions_imbriquees : {len(conditions)} formes conditionnelles "
            "dans un meme element."
        )
    return gardees


def instruire(corpus: Path) -> dict[str, Any]:
    """Instruire les annexes du corpus consolidé."""
    # 🔴 LE GARDE AVANT TOUTE LECTURE. Sans lui, un corpus absent faisait
    # remonter un `FileNotFoundError` nu -- exit 1 et une trace Python -- au
    # lieu d un refus DECLARE avec son code.
    #
    # ⚠ Une trace n est pas un diagnostic : elle dit ou le code a casse, pas ce
    # que l operateur doit corriger. Et un code 1 se confond avec une DERIVE,
    # qui est tout autre chose qu une entree absente.
    declaration = corpus / "SOURCES.json"
    _exiger(
        declaration.is_file(),
        f"corpus absent ou incomplet : {declaration} est introuvable. "
        "Verifier le chemin passe a `--corpus`.",
    )
    sources = json.loads(declaration.read_text(encoding="utf-8"))
    par_role = {str(s["role"]): s for s in sources["sources"]}
    textes: dict[str, str] = {}
    for role, declaree in par_role.items():
        cible = corpus / "sources" / str(declaree["fichier"])
        _exiger(cible.is_file(), f"source officielle absente : {cible}")
        octets = cible.read_bytes()
        obtenue = hashlib.sha256(octets).hexdigest()
        _exiger(
            obtenue == str(declaree["sha256"]),
            f"{cible.name} ne porte pas l empreinte declaree. 🔴 Aucune "
            "instruction sur des octets dont l empreinte ne concorde pas.",
        )
        textes[role] = octets.decode("utf-8")

    inventaire = json.loads((corpus / "articles.json").read_text(encoding="utf-8"))
    annonces = {str(a["numero"]): a for a in inventaire["annexes"]}

    corps_par_annexe = _texte_des_annexes(textes["acte_de_base"])
    # 🔴 LES ANNEXES AJOUTEES, lues dans l acte MODIFICATIF. Leur texte vit a
    # l interieur d une citation, exactement comme celui des six articles
    # inseres -- et la borne est la meme : le guillemet fermant de l item.
    #
    # ⚠ Sans cette lecture, le jalon precedent annoncait « 128 / 128 — 100 % »
    # en EXCLUANT l annexe XIV du denominateur. Un denominateur qui exclut ce
    # qui manque rend TOUJOURS 100 %, et c est le defaut que ce depot nomme
    # lui-meme depuis les six articles inseres.
    corps_par_annexe.update(_annexes_ajoutees(textes["acte_modificatif"]))
    # 🔴 Le rapprochement AVANT l instruction. L annexe XIV est AJOUTEE par
    # l amendement : son texte vit dans une citation, pas dans l acte de base.
    # L omettre en silence amputerait le denominateur, et un denominateur
    # ampute surevalue tout taux au-dessus.
    de_base = {n for n, a in annonces.items() if a.get("origine") == "acte_de_base"}
    ajoutees = sorted(set(annonces) - de_base)
    # 🔴 LE RAPPROCHEMENT EST DESORMAIS TOTAL. Il portait sur les seules
    # annexes de l acte de base, et laissait donc l annexe XIV hors du
    # denominateur sans que rien ne crie.
    #
    # ⚠ Un rapprochement qui ne porte que sur ce qu on sait lire ne mesure pas
    # l exhaustivite : il mesure la lecture.
    manquantes = sorted(set(annonces) - set(corps_par_annexe))
    _exiger(
        not manquantes,
        f"annexe(s) annoncee(s) par l inventaire et ABSENTE(s) du decoupage : "
        f"{manquantes}. 🔴 Le denominateur serait ampute, et tout taux "
        "au-dessus surevalue.",
    )

    lignes: list[dict[str, Any]] = []
    par_annexe: dict[str, dict[str, Any]] = {}
    for numero in sorted(annonces, key=lambda n: (len(n), n)):
        plat = _plat(corps_par_annexe[numero])
        chapeau, points = segmenter(plat)
        nature_ch, forme = nature_du_chapeau(chapeau)
        par_annexe[numero] = {
            "chapeau": chapeau,
            "nature_du_chapeau": nature_ch,
            "forme_qui_a_tranche": forme,
            "forme_de_numerotation": (
                points[0]["forme_de_numerotation"] if points else None
            ),
            "points": len(points),
            "sous_points": sum(len(p["sous_points"]) for p in points),
            "origine": annonces[numero].get("origine"),
            "caracteres": len(plat),
            "empreinte_du_texte": hashlib.sha256(plat.encode("utf-8")).hexdigest(),
        }

        def _poser(
            texte: str, point: str, sous_point: str | None, numero: str = numero,
            chapeau: str = chapeau, nature_ch: str = nature_ch,
        ) -> None:
            nature_preuve, indices = _nature_de_preuve(texte)
            conditions = _releves(texte, MOTIFS_DE_CONDITION)
            identifiant = (
                f"AIA-ANX{numero}-P{point}"
                if sous_point is None
                else f"AIA-ANX{numero}-P{point}{sous_point.upper()}"
            )
            lignes.append(
                {
                    "exigence_candidate_id": identifiant,
                    # 🔴 LA HIERARCHIE, conservee telle que le JO la porte.
                    "annexe": numero,
                    "point": point,
                    "sous_point": sous_point,
                    "intitule_officiel_de_l_annexe": annonces[numero].get(
                        "intitule_officiel"
                    ),
                    "localisateur_officiel": f"{ELI_BASE}#anx_{numero}",
                    "source_fichier": str(par_role["acte_de_base"]["fichier"]),
                    "texte": texte,
                    "empreinte_du_texte": hashlib.sha256(
                        texte.encode("utf-8")
                    ).hexdigest(),
                    # 🔴 LA FORCE EST HERITEE, et l heritage est DECLARE. Un
                    # element de liste ne porte aucun verbe : sa force vient du
                    # chapeau, et le chapeau est CITE pour que le lecteur juge.
                    "force_normative_heritee": {
                        "du_chapeau_de_l_annexe": chapeau,
                        "nature": nature_ch,
                        "⚠": (
                            "l heritage est une LECTURE, pas une mesure. Cet "
                            "element ne porte pas d obligation propre."
                        ),
                    },
                    "conditions_d_applicabilite": conditions,
                    "exceptions": _releves(texte, MOTIFS_D_EXCEPTION),
                    "reserves_sans_prejudice": [
                        {"forme": "sans_prejudice", "extrait": _plat(m.group(0))}
                        for m in re.finditer(MOTIF_RESERVE, texte)
                    ],
                    "dependances_reglementaires": _dependances(texte),
                    "nature_de_preuve_proposee": nature_preuve,
                    "indices_de_nature": indices,
                    "ambiguites_conservees": _ambiguites_d_annexe(
                        texte, nature_ch, nature_preuve, conditions
                    ),
                    "review_status": "extracted",
                    "checked_on": None,
                }
            )

        for point in points:
            # 🔴 Le point est pose MEME quand il porte des sous-points : son
            # texte d attaque -- « A general description of the AI system
            # including: » -- porte la categorie que les sous-points detaillent.
            # L omettre perdrait le niveau intermediaire de la hierarchie.
            _poser(point["texte"], str(point["numero"]), None)
            for sous in point["sous_points"]:
                _poser(sous["texte"], str(point["numero"]), sous["lettre"])

    natures_ch = Counter(v["nature_du_chapeau"] for v in par_annexe.values())
    formes = Counter(str(v["forme_de_numerotation"]) for v in par_annexe.values())
    natures_pr = Counter(x["nature_de_preuve_proposee"] for x in lignes)
    return {
        "document": "instruction-des-annexes-couche-3",
        "schema_version": 1,
        "corpus_id": "eu-ai-act",
        "corpus_version": "2026-07-27",
        "engendre_par": "scripts/instruire_annexes.py",
        "ce_que_ce_fichier_est": (
            "Le niveau 3 pour les ANNEXES : la decomposition de chaque annexe "
            "en points et sous-points, avec la force normative HERITEE de son "
            "chapeau, les conditions, exceptions, dependances, une nature de "
            "preuve PROPOSEE et les ambiguites CONSERVEES."
        ),
        "ce_que_ce_fichier_N_EST_PAS": [
            "🔴 Ce ne sont PAS des exigences du referentiel. "
            "`review_status: extracted`, `checked_on: null`, et aucune cle "
            "`requirements`.",
            "🔴 Ce n est AUCUNE validation juridique. La force normative d un "
            "element est HERITEE de son chapeau, et cet heritage est une "
            "LECTURE -- l element ne porte pas d obligation propre.",
            "⚠ Un point d annexe III n est PAS une obligation : son chapeau "
            "DEFINIT un perimetre. Un point d annexe I est un renvoi a un acte "
            "de l Union, pas une exigence.",
            "⚠ L unite est le POINT ou le SOUS-POINT, et non la phrase : "
            "imposer la phrase rendrait 44 unites pour les treize annexes, la "
            "ou leur structure en porte plus de deux cents.",
        ],
        "pourquoi_le_point_et_non_la_phrase": {
            "mesure": (
                "L extracteur d articles exige `shall` par phrase. Les annexes "
                "III et IV portent UNE phrase normative chacune -- leur "
                "chapeau -- pour 7 350 et 5 773 caracteres. Les annexes I, II, "
                "VI et X en portent ZERO."
            ),
            "consequence": (
                "🔴 L annexe III determine l APPLICABILITE de tout le regime "
                "haut risque et l annexe IV est la cible directe des Evidence "
                "Packs. Une methode qui les voit comme une phrase ne les voit "
                "pas."
            ),
        },
        "provenance": {
            "octets_officiels": [
                {"fichier": str(s["fichier"]), "sha256": str(s["sha256"])}
                for s in sources["sources"]
            ],
            "annexes_annoncees_par_l_inventaire": len(annonces),
            "annexes_de_l_acte_de_base": len(de_base),
            "annexes_AJOUTEES_desormais_instruites": ajoutees,
            "comment_les_ajoutees_sont_lues": (
                "🟢 Leur texte vit a l interieur d une citation de l acte "
                "modificatif, et il est desormais lu la -- borne au guillemet "
                "fermant de l item, exactement comme celui des six articles "
                "inseres. La lacune NOMMEE au jalon precedent est COMBLEE, et "
                "le rapprochement porte maintenant sur les QUATORZE annexes "
                "annoncees."
            ),
        },
        "decomptes": {
            "annexes_instruites": len(par_annexe),
            "annexes_annoncees": len(annonces),
            "elements_candidats": len(lignes),
            "points": sum(v["points"] for v in par_annexe.values()),
            "sous_points": sum(v["sous_points"] for v in par_annexe.values()),
            "par_nature_de_chapeau": dict(sorted(natures_ch.items())),
            "par_forme_de_numerotation": dict(sorted(formes.items())),
            "par_nature_de_preuve": dict(sorted(natures_pr.items())),
            "portant_au_moins_une_condition": sum(
                1 for x in lignes if x["conditions_d_applicabilite"]
            ),
            "portant_au_moins_une_exception": sum(1 for x in lignes if x["exceptions"]),
            "portant_au_moins_une_dependance": sum(
                1 for x in lignes if x["dependances_reglementaires"]
            ),
            "portant_au_moins_une_ambiguite": sum(
                1 for x in lignes if x["ambiguites_conservees"]
            ),
        },
        "annexes": par_annexe,
        "elements_candidats": lignes,
        "limites": [
            "🔴 AUCUN element n est relu. `checked_on` vaut `null` sur la "
            "totalite, et c est la barriere qui empeche un element d etre "
            "compte au denominateur de couverture.",
            "⚠ La force normative est HERITEE du chapeau. Un chapeau de nature "
            "`autre` laisse ses elements sans force attribuee, et c est "
            "declare plutot que devine.",
            "⚠ La hierarchie relevee est a DEUX niveaux -- point et "
            "sous-point. Aucun sous-sous-point `(i)` n existe dans les treize "
            "annexes de l acte de base : zero occurrence mesuree. On n en "
            "invente pas un troisieme.",
            "⚠ Les annexes AJOUTEES par l acte modificatif ne sont pas "
            "instruites ici, et elles sont NOMMEES.",
        ],
    }


def main(argv: list[str] | None = None) -> int:
    analyseur = argparse.ArgumentParser(description="Instruire les annexes")
    analyseur.add_argument("--corpus", type=Path, required=True)
    analyseur.add_argument("--verifier", action="store_true")
    arguments = analyseur.parse_args(argv)

    try:
        rendu = instruire(arguments.corpus)
    except AnnexesRefusees as refus:
        print(f"[REFUS] {refus}")
        return 2

    sortie = arguments.corpus / "instruction-annexes-couche-3.json"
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
    for clef, valeur in rendu["decomptes"].items():
        print(f"  {clef:<38} {valeur}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
