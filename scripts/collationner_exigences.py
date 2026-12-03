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
                {"item": item.get("item"), "nature": item.get("nature")}
            )

    lignes: list[dict[str, Any]] = []
    for exigence in exigences:
        numero = str(exigence["article"])
        connu = par_numero.get(numero)
        fragment = articles_de_base.get(numero)

        if connu is None:
            verdict = "article_absent_de_l_inventaire"
        elif connu["origine"] != "acte_de_base":
            verdict = "article_insere_par_l_amendement"
        elif fragment is None:
            verdict = "ancre_introuvable_dans_les_octets"
        elif connu["modifie_par_2026_1744"]:
            verdict = "recollation_requise_acte_modifie"
        else:
            verdict = "collationnee_sur_l_acte_de_base"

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
            "items_d_amendement_a_lire": items_par_article.get(numero, []),
        }
        lignes.append(ligne)

    from collections import Counter

    verdicts = Counter(ligne["verdict"] for ligne in lignes)
    exposees = [
        ligne["id"]
        for ligne in lignes
        if ligne["verdict"] == "recollation_requise_acte_modifie"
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
            "exigences_sur_un_article_amende": len(exposees),
            "miroirs_remplaces_par_un_localisateur_officiel": sum(
                1 for ligne in lignes if ligne["localisateur_officiel"]
            ),
        },
        "constats": [
            f"🔴 Les {len(lignes)} exigences portaient toutes un `source_text_url` vers un MIROIR non "
            "officiel. Ce fichier leur donne un localisateur ELI officiel.",
            f"🔴 {len(exposees)} exigence(s) sur {len(lignes)} portent sur un article MODIFIE par 2026/1744. Pour "
            "celles-la, l acte de base n est PAS le texte applicable, et les items "
            "d amendement a lire sont nommes ligne par ligne.",
            "⚠ Les octets officiels ont ete archives le {a}, alors que {n} exigence(s) "
            "portent `checked_on` ANTERIEUR. Leur verification initiale ne peut donc pas "
            "avoir porte sur cette source.".format(
                a=sources.get("archive_le", "2026-12-01"),
                n=sum(
                    1
                    for ligne in lignes
                    if str(ligne["checked_on_declare"])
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
    print(f"  sur un article amende : {d['exigences_sur_un_article_amende']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
