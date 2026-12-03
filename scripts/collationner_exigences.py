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

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

RACINE = Path(__file__).resolve().parents[1]
CORPUS = RACINE / "corpus" / "eu-ai-act" / "2026-07-27"
SORTIE = CORPUS / "collation.json"
CHEMIN_REFERENTIEL = "referentials/eu-ai-act/2026-07-27/referential.yaml"

#: 🔴 Les paragraphes qu un item d amendement touche, lus dans son extrait.
#:
#: Quatre formes releveles dans 2026/1744, et aucune n est devinee :
#:
#:   « in Article 11(1), the second subparagraph is replaced »   -> 1
#:   « in Article 17, paragraph 2 is replaced »                  -> 2
#:   « Article 10 is amended as follows: (a) paragraph 1 »       -> 1
#:   « in Article 6, the following paragraphs are inserted: '1a. » -> 1a
#:
#: ⚠ C est une HEURISTIQUE, et elle le dit : un extrait qui ne donne aucun
#: numero rend une portee VIDE, et une portee vide n autorise AUCUNE conclusion.
#: Elle ne remplace pas la lecture de l item par un juriste.
MOTIFS_DE_PORTEE: tuple[str, ...] = (
    r"Article\s+\d+[a-z]*\(([0-9]+[a-z]*)\)",
    r"\bparagraphs?\s+((?:[0-9]+[a-z]*)(?:\s*(?:,|and|to)\s*[0-9]+[a-z]*)*)",
    r"inserted:\s*[‘'\"]?\s*([0-9]+[a-z]*)\.",
)


def portee_de_l_item(extrait: str) -> list[str]:
    """Les paragraphes qu un item touche, ou une liste VIDE si l extrait se taît."""
    trouves: list[str] = []
    for motif in MOTIFS_DE_PORTEE:
        for groupe in re.findall(motif, extrait):
            for morceau in re.split(r"\s*(?:,|and|to)\s*", groupe):
                morceau = morceau.strip()
                if morceau and morceau not in trouves:
                    trouves.append(morceau)
    return trouves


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

    # Par article visé, les items d amendement qui le touchent.
    items_par_article: dict[str, list[dict[str, Any]]] = {}
    for item in inventaire.get("amendements", []):
        cible = item.get("article_cible")
        if cible:
            items_par_article.setdefault(str(cible), []).append(
                {
                    "item": item.get("item"),
                    "nature": item.get("nature"),
                    "extrait": item.get("extrait", ""),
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
            for para in portee_de_l_item(item["extrait"]):
                if para not in portee:
                    portee.append(para)
        paras_exigence = paragraphes_de_l_exigence(exigence.get("paragraph"))
        recouvrement = sorted(set(portee) & set(paras_exigence))

        if connu is None:
            verdict = "article_absent_de_l_inventaire"
        elif connu["origine"] != "acte_de_base":
            verdict = "article_insere_par_l_amendement"
        elif fragment is None:
            verdict = "ancre_introuvable_dans_les_octets"
        elif not connu["modifie_par_2026_1744"]:
            verdict = "collationnee_sur_l_acte_de_base"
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
            "localisateur_officiel": (
                f"{ELI_ACTE_DE_BASE}#art_{numero}"
                if connu and connu["origine"] == "acte_de_base"
                else f"{ELI_ACTE_MODIFICATIF}#art_{numero}"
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
