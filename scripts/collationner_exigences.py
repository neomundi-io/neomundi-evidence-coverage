"""Collationner les exigences du référentiel sur les OCTETS OFFICIELS archivés.

## 🔴 Le défaut que ce script referme

Les 41 exigences du référentiel de la couche 3 portent toutes

    source_text_url: https://artificialintelligenceact.eu/article/<n>/

c'est-à-dire un **miroir non officiel**. Le référentiel l'avoue dans son
propre en-tête : « les `source_text_url` pointent un MIROIR non officiel : la
source officielle est l'ELI du Journal officiel […] et chaque article reste à
recollationner dessus ».

⚠ Et la chronologie aggrave le constat : les exigences portent
`checked_on: 2026-11-27` ou `2026-12-01`, tandis que les octets officiels ont
été archivés **le 2026-12-01**. Les trente premières ont donc été vérifiées
avant que la source officielle n'existe localement.

## 🔴 Ce que ce script établit, et ce qu'il n'établit PAS

**Il établit un FAIT de localisation** : l'article que l'exigence nomme existe
dans les octets officiels archivés, à telle ancre, et le texte de cet article a
telle empreinte. C'est vérifiable et reproductible.

**Il n'établit AUCUNEMENT** que l'exigence dit juste ce que l'article dit. Cela
reste un **jugement**, et sa relecture par un juriste demeure une qualification
distincte et non acquise.

## 🔴 Et le piège central : un article AMENDÉ ne se collationne pas sur l'acte de base

`SOURCES.json` le déclare : « Ce ne sont PAS des versions consolidées. Ce sont
l'acte de base et son acte modificatif, bruts. »

Donc pour un article que 2026/1744 modifie, **l'acte de base n'est pas le texte
applicable**. Ce script ne fabrique aucune consolidation : il **nomme** les
items d'amendement qui visent l'article, pour qu'un juriste sache exactement
quoi lire. Un verdict `recollation_requise_acte_modifie` n'est pas un échec du
script — c'est l'état réel du dossier.

    python scripts/collationner_exigences.py --dossiers <chemin> [--verifier]
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

import yaml

# 🔴 L extracteur d items est REUTILISE, pas reecrit. `construire_corpus` porte
# deja `_items_d_amendement`, dont la docstring explique pourquoi la selection
# est une SEQUENCE CROISSANTE et non une expression reguliere seule. En ecrire
# une seconde copie ici garantirait qu elles divergent un jour, sans bruit.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from construire_corpus import _items_d_amendement

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

RACINE = Path(__file__).resolve().parents[1]
CORPUS = RACINE / "corpus" / "eu-ai-act" / "2026-07-27"
SORTIE = CORPUS / "collation.json"
CHEMIN_REFERENTIEL = "referentials/eu-ai-act/2026-07-27/referential.yaml"

#: 🔴 Les paragraphes qu un item d amendement touche, lus dans son CHAPEAU.
#:
#: Quatre formes relevees dans 2026/1744, et aucune n est devinee :
#:
#:   « in Article 11(1), the second subparagraph is replaced »   -> 1
#:   « in Article 17, paragraph 2 is replaced »                  -> 2
#:   « Article 10 is amended as follows: (a) paragraph 1 »       -> 1
#:   « in Article 6, the following paragraphs are inserted: '1a. » -> 1a
#:
#: ⚠ C est une HEURISTIQUE, et elle le dit : un chapeau qui ne donne aucun
#: numero rend une portee VIDE, et une portee vide n autorise AUCUNE
#: conclusion. Elle ne remplace pas la lecture de l item par un juriste.
MOTIFS_DE_PORTEE: tuple[str, ...] = (
    r"Article\s+\d+[a-z]*\(([0-9]+[a-z]*)\)",
    r"\bparagraphs?\s+((?:[0-9]+[a-z]*)(?:\s*(?:,|and|to)\s*[0-9]+[a-z]*)*)",
    r"inserted:\s*[‘'\"]?\s*([0-9]+[a-z]*)\.",
)


def segments_de_l_item(texte: str) -> list[tuple[str, str]]:
    """Decouper un item en couples (chapeau, citation).

    Un item du JO alterne deux natures de texte, et elles ne se lisent pas de
    la meme facon :

    * le **chapeau** -- hors guillemets -- nomme la CIBLE : « paragraph 2 is
      replaced », « paragraph 5 is deleted » ;
    * la **citation** -- entre guillemets -- porte le texte NOUVEAU, ou les
      renvois a d autres paragraphes sont des CITATIONS, pas des cibles.

    🔴 POURQUOI SEGMENTER, et non couper une seule fois. Un item porte
    plusieurs sous-items `(a) (b) (c)`, chacun avec son chapeau. L item **9**
    de 2026/1744 en porte trois :

    | sous-item | chapeau | portee |
    |---|---|---|
    | (a) | `paragraph 1 is replaced by the following` | 1 |
    | (b) | `paragraph 5 is deleted` | **5** |
    | (c) | `paragraph 6 is replaced by the following` | **6** |

    Une coupe unique au premier guillemet n aurait vu que le `1`. Pire : la
    premiere version lisait un extrait **borne a 180 caracteres**, ou `(b)` et
    `(c)` n existent pas -- et la suppression du paragraphe 5, l amendement le
    plus lourd de cet article, etait INVISIBLE. Un champ d affichage lu comme
    un champ d analyse ne se signale pas : il repond.
    """
    morceaux = re.split(r"[‘“«]", texte)
    couples: list[tuple[str, str]] = []
    for rang, morceau in enumerate(morceaux):
        if rang == 0:
            couples.append((morceau, ""))
            continue
        citation, _, suite = morceau.partition("’")
        if not _:
            citation, _, suite = morceau.partition("”")
        if not _:
            citation, _, suite = morceau.partition("»")
        couples[-1] = (couples[-1][0], citation)
        couples.append((suite, ""))
    return couples


#: 🔴 Les paragraphes qu un CHAPEAU designe comme cible. Formes relevees
#: dans 2026/1744, et aucune n est devinee :
#:
#:   « in Article 11(1), the second subparagraph is replaced »   -> 1
#:   « in Article 17, paragraph 2 is replaced »                  -> 2
#:   « (a) paragraph 1 is replaced » / « (b) paragraph 5 is deleted » -> 1, 5
MOTIFS_DE_CHAPEAU: tuple[str, ...] = (
    r"Article\s+\d+[a-z]*\(([0-9]+[a-z]*)\)",
    r"\bparagraphs?\s+((?:[0-9]+[a-z]*)(?:\s*(?:,|and|to)\s*[0-9]+[a-z]*)*)",
)

#: 🔴 Une INSERTION est le seul cas ou le numero vit DANS les guillemets :
#: le paragraphe cree annonce son propre numero. Le chapeau de l item 8 dit
#: « the following paragraphs are inserted » sans en nommer aucun, et la
#: citation porte `1a.`, `1b.`, `1c.`. Lire la citation est alors legitime --
#: mais seulement les numeros qui OUVRENT un paragraphe, jamais ceux cites en
#: cours de phrase (« including paragraph 1 of this Article » n est pas insere).
MOTIF_INSERTION_CHAPEAU = r"following\s+paragraphs?\s+(?:is|are)\s+inserted"
MOTIF_PARAGRAPHE_OUVRANT = r"(?:^|\.\s+)([0-9]+[a-z]*)\.\s"


def _numeros(motif: str, ou: str) -> list[str]:
    """Les numeros qu un motif releve, dedupliques, dans l ordre de lecture."""
    trouves: list[str] = []
    for groupe in re.findall(motif, ou):
        for morceau in re.split(r"\s*(?:,|and|to)\s*", groupe):
            morceau = morceau.strip()
            if morceau and morceau not in trouves:
                trouves.append(morceau)
    return trouves


def portee_de_l_item(texte_complet: str) -> list[str]:
    """Les paragraphes qu un item touche, ou une liste VIDE si l item se taît.

    ⚠ C est une HEURISTIQUE, et elle le dit : un item qui ne donne aucun
    numero rend une portee VIDE, et une portee vide n autorise AUCUNE
    conclusion. Elle ne remplace pas la lecture de l item par un juriste.
    """
    portee: list[str] = []
    for chapeau, citation in segments_de_l_item(texte_complet):
        for motif in MOTIFS_DE_CHAPEAU:
            for numero in _numeros(motif, chapeau):
                if numero not in portee:
                    portee.append(numero)
        if re.search(MOTIF_INSERTION_CHAPEAU, chapeau):
            for numero in _numeros(MOTIF_PARAGRAPHE_OUVRANT, citation):
                if numero not in portee:
                    portee.append(numero)
    return portee


def annexe_de_l_exigence(exigence: dict[str, Any]) -> tuple[str, str] | None:
    """L annexe et le point qu une exigence localise, ou `None`.

    🔴 CE LOCALISATEUR EXISTAIT, et la collation ne le LISAIT pas. Les dix
    exigences d annexe IV etaient classees « portee indeterminee -- exigence
    sans paragraphe » parce que leur champ `paragraph` est vide. Mais huit
    d entre elles portent `annex: IV` et `point: N`, qui est la reference
    JURIDIQUEMENT exacte : une exigence d annexe n a pas de paragraphe
    d article, et lui en reclamer un est une erreur de categorie.

    Leur `article: 11` est une PROCURATION : l article 11(1) renvoie a
    l annexe IV, il ne la contient pas. Lire la procuration comme le
    localisateur faisait dependre dix exigences d un amendement -- l item 10 --
    qui ne touche pas l annexe.

    ⚠ Deux formes coexistent dans le referentiel, et une seule est structuree :

        annex: 'IV'   point: '3'            -> lisible      (huit exigences)
        paragraph: 'annexe IV §3'           -> en PROSE     (deux exigences)

    La seconde est normalisee par `normaliser_localisateurs_d_annexe`, et une
    epreuve interdit qu elle reapparaisse.
    """
    annexe = exigence.get("annex")
    point = exigence.get("point")
    if annexe and point:
        return (str(annexe), str(point))
    declare = exigence.get("paragraph")
    if declare is None:
        return None
    trouve = re.search(r"annexe?\s+([IVX]+)\s*(?:§|point)\s*([0-9]+[a-z()\s]*)",
                       str(declare), re.IGNORECASE)
    if trouve:
        return (trouve.group(1).upper(), trouve.group(2).strip())
    return None


def paragraphes_de_l_exigence(declare: Any) -> list[str]:
    """Les paragraphes qu une exigence cite, ou une liste VIDE.

    🔴 Huit des onze exigences de l article 11 portent `paragraph: null`. Une
    exigence sans localisateur de paragraphe NE PEUT PAS etre intersectee avec
    la portee d un amendement, et c est un defaut du referentiel -- pas une
    raison de la declarer hors portee.
    """
    if declare is None:
        return []
    texte = str(declare)
    if "annexe" in texte.lower() or "annex" in texte.lower():
        return []
    # ⚠ `re.findall` rend DEJA une liste : ni copie, ni `list()` superflu.
    return re.findall(r"[0-9]+[a-z]*", texte)


#: 🔴 L ELI du Journal officiel, seule source officielle. Il remplace le miroir.
ELI_ACTE_DE_BASE = "http://data.europa.eu/eli/reg/2024/1689/oj"
ELI_ACTE_MODIFICATIF = "http://data.europa.eu/eli/reg/2026/1744/oj"


class CollationRefusee(RuntimeError):
    """Une entrée que ce script refuse de traiter en silence."""


def _empreinte(octets: bytes) -> str:
    return hashlib.sha256(octets).hexdigest()


def _plat(fragment: str) -> str:
    """Le texte d un fragment XHTML, balises retirées et entités résolues."""
    sans_balises = re.sub(r"<[^>]+>", " ", fragment)
    return re.sub(r"\s+", " ", html.unescape(sans_balises)).strip()


def _texte_des_annexes(source: str) -> dict[str, str]:
    """Par numero romain, le fragment XHTML qui porte l annexe.

    🔴 MEME IDIOME que les articles, et pour la meme raison : les ancres
    `<div id="anx_IV">` sont celles du JO. Les treize annexes de l acte de base
    y sont, `anx_I` a `anx_XIII`.

    Pourquoi il en faut un. Dix exigences du referentiel vivent dans l annexe
    IV, et leur localisateur officiel etait construit comme `#art_11` -- parce
    que leur champ `article` dit « 11 ». L article 11(1) RENVOIE a l annexe IV ;
    il ne la contient pas. Un localisateur qui designe le renvoi au lieu du
    texte envoie le lecteur au mauvais endroit, et il le fait avec l autorite
    d une URI officielle.
    """
    ancres = [
        (trouve.start(), trouve.group(1))
        for trouve in re.finditer(r'<div[^>]*\sid="anx_([IVX]+)"', source)
    ]
    fragments: dict[str, str] = {}
    for rang, (debut, numero) in enumerate(ancres):
        fin = ancres[rang + 1][0] if rang + 1 < len(ancres) else len(source)
        fragments[numero] = source[debut:fin]
    return fragments


def _texte_des_articles(source: str) -> dict[str, str]:
    """Par numéro d article, le fragment XHTML qui le porte.

    🔴 Le découpage suit les ancres `<div id="art_N">` du JO, exactement comme
    `construire_corpus.py` : deux lecteurs du même texte ne doivent pas en
    avoir deux découpages.
    """
    ancres = [
        (trouve.start(), trouve.group(1))
        for trouve in re.finditer(r'<div[^>]*\sid="art_(\d+[a-z]*)"', source)
    ]
    fragments: dict[str, str] = {}
    for rang, (debut, numero) in enumerate(ancres):
        fin = ancres[rang + 1][0] if rang + 1 < len(ancres) else len(source)
        fragments[numero] = source[debut:fin]
    return fragments


def _revision(depot: Path) -> str:
    sortie = subprocess.run(
        ("git", "rev-parse", "HEAD"), cwd=depot, capture_output=True, text=True, check=False
    )
    return sortie.stdout.strip() or "(indeterminee)"


def construire(dossiers: Path) -> dict[str, Any]:
    chemin_ref = dossiers / CHEMIN_REFERENTIEL
    if not chemin_ref.is_file():
        message = (
            f"🔴 REFUS : référentiel introuvable — {chemin_ref}. Passer "
            "`--dossiers <chemin du dépôt neomundi-evidence-dossiers>`."
        )
        raise CollationRefusee(message)

    octets_ref = chemin_ref.read_bytes()
    referentiel = yaml.safe_load(octets_ref.decode("utf-8"))
    exigences = referentiel.get("requirements") or []
    if not exigences:
        message = "🔴 REFUS : le référentiel ne porte aucune exigence."
        raise CollationRefusee(message)

    inventaire = json.loads((CORPUS / "articles.json").read_text(encoding="utf-8"))
    sources = json.loads((CORPUS / "SOURCES.json").read_text(encoding="utf-8"))
    par_numero = {a["numero"]: a for a in inventaire["articles"]}

    # 🔴 Les octets officiels sont vérifiés AVANT d en extraire quoi que ce soit.
    fichiers: dict[str, dict[str, Any]] = {}
    for declaration in sources["sources"]:
        chemin = CORPUS / "sources" / declaration["fichier"]
        octets = chemin.read_bytes()
        calculee = _empreinte(octets)
        if calculee != declaration["sha256"]:
            message = (
                f"🔴 REFUS : {declaration['fichier']} diverge de SOURCES.json. "
                "Aucune collation sur des octets dont l empreinte ne concorde pas."
            )
            raise CollationRefusee(message)
        fichiers[declaration["role"]] = {
            "declaration": declaration,
            "texte": octets.decode("utf-8", "replace"),
        }

    articles_de_base = _texte_des_articles(fichiers["acte_de_base"]["texte"])
    annexes_de_base = _texte_des_annexes(fichiers["acte_de_base"]["texte"])

    # 🔴 Les annexes que 2026/1744 touche VRAIMENT, lues dans l inventaire.
    # Elles sont DEUX -- `I` et `VIII`, toutes deux en suppression partielle --
    # et l annexe IV n en fait pas partie. Elle n est que CITEE, dans les
    # textes remplacants des items 10 et 30. Une annexe citee n est pas une
    # annexe amendee, et c est exactement la confusion que la portee par
    # chapeau sert a eviter.
    annexes_touchees = {
        str(item["annexe_cible"])
        for item in inventaire.get("amendements", [])
        if item.get("annexe_cible")
    }

    # Par article visé, les items d amendement qui le touchent.
    # 🔴 LE TEXTE COMPLET, pris dans les OCTETS -- pas le champ `extrait`.
    # `articles.json` borne son extrait a 180 caracteres, et sa raison est
    # bonne : « recopier les 71 ko du corps d amendement ferait de cet
    # inventaire une seconde copie du JO ». C est un champ d AFFICHAGE. L avoir
    # lu comme un champ d ANALYSE a fausse la portee de **16 items sur 43** :
    #
    #   item  9 (art. 10) : `1`  ->  `1, 5, 6`   -- le paragraphe 5 est SUPPRIME
    #   item 22 (art. 57) : `1`  ->  `1, 3, 3a, 5, 9, 10, 14`
    #   item 34 (art. 77) : `-`  ->  `1, 1a, 1b`
    #
    # Un champ borne ne previent pas qu il est borne : il repond.
    textes_complets = {
        int(item["item"]): str(item["texte"])
        for item in _items_d_amendement(fichiers["acte_modificatif"]["texte"])
    }
    items_par_article: dict[str, list[dict[str, Any]]] = {}
    for item in inventaire.get("amendements", []):
        cible = item.get("article_cible")
        if cible:
            numero_item = int(item["item"])
            if numero_item not in textes_complets:
                message = (
                    f"🔴 REFUS : l item {numero_item} de l inventaire n a pas de "
                    "texte dans les octets archives. Une portee calculee sur un "
                    "item absent serait une portee inventee."
                )
                raise CollationRefusee(message)
            items_par_article.setdefault(str(cible), []).append(
                {
                    "item": numero_item,
                    "nature": item.get("nature"),
                    "extrait": item.get("extrait", ""),
                    "texte_complet": textes_complets[numero_item],
                }
            )

    lignes: list[dict[str, Any]] = []
    for exigence in exigences:
        numero = str(exigence["article"])
        connu = par_numero.get(numero)
        fragment = articles_de_base.get(numero)

        # 🔴 L INTERSECTION DE PORTEE, et elle change tout. Dire « article
        # modifie, donc exigence exposee » surestime grossierement : l item 11
        # de 2026/1744 touche le paragraphe 2 de l article 17, et l exigence de
        # cet article cite le paragraphe 1. Elle est HORS PORTEE.
        items = items_par_article.get(numero, [])
        portee: list[str] = []
        for item in items:
            for para in portee_de_l_item(item["texte_complet"]):
                if para not in portee:
                    portee.append(para)
        paras_exigence = paragraphes_de_l_exigence(exigence.get("paragraph"))
        recouvrement = sorted(set(portee) & set(paras_exigence))
        annexe = annexe_de_l_exigence(exigence)

        if connu is None:
            verdict = "article_absent_de_l_inventaire"
        elif connu["origine"] != "acte_de_base":
            verdict = "article_insere_par_l_amendement"
        elif fragment is None:
            verdict = "ancre_introuvable_dans_les_octets"
        elif not connu["modifie_par_2026_1744"]:
            verdict = "collationnee_sur_l_acte_de_base"
        elif annexe is not None and annexe[0] not in annexes_touchees:
            # 🔴 L exigence vit dans une ANNEXE que l acte modificatif ne
            # touche pas. C est un verdict DETERMINE, pas une indetermination :
            # l annexe IV est inchangee par 2026/1744, donc ces exigences se
            # collationnent sur l acte de base. Que l article qui la CITE soit
            # amende ne change pas le texte de l annexe.
            verdict = "annexe_non_amendee_collationnee_sur_l_acte_de_base"
        elif annexe is not None:
            verdict = "annexe_amendee_a_instruire"
        elif not paras_exigence:
            # 🔴 Une exigence sans localisateur de paragraphe ne peut PAS etre
            # intersectee. Ce n est pas « hors portee » : c est INDETERMINE, et
            # c est un defaut du referentiel.
            verdict = "portee_indeterminee_exigence_sans_paragraphe"
        elif not portee:
            verdict = "portee_indeterminee_item_sans_numero"
        elif recouvrement:
            verdict = "exposee_la_portee_recouvre_le_paragraphe"
        else:
            verdict = "hors_portee_l_amendement_touche_un_autre_paragraphe"

        ligne: dict[str, Any] = {
            "id": exigence["id"],
            "article": numero,
            "paragraph": exigence.get("paragraph"),
            "verdict": verdict,
            "checked_on_declare": exigence.get("checked_on"),
            "source_text_url_declaree": exigence.get("source_text_url"),
            # 🔴 Le localisateur OFFICIEL, qui remplace le miroir.
            # 🔴 Le localisateur OFFICIEL designe le texte qui PORTE l exigence,
            # pas l article qui le cite. Une exigence d annexe pointe l annexe.
            "localisateur_officiel": (
                f"{ELI_ACTE_DE_BASE}#anx_{annexe[0]}"
                if annexe is not None
                else f"{ELI_ACTE_DE_BASE}#art_{numero}"
                if connu and connu["origine"] == "acte_de_base"
                else f"{ELI_ACTE_MODIFICATIF}#art_{numero}"
            ),
            "localise_dans": (
                {"annexe": annexe[0], "point": annexe[1]}
                if annexe is not None
                else {"article": numero, "paragraphes": paras_exigence}
            ),
            "texte_de_l_annexe_sha256": (
                hashlib.sha256(
                    annexes_de_base[annexe[0]].encode("utf-8")
                ).hexdigest()
                if annexe is not None and annexe[0] in annexes_de_base
                else None
            ),
            "eli_id": connu["eli_id"] if connu else None,
            "intitule_officiel": connu["intitule_officiel"] if connu else None,
            "chapitre": connu["chapitre"] if connu else None,
            "article_modifie_par_2026_1744": bool(connu and connu["modifie_par_2026_1744"]),
            "texte_de_l_article_sha256": _empreinte(_plat(fragment).encode("utf-8"))
            if fragment
            else None,
            "texte_de_l_article_caracteres": len(_plat(fragment)) if fragment else None,
            "items_d_amendement_a_lire": [
                {"item": i["item"], "nature": i["nature"]} for i in items
            ],
            "portee_de_l_amendement": portee,
            "paragraphes_de_l_exigence": paras_exigence,
            "recouvrement": recouvrement,
        }
        lignes.append(ligne)

    from collections import Counter

    verdicts = Counter(ligne["verdict"] for ligne in lignes)
    exposees = [
        ligne["id"]
        for ligne in lignes
        if ligne["verdict"] == "exposee_la_portee_recouvre_le_paragraphe"
    ]
    indeterminees = [
        ligne["id"] for ligne in lignes if ligne["verdict"].startswith("portee_indeterminee")
    ]
    sur_article_amende = [
        ligne["id"] for ligne in lignes if ligne["article_modifie_par_2026_1744"]
    ]

    return {
        "document": "collation-des-exigences-sur-les-octets-officiels",
        "schema_version": 1,
        "corpus_id": "eu-ai-act",
        "corpus_version": "2026-07-27",
        "engendre_par": "scripts/collationner_exigences.py",
        "ce_que_ce_fichier_est": (
            "Un FAIT de localisation, par exigence : l article qu elle nomme existe-t-il "
            "dans les octets officiels archives, a quelle ancre, et quelle est l empreinte "
            "du texte de cet article. Derive et reproductible."
        ),
        "ce_que_ce_fichier_N_EST_PAS": [
            "🔴 Ce n est PAS une verification de la SUBSTANCE d une exigence. Que "
            "l exigence dise juste ce que l article dit reste un JUGEMENT.",
            "🔴 Ce n est PAS une relecture juridique. Celle-ci demeure une qualification "
            "distincte et NON ACQUISE.",
            "🔴 Ce n est PAS une consolidation. Aucun texte consolide n est archive, et ce "
            "script n en fabrique aucun.",
        ],
        "provenance": {
            "referentiel": {
                "depot": "neomundi-io/neomundi-evidence-dossiers",
                "chemin": CHEMIN_REFERENTIEL,
                "sha256": _empreinte(octets_ref),
                "revision": _revision(dossiers),
                "exigences": len(exigences),
            },
            "octets_officiels": [
                {
                    "role": role,
                    "fichier": bloc["declaration"]["fichier"],
                    "celex": bloc["declaration"]["celex"],
                    "sha256": bloc["declaration"]["sha256"],
                    "empreinte_verifiee": True,
                }
                for role, bloc in fichiers.items()
            ],
        },
        "decomptes": {
            "exigences": len(lignes),
            "articles_distincts": len({ligne["article"] for ligne in lignes}),
            "verdicts": dict(sorted(verdicts.items())),
            "exigences_sur_un_article_amende": len(sur_article_amende),
            "exigences_EXPOSEES_par_intersection_de_portee": len(exposees),
            "exigences_INDETERMINEES_faute_de_paragraphe": len(indeterminees),
            "miroirs_remplaces_par_un_localisateur_officiel": sum(
                1 for ligne in lignes if ligne["localisateur_officiel"]
            ),
        },
        "constats": [
            f"🔴 Les {len(lignes)} exigences portaient toutes un `source_text_url` vers un MIROIR "
            "non officiel. Ce fichier leur donne un localisateur ELI officiel.",
            "🔴 {a} exigence(s) portent sur un article MODIFIE par 2026/1744. Mais "
            "« article modifie » ne veut PAS dire « exigence exposee » : par "
            "intersection de la PORTEE de l item avec le PARAGRAPHE de l exigence, "
            "{e} seulement sont EXPOSEES, {h} sont HORS PORTEE, et {i} sont "
            "INDETERMINEES faute de paragraphe cite.".format(
                a=len(sur_article_amende),
                e=len(exposees),
                h=sum(1 for x in lignes if x["verdict"].startswith("hors_portee")),
                i=len(indeterminees),
            ),
            f"🔴 {len(indeterminees)} exigence(s) ne citent AUCUN paragraphe. Elles ne peuvent donc pas "
            "etre intersectees avec la portee d un amendement, et c est un defaut du "
            "REFERENTIEL -- pas une raison de les declarer hors portee.",
            "⚠ L extracteur de portee est SUR-INCLUSIF : il releve tout numero de "
            "paragraphe present dans l extrait. Un verdict HORS PORTEE est donc sur ; "
            "un verdict EXPOSEE peut etre un faux positif. C est l asymetrie voulue.",
            "⚠ Les octets officiels ont ete archives le {a}, alors que {n} exigence(s) "
            "portent `checked_on` ANTERIEUR. Leur verification initiale ne peut donc pas "
            "avoir porte sur cette source.".format(
                a=sources.get("archive_le", "2026-12-01"),
                n=sum(
                    1
                    for x in lignes
                    if str(x["checked_on_declare"])
                    < str(sources.get("archive_le", "2026-12-01"))
                ),
            ),
        ],
        "exigences": lignes,
    }


def main(argv: list[str] | None = None) -> int:
    analyseur = argparse.ArgumentParser(description=__doc__)
    analyseur.add_argument(
        "--dossiers",
        required=True,
        metavar="<chemin>",
        help="Racine du depot neomundi-evidence-dossiers, qui porte le referentiel.",
    )
    analyseur.add_argument("--verifier", action="store_true")
    arguments = analyseur.parse_args(argv)

    try:
        document = construire(Path(arguments.dossiers).resolve())
    except CollationRefusee as refus:
        print(f"{refus}")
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

    SORTIE.write_text(rendu, encoding="utf-8", newline="\n")
    d = document["decomptes"]
    print(f"ecrit : {SORTIE.relative_to(RACINE)} ({len(rendu)} caracteres)")
    print(f"  exigences            : {d['exigences']}")
    print(f"  articles distincts   : {d['articles_distincts']}")
    for verdict, n in d["verdicts"].items():
        print(f"    {verdict:<40} {n}")
    print(f"  sur un article amende         : {d['exigences_sur_un_article_amende']}")
    print(f"  EXPOSEES par intersection     : {d['exigences_EXPOSEES_par_intersection_de_portee']}")
    print(f"  INDETERMINEES sans paragraphe : {d['exigences_INDETERMINEES_faute_de_paragraphe']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
