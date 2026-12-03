"""`C01` couche 3 — instruire un article : décomposer, situer, sourcer.

## 🔴 Ce que ce fichier produit, et ce qu'il ne produit PAS

Il produit, par **phrase normative** d'un article de la file de travail, une
**exigence atomique candidate** portant : ses acteurs, ses conditions
d'applicabilité, ses exceptions, ses dépendances réglementaires, sa nature de
preuve **proposée**, et ses ambiguïtés **conservées**.

🔴 **Il ne produit AUCUNE exigence du référentiel.** Chaque entrée porte
`review_status: extracted` et `checked_on: null`, et ce fichier ne porte
jamais de clé `requirements`. Les deux verrous de `candidats.py` restent
intacts, et aucun n'est contourné.

## 🔴 Pourquoi ici, et non dans `candidates.json`

`candidats.py` déclare la règle du flux : « Le jour où un candidat est
instruit, il ne change pas de statut — il **quitte** ce fichier pour
`requirements`. » Et `requirements` **exige** `checked_on`.

⚠ L'état *instruit mais non relu juridiquement* n'avait donc **aucun
domicile** : il tombait entre les deux contrats. Ce fichier le lui donne, au
**niveau 3** de la cascade que le corpus déclare déjà — à côté de
`articles.json` (niveau 1) et `dispositions.json` (niveau 2), et nommé par
`file-de-travail-couche-3.json`, qui est la *demande de travail* à laquelle il
répond.

🔴 **Ce n'est pas un système parallèle** : il consomme les contrats existants
par RÉFÉRENCE — l'empreinte de phrase de `candidates.json`, le classement
d'acteurs de `dispositions.json`, les octets officiels et leur empreinte.

## 🔴 Ce que la méthode N'ÉTABLIT PAS

* **Aucune validation juridique.** La `nature_de_preuve` est une *proposition*
  de classement, lue sur la forme du verbe et de l'objet. Un juriste peut la
  renverser.
* **Aucune résolution d'ambiguïté.** Une phrase à destinataire indéterminé, un
  renvoi circulaire, une condition dont la portée est discutable sont
  **conservés et nommés**, jamais tranchés.
* **Aucune atomicité garantie au-delà de la phrase.** L'unité est la phrase
  normative, comme au niveau 2. Une phrase qui porte deux obligations
  distinctes est signalée `plusieurs_obligations_dans_une_phrase` plutôt que
  découpée arbitrairement.

## Usage

    python scripts/instruire_articles.py --corpus corpus/eu-ai-act/2026-07-27 \\
        --candidats ../neomundi-evidence-dossiers/referentials/eu-ai-act/2026-07-27/candidates.json

Codes de sortie :

| code | sens |
|---|---|
| `0` | écrit, ou à jour en `--verifier` |
| `1` | `--verifier` : l'artefact ne correspond plus au recalcul |
| `2` | une entrée est absente, altérée, ou le rapprochement échoue |
| `3` | **NON TESTÉ** en `--verifier` : le dépôt voisin n'est pas joignable. 🔴 Ce n'est PAS un accord |

🔴 **Pourquoi un `3` et non un `0`.** Le dépôt des candidats est **privé**, et
l'organisation ne porte aucun secret inter-dépôts : la CI de ce dépôt **ne
peut pas** le joindre. Un `--verifier` qui rendrait `0` dans ce cas
transformerait l'absence de vérification en vérification réussie.

⚠ Et pas un `2` non plus : en mode ÉCRITURE, une file absente est un refus —
on ne produit pas une instruction muette. En mode VÉRIFICATION, c'est une
abstention, et les deux ne se confondent pas.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any

RACINE = Path(__file__).resolve().parents[1]
ELI_BASE = "http://data.europa.eu/eli/reg/2024/1689/oj"
ELI_AMENDEMENT = "http://data.europa.eu/eli/reg/2026/1744/oj"

# 🔴 La console Windows est en `cp1252` : un emoji dans un `print` la fait
# planter. Même parade que `COV-001`.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# 🔴 L EXTRACTEUR EST REUTILISE, jamais reecrit. `analyser_dispositions`
# porte le decoupage en phrases, le classement d acteur et le bornage des
# articles -- y compris la borne par la premiere ANNEXE, payee le 2026-12-03.
# En ecrire une seconde copie garantirait qu elles divergent un jour, et deux
# classements du meme texte seraient alors tous les deux « officiels ».
sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyser_dispositions import (  # noqa: E402
    _articles_du_texte,
    _classer,
    _corps_des_articles_inseres,
    _phrases,
)

#: Domaine FERMÉ des natures de preuve PROPOSÉES.
#:
#: ⚠ `indeterminee` n'est pas un défaut de la méthode : c'est le cas le plus
#: fréquent et le plus honnête. Une obligation de « veiller à ce que » ne dit
#: pas par quoi on le prouve, et le deviner serait inventer.
NATURES_DE_PREUVE: tuple[str, ...] = (
    "mesurable",
    "organisationnelle",
    "appreciation_juridique",
    "indeterminee",
)

#: 🔴 Les formes d'une CONDITION d'applicabilité, relevées dans le texte.
#: Chacune est une forme du JO, pas une devinette.
MOTIFS_DE_CONDITION: tuple[tuple[str, str], ...] = (
    ("where", r"\bWhere\b[^.;:]{0,200}"),
    ("if", r"\bIf\b[^.;:]{0,200}"),
    ("for_high_risk", r"\bFor high-risk AI systems\b[^.;:]{0,200}"),
    ("for_the_purposes", r"\bFor the purposes of\b[^.;:]{0,160}"),
    ("to_the_extent", r"\bto the extent\b[^.;:]{0,160}"),
    ("prior_to", r"\b(?:Prior to|Before)\b[^.;:]{0,160}"),
    ("when", r"\bWhen\b[^.;:]{0,200}"),
)

#: 🔴 Les formes d'une EXCEPTION. ⚠ `Without prejudice to` n'en est PAS une :
#: elle PRÉSERVE une autre règle au lieu d'écarter celle-ci. La confondre
#: inverserait le sens, et c'est pourquoi elle est relevée à part.
MOTIFS_D_EXCEPTION: tuple[tuple[str, str], ...] = (
    ("derogation", r"\bBy way of derogation\b[^.;:]{0,200}"),
    ("notwithstanding", r"\bNotwithstanding\b[^.;:]{0,200}"),
    ("except", r"\bexcept(?:\s+(?:where|for|if|that))?\b[^.;:]{0,160}"),
    ("unless", r"\bunless\b[^.;:]{0,160}"),
    ("however", r"\bHowever\b[^.;:]{0,160}"),
)

#: ⚠ Relevée mais JAMAIS comptée comme exception.
MOTIF_RESERVE = r"\bWithout prejudice to\b[^.;:]{0,160}"

#: 🔴 Les DÉPENDANCES réglementaires : ce que la phrase rend nécessaire de
#: lire ailleurs. Trois gîtes, et ils ne se confondent pas.
MOTIFS_DE_DEPENDANCE: tuple[tuple[str, str], ...] = (
    ("article_du_meme_acte", r"\bArticle\s+(\d+[a-z]*(?:\(\d+[a-z]*\))?)"),
    ("annexe_du_meme_acte", r"\bAnnex\s+([IVX]+)"),
    ("autre_acte", r"\b((?:Regulation|Directive|Decision)\s+\(EU\)\s+\d{4}/\d+)"),
)

#: 🔴 Ce qui fait pencher vers une nature de preuve. Les motifs sont lus dans
#: la phrase, et le classement rendu est le PLUS PRUDENT des applicables :
#: `indeterminee` l'emporte sur tout, puis `appreciation_juridique`.
MOTIFS_DE_NATURE: tuple[tuple[str, str], ...] = (
    (
        "mesurable",
        r"\b(?:logs?|records?|documentation|register(?:ed|ing)?|draw up|keep"
        r"|retain|accuracy|robustness|metrics?|test(?:ing|ed)?|declaration"
        r"|instructions for use|technical documentation)\b",
    ),
    (
        "organisationnelle",
        r"\b(?:quality management|procedures?|policies|mandate|cooperat|inform"
        r"|notify|report|appoint|establish|implement|maintain|train(?:ing)?"
        r"|governance|arrangements?)\b",
    ),
    (
        "appreciation_juridique",
        r"\b(?:appropriate|adequate|reasonabl|necessar|proportionat|sufficient"
        r"|where relevant|as applicable|due regard|best efforts)\b",
    ),
)


#: 🔴 Domaine FERMÉ des périmètres d'instruction, du plus étroit au plus large.
#:
#: ⚠ `strict` et `large` exigent tous deux que l'OPÉRATEUR soit destinataire.
#: Ils manquent donc, **par construction**, les articles 10 à 15 — le cœur des
#: exigences haut-risque — qui écrivent « High-risk AI systems shall… » sans
#: nommer de porteur : 32 de leurs 35 phrases sont `indetermine`.
#:
#: 🔴 J'AI AFFIRMÉ LE CONTRAIRE au jalon précédent — que la file LARGE portait
#: les articles 10 à 15. C'était faux, et la mesure le dit. Un périmètre bâti
#: sur le destinataire grammatical ne peut pas atteindre un texte dont le sujet
#: est le SYSTÈME.
#:
#: `normatif` est donc le périmètre par défaut : tout article portant au moins
#: une phrase normative. ⚠ Confondre « aucun opérateur nommé » et « aucune
#: obligation » est le sixième défaut capitalisé de ce chantier.
PERIMETRES: tuple[str, ...] = ("strict", "large", "normatif")


def _clauses_normatives(phrase: str) -> list[dict[str, object]]:
    """Les clauses normatives d'une phrase, SANS la découper.

    🔴 CE QUE CETTE FONCTION FAIT, ET CE QU'ELLE REFUSE DE FAIRE. Elle
    **expose** combien d'obligations une phrase porte et où chacune commence.
    Elle ne produit **pas** une exigence par clause.

    ⚠ POURQUOI PAS DE DÉCOUPAGE. Mesure du 2026-12-03 sur les 794 phrases
    normatives : **78** portent plusieurs marqueurs, et **17** seulement
    portent une énumération `(a) (b) (c)…` que le JO marque lui-même. Or
    l'énumération **ne s'aligne pas** sur les marqueurs :

        art. 17 — « That system shall be documented [...] and shall include at
                   least the following aspects: (a) ... (m) »

    Les treize items appartiennent au **second** `shall`. Découper à
    l'énumération rattacherait les items à la mauvaise obligation.

    🔴 Savoir QUEL marqueur gouverne une énumération est une **lecture**, pas
    une forme. La limite à la phrase ne se lève donc pas mécaniquement sans
    dégrader la traçabilité — et ce champ donne l'information d'atomicité sans
    fabriquer d'exigence.
    """
    clauses: list[dict[str, object]] = []
    marqueurs = list(re.finditer(r"@bshall(@s+not)?@b".replace("@", chr(92)), phrase))
    for rang, marqueur in enumerate(marqueurs):
        debut = 0 if rang == 0 else marqueurs[rang - 1].end()
        fin = marqueurs[rang + 1].start() if rang + 1 < len(marqueurs) else len(phrase)
        prefixe = phrase[debut : marqueur.start()]
        classe, classes = _classer(prefixe)
        clauses.append(
            {
                "rang": rang + 1,
                "nature": "interdiction" if marqueur.group(1) else "obligation",
                "acteur_du_prefixe": classe,
                "acteurs_trouves": classes,
                # ⚠ Borné : la clause situe l'obligation, elle ne recopie pas
                # la phrase. La phrase entière est portée par l'exigence.
                "debut_dans_la_phrase": marqueur.start(),
                "extrait_borne": phrase[marqueur.start() : fin][:180],
            }
        )
    return clauses


class InstructionRefusee(Exception):
    """Les entrées sont absentes, altérées, ou le rapprochement échoue."""


def _exiger(condition: bool, message: str) -> None:
    if not condition:
        raise InstructionRefusee(message)


def _plat(fragment: str) -> str:
    nu = unicodedata.normalize("NFC", fragment).replace("\xa0", " ")
    return re.sub(r"\s+", " ", nu).strip()


def _releves(phrase: str, motifs: tuple[tuple[str, str], ...]) -> list[dict[str, str]]:
    """Les occurrences d'un jeu de motifs, avec leur forme et leur extrait.

    ⚠ L'extrait est BORNÉ à la ponctuation suivante, et la borne est dans le
    motif. Un extrait non borné recopierait la phrase entière et ne
    distinguerait plus la condition de l'obligation.
    """
    trouves: list[dict[str, str]] = []
    for forme, motif in motifs:
        for occurrence in re.finditer(motif, phrase):
            extrait = _plat(occurrence.group(0))
            if any(t["extrait"] == extrait for t in trouves):
                continue
            trouves.append({"forme": forme, "extrait": extrait})
    return trouves


def _dependances(phrase: str) -> list[dict[str, str]]:
    """Ce que la phrase oblige à lire ailleurs."""
    trouves: list[dict[str, str]] = []
    for genre, motif in MOTIFS_DE_DEPENDANCE:
        for occurrence in re.finditer(motif, phrase):
            cible = occurrence.group(1)
            if any(t["cible"] == cible and t["genre"] == genre for t in trouves):
                continue
            trouves.append({"genre": genre, "cible": cible})
    return trouves


def _nature_de_preuve(phrase: str) -> tuple[str, list[str]]:
    """La nature de preuve PROPOSÉE, et les indices qui l'ont fait pencher.

    🔴 LE PLUS PRUDENT L'EMPORTE. Une phrase qui porte à la fois un objet
    documentaire et un qualificatif d'appréciation — « appropriate technical
    documentation » — relève de l'**appréciation juridique**, pas de la mesure :
    c'est le qualificatif qui décide si la documentation suffit, et aucune
    mesure ne tranche « appropriate ».

    ⚠ Et l'absence d'indice rend `indeterminee`, jamais un classement par
    défaut. Deviner la nature d'une preuve est exactement ce que la barrière de
    qualification existe pour empêcher.
    """
    indices: list[str] = []
    atteints: set[str] = set()
    for nature, motif in MOTIFS_DE_NATURE:
        for occurrence in re.finditer(motif, phrase, re.IGNORECASE):
            atteints.add(nature)
            mot = occurrence.group(0).lower()
            if mot not in indices:
                indices.append(mot)
    if "appreciation_juridique" in atteints:
        return "appreciation_juridique", indices
    if "organisationnelle" in atteints:
        return "organisationnelle", indices
    if "mesurable" in atteints:
        return "mesurable", indices
    return "indeterminee", indices


def _ambiguites(
    phrase: str,
    classe: str,
    conditions: list[dict[str, str]],
    nature: str,
    obligations: int,
) -> list[str]:
    """Les ambiguïtés CONSERVÉES. 🔴 Nommées, jamais tranchées."""
    gardees: list[str] = []
    if classe == "indetermine":
        gardees.append(
            "destinataire_indetermine : la phrase ne nomme aucune classe "
            "d acteur dans son prefixe. L article 16 peut en designer le "
            "porteur, et c est une lecture, pas une mesure."
        )
    if classe == "plusieurs_classes":
        gardees.append(
            "plusieurs_classes_dans_le_prefixe : au moins deux classes "
            "d acteurs apparaissent avant le marqueur. Attribuer l obligation "
            "a l une d elles serait un choix, pas une extraction."
        )
    # 🔴 LE COMPTE EST PASSE, jamais recalcule. Ma premiere version comptait
    # `" shall "` AVEC ESPACES, pendant que le champ `obligations_dans_la_phrase`
    # comptait `\bshall\b` : deux comptes pour le meme fait, et ils divergeaient.
    #
    # ⚠ Mesure : `AIA-ART26-D05` portait 2 marqueurs et ne les signalait pas,
    # parce que l un est suivi d un deux-points et non d un espace. Un compte
    # par sous-chaine ne voit pas la ponctuation.
    if obligations > 1:
        gardees.append(
            "plusieurs_obligations_dans_une_phrase : plus d un marqueur "
            "normatif. La phrase n est pas decoupee : un decoupage arbitraire "
            "produirait des exigences que le texte ne porte pas."
        )
    if nature == "indeterminee":
        gardees.append(
            "nature_de_preuve_indeterminee : aucun indice de forme ne fait "
            "pencher. Proposer une nature serait l inventer."
        )
    if len(conditions) > 2:
        gardees.append(
            f"conditions_imbriquees : {len(conditions)} formes conditionnelles "
            "relevees dans une meme phrase. Leur ordre de composition n est pas "
            "etabli par la forme."
        )
    return gardees


def instruire(
    corpus: Path,
    chemin_candidats: Path,
    perimetre: str = "normatif",
    articles_demandes: list[str] | None = None,
) -> dict[str, Any]:
    """Instruire les articles du périmètre demandé.

    ⚠ Le défaut par défaut est `normatif` — tout article portant au moins une
    phrase normative — et non `strict`. Les périmètres bâtis sur le
    destinataire grammatical manquent les articles 10 à 15 par construction.
    """
    if perimetre not in PERIMETRES:
        msg = (
            f"perimetre {perimetre!r} hors du domaine ferme "
            f"({', '.join(PERIMETRES)})"
        )
        raise InstructionRefusee(msg)
    sources = json.loads((corpus / "SOURCES.json").read_text(encoding="utf-8"))
    par_role = {str(s["role"]): s for s in sources["sources"]}
    for declaree in par_role.values():
        cible = corpus / "sources" / str(declaree["fichier"])
        _exiger(cible.is_file(), f"source officielle absente : {cible}")
        obtenue = hashlib.sha256(cible.read_bytes()).hexdigest()
        _exiger(
            obtenue == str(declaree["sha256"]),
            f"{cible.name} ne porte pas l empreinte declaree. 🔴 Aucune "
            "instruction sur des octets dont l empreinte ne concorde pas.",
        )

    dispositions = json.loads((corpus / "dispositions.json").read_text(encoding="utf-8"))

    # 🔴 LES PHRASES ENTIERES, RELUES DANS LES OCTETS. `dispositions.json`
    # borne son `extrait` a 200 caracteres, et la borne est declaree dans sa
    # methode. Hacher ce champ ne rapproche RIEN : mesure du 2026-12-03, 145
    # des 260 phrases -- 56 % -- restaient sans candidat.
    #
    # ⚠ C est la troisieme fois qu un champ d AFFICHAGE est lu comme un champ
    # d ANALYSE dans ce chantier : `extrait` de `articles.json` a 180
    # caracteres, puis celui de `dispositions.json` a 200. **Un champ borne ne
    # previent pas qu il est borne : il repond.**
    texte_de_base = (corpus / "sources" / str(par_role["acte_de_base"]["fichier"])).read_text(
        encoding="utf-8"
    )
    texte_modificatif = (
        corpus / "sources" / str(par_role["acte_modificatif"]["fichier"])
    ).read_text(encoding="utf-8")
    corps_par_article: dict[str, str] = dict(_articles_du_texte(texte_de_base))
    corps_par_article.update(_corps_des_articles_inseres(texte_modificatif))
    # 🔴 Le MEME decoupage et le MEME filtre que `_dispositions`, mais la
    # phrase est conservee ENTIERE. On ne modifie pas `_dispositions` : y
    # ajouter la phrase entiere ferait grossir `dispositions.json` de tout le
    # texte du reglement, et c est exactement ce que `BORNE_EXTRAIT` evite.
    phrases_par_article: dict[str, list[str]] = {}
    for numero, corps in corps_par_article.items():
        phrases_par_article[numero] = [
            phrase.strip()
            for phrase in _phrases(corps)
            if re.search(r"@bshall(@s+not)?@b".replace("@", chr(92)), phrase)
        ]
    file_de_travail = json.loads(
        (corpus / "file-de-travail-couche-3.json").read_text(encoding="utf-8")
    )
    inventaire = json.loads((corpus / "articles.json").read_text(encoding="utf-8"))
    _exiger(chemin_candidats.is_file(), f"file de candidats absente : {chemin_candidats}")
    candidats = json.loads(chemin_candidats.read_text(encoding="utf-8"))

    # 🔴 LE VERROU HERITE : si la file de candidats portait `requirements`, on
    # refuse. `candidats.py` le refuse aussi, et le refuser DEUX fois n est pas
    # redondant : ce script peut etre lance sans passer par ce chargeur.
    _exiger(
        "requirements" not in candidats,
        f"{chemin_candidats.name} porte une cle `requirements`. 🔴 Un candidat "
        "n est PAS une exigence.",
    )

    par_empreinte = {
        str(c["sentence_sha256"]): c for c in candidats["candidate_requirements"]
    }
    # 🔴 UN SECOND LIEN, DECLARE COMME PLUS FAIBLE. L empreinte du candidat ne
    # couvre pas toujours la meme chaine que la nôtre : son `excerpt` est borne
    # a 300 caracteres, et nos phrases vont jusqu a 622. Mesure du 2026-12-03 :
    # 24 phrases sur 260 ne se rapprochaient pas par empreinte, et les 24 se
    # retrouvaient par PREFIXE.
    #
    # ⚠ Les deux liens ne sont PAS fusionnes. L empreinte prouve l identite
    # OCTET POUR OCTET ; le prefixe prouve seulement que les deux lectures
    # parlent de la meme phrase. Les confondre ferait passer un lien faible
    # pour une preuve d identite, et c est precisement ce que ce chantier
    # refuse de faire ailleurs.
    longueur_de_prefixe = 60
    par_prefixe: dict[str, dict[str, Any]] = {}
    for c in candidats["candidate_requirements"]:
        par_prefixe.setdefault(_plat(str(c["excerpt"]))[:longueur_de_prefixe], c)
    par_numero = {str(a["numero"]): a for a in dispositions["articles"]}
    intitules = {
        str(a["numero"]): (a.get("intitule_officiel"), a.get("origine"))
        for a in inventaire["articles"]
    }

    if articles_demandes is not None:
        demandes = list(articles_demandes)
    elif perimetre == "normatif":
        # 🔴 TOUT article portant du normatif, quel que soit son destinataire.
        # ⚠ L ordre est celui de l inventaire, pas celui d une densite : un
        # ordre par densite d obligations d operateur reintroduirait le biais
        # que ce perimetre existe pour corriger.
        demandes = [
            str(a["numero"])
            for a in dispositions["articles"]
            if a["phrases_normatives"] > 0
        ]
    else:
        clef = (
            "articles_a_instruire_perimetre_STRICT"
            if perimetre == "strict"
            else "articles_a_instruire_perimetre_LARGE"
        )
        demandes = [str(x["article"]) for x in file_de_travail[clef]]

    lignes: list[dict[str, Any]] = []
    sans_candidat = 0
    rapproches_par_prefixe = 0
    for numero in demandes:
        _exiger(
            numero in par_numero,
            f"l article {numero} de la file n est pas dans `dispositions.json`",
        )
        article = par_numero[numero]
        intitule, origine = intitules.get(numero, (None, None))
        racine_eli = ELI_BASE if origine == "acte_de_base" else ELI_AMENDEMENT
        source_fichier = str(
            par_role["acte_modificatif" if article.get("source") == "acte_modificatif" else "acte_de_base"]["fichier"]
        )

        entieres = phrases_par_article.get(numero, [])
        _exiger(
            len(entieres) == len(article["detail"]),
            f"l article {numero} porte {len(article['detail'])} disposition(s) "
            f"dans `dispositions.json` et {len(entieres)} a la relecture des "
            "octets : les deux lectures divergent, et aucune n est arbitrable "
            "ici.",
        )
        for rang, (disposition, phrase_entiere) in enumerate(
            zip(article["detail"], entieres, strict=True), start=1
        ):
            phrase = _plat(phrase_entiere)
            empreinte = hashlib.sha256(phrase.encode("utf-8")).hexdigest()
            candidat = par_empreinte.get(empreinte)
            par_prefixe_seulement = None
            if candidat is None:
                sans_candidat += 1
                par_prefixe_seulement = par_prefixe.get(phrase[:longueur_de_prefixe])
                if par_prefixe_seulement is not None:
                    rapproches_par_prefixe += 1
            conditions = _releves(phrase, MOTIFS_DE_CONDITION)
            exceptions = _releves(phrase, MOTIFS_D_EXCEPTION)
            reserves = [
                {"forme": "sans_prejudice", "extrait": _plat(m.group(0))}
                for m in re.finditer(MOTIF_RESERVE, phrase)
            ]
            nature, indices = _nature_de_preuve(phrase)
            classe = str(disposition["classe"])
            clauses = _clauses_normatives(phrase)
            # 🔴 UNE seule source pour le nombre d obligations : la longueur
            # des clauses. Tout autre compte pourrait en differer.
            obligations = len(clauses)
            lignes.append(
                {
                    "exigence_candidate_id": f"AIA-ART{numero}-D{rang:02d}",
                    "article": numero,
                    "intitule_officiel_de_l_article": intitule,
                    "rang_de_la_disposition": rang,
                    "localisateur_officiel": f"{racine_eli}#art_{numero}",
                    "source_fichier": source_fichier,
                    "phrase": phrase,
                    "empreinte_de_phrase": empreinte,
                    # 🔴 Lien STRICT : identite octet pour octet de la phrase.
                    "candidate_id": candidat["candidate_id"] if candidat else None,
                    # ⚠ Lien FAIBLE, et il le dit dans son nom : il prouve que
                    # les deux lectures parlent de la meme phrase, pas qu elles
                    # en ont la meme chaine.
                    "candidate_id_rapproche_par_prefixe": (
                        par_prefixe_seulement["candidate_id"]
                        if par_prefixe_seulement
                        else None
                    ),
                    "prises_du_filet": list(candidat["catches"]) if candidat else [],
                    "acteurs": [classe],
                    # 🔴 LA MULTIPLICITE EXPOSEE, et non resolue.
                    "clauses_normatives": _clauses_normatives(phrase),
                    "obligations_dans_la_phrase": len(
                        re.findall(r"@bshall@b".replace("@", chr(92)), phrase)
                    ),
                    "marqueur_normatif": (
                        "shall not" if " shall not " in f" {phrase} " else "shall"
                    ),
                    "conditions_d_applicabilite": conditions,
                    "exceptions": exceptions,
                    "reserves_sans_prejudice": reserves,
                    "dependances_reglementaires": _dependances(phrase),
                    "nature_de_preuve_proposee": nature,
                    "indices_de_nature": indices,
                    "ambiguites_conservees": _ambiguites(
                        phrase, classe, conditions, nature, obligations
                    ),
                    # 🔴 LES DEUX CHAMPS DE LA BARRIERE, en dur et jamais
                    # parametrables : une instruction n est pas une relecture.
                    "review_status": "extracted",
                    "checked_on": None,
                }
            )

    from collections import Counter

    natures = Counter(x["nature_de_preuve_proposee"] for x in lignes)
    acteurs = Counter(x["acteurs"][0] for x in lignes)
    return {
        "document": "instruction-de-la-couche-3",
        "schema_version": 1,
        "corpus_id": "eu-ai-act",
        "corpus_version": "2026-07-27",
        "engendre_par": "scripts/instruire_articles.py",
        "ce_que_ce_fichier_est": (
            "Le niveau 3 de la cascade : la decomposition des phrases "
            "normatives en exigences atomiques CANDIDATES, avec leurs acteurs, "
            "leurs conditions, leurs exceptions, leurs dependances, une nature "
            "de preuve PROPOSEE et leurs ambiguites CONSERVEES."
        ),
        "ce_que_ce_fichier_N_EST_PAS": [
            "🔴 Ce ne sont PAS des exigences du referentiel. Chaque entree porte "
            "`review_status: extracted` et `checked_on: null`, et ce fichier ne "
            "porte jamais de cle `requirements`.",
            "🔴 Ce n est AUCUNE validation juridique. `nature_de_preuve_proposee` "
            "est une proposition lue sur la forme, qu un juriste peut renverser.",
            "⚠ Ce n est pas une resolution d ambiguite : les ambiguites sont "
            "NOMMEES et conservees, jamais tranchees.",
            "⚠ L unite est la PHRASE normative, comme au niveau 2. Une phrase "
            "portant deux obligations est signalee, jamais decoupee.",
        ],
        "provenance": {
            "octets_officiels": [
                {"fichier": str(s["fichier"]), "sha256": str(s["sha256"])}
                for s in sources["sources"]
            ],
            "dispositions": dispositions["decomptes"],
            "candidats": {
                "fichier": chemin_candidats.name,
                "candidats": len(candidats["candidate_requirements"]),
            },
        },
        "decomptes": {
            "perimetre": perimetre,
            "articles_instruits": len(demandes),
            "phrases_a_PLUSIEURS_obligations": sum(
                1 for x in lignes if x["obligations_dans_la_phrase"] > 1
            ),
            "clauses_normatives": sum(len(x["clauses_normatives"]) for x in lignes),
            "exigences_candidates": len(lignes),
            "phrases_sans_lien_strict_d_empreinte": sans_candidat,
            "phrases_rapprochees_par_PREFIXE_seulement": rapproches_par_prefixe,
            "phrases_sans_aucun_lien": sans_candidat - rapproches_par_prefixe,
            "par_nature_de_preuve": dict(sorted(natures.items())),
            "par_acteur": dict(sorted(acteurs.items())),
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
        "perimetre": perimetre,
        "articles_instruits": demandes,
        "exigences_candidates": lignes,
        "limites": [
            "🔴 AUCUNE exigence n est relue. `checked_on` vaut `null` sur la "
            "totalite, et c est la barriere qui empeche une exigence candidate "
            "d etre comptee au denominateur de couverture.",
            "⚠ La nature de preuve est lue sur des MOTIFS DE FORME. Elle ne dit "
            "pas qu une preuve existe, ni qu elle serait recevable.",
            "⚠ Les conditions et exceptions sont relevees par leur FORME "
            "ANGLAISE. Une condition exprimee autrement n est pas vue, et "
            "l absence de condition relevee ne prouve pas son absence.",
        ],
    }


def main(argv: list[str] | None = None) -> int:
    analyseur = argparse.ArgumentParser(description="Instruire la couche 3")
    analyseur.add_argument("--corpus", type=Path, required=True)
    analyseur.add_argument(
        "--candidats",
        type=Path,
        default=RACINE.parent
        / "neomundi-evidence-dossiers"
        / "referentials/eu-ai-act/2026-07-27/candidates.json",
    )
    analyseur.add_argument(
        "--perimetre",
        default="normatif",
        choices=list(PERIMETRES),
        help=(
            "perimetre d instruction. `normatif` (defaut) prend TOUT article "
            "portant une phrase normative ; `strict` et `large` exigent que "
            "l operateur soit destinataire et manquent donc les articles 10 a "
            "15 par construction."
        ),
    )
    analyseur.add_argument("--verifier", action="store_true")
    arguments = analyseur.parse_args(argv)

    # 🔴 L ABSTENTION DECLAREE, et elle ne vaut QU EN VERIFICATION. La CI de ce
    # depot ne peut pas joindre le depot des candidats : il est PRIVE et
    # l organisation ne porte aucun secret inter-depots (mesure du 2026-12-01).
    #
    # ⚠ Defaut paye le 2026-12-03 : j ai ajoute un pas de CI qui EXIGEAIT le
    # voisin, alors que j avais moi-meme documente qu il est injoignable. Le
    # refus etait correct ; c est le pas qui etait faux.
    if arguments.verifier and not arguments.candidats.is_file():
        print(
            f"[NON TESTE] la file de candidats {arguments.candidats} n est pas "
            "joignable : la regeneration a l identique n est PAS verifiee ici. "
            "🔴 Ce n est PAS un accord."
        )
        return 3

    try:
        rendu = instruire(
            arguments.corpus, arguments.candidats, arguments.perimetre
        )
    except InstructionRefusee as refus:
        print(f"[REFUS] {refus}")
        return 2

    sortie = arguments.corpus / "instruction-couche-3.json"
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
        print(f"  {clef:<42} {valeur}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
