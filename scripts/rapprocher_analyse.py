"""Rapprocher l etat d ANALYSE par article -- operation humaine, et declaree.

## 🔴 Pourquoi ce fichier n est pas engendre par la CI

`articles.json` est **derive des octets du Journal officiel** : deux executions
rendent le meme fichier, et la CI l exige. `analyse.json`, lui, porte **notre
jugement** -- quels articles nous avons examines, et jusqu ou. Ce n est pas un
fait du texte, c est un etat de notre travail.

Les deux ne peuvent pas vivre dans le meme fichier. Inscrire notre avancement
dans un artefact reproductible le rendrait **indiscutable**, alors qu il est
precisement discutable.

## Ce que ce script lit, et ou

Le referentiel d exigences de la **couche 3**, dans son depot prive. Il en
derive, par article du corpus, s il porte au moins une exigence atomique
extraite et sourcee.

🔴 Il lit par `git show <ref>:<chemin>`, et non l arbre de travail. Deux
sessions locales partagent un arbre sans verrou, et le depot voisin peut etre
sur une branche de chantier : lire l arbre rapprocherait d autre chose que ce
que le commit porte.

## Usage

    python scripts/rapprocher_analyse.py \\
        --source /chemin/vers/neomundi-evidence-dossiers \\
        --corpus corpus/eu-ai-act/2026-07-27

Codes de sortie :

| code | sens |
|---|---|
| `0` | `analyse.json` ecrit |
| `1` | le referentiel ne se rapproche pas du corpus -- un article cite est inconnu |
| `3` | source illisible -- **NON TESTE**, et ce n est pas un accord |

⚠ **Ce script n est jamais lance par la CI** : elle ne peut pas joindre le
depot prive. Elle verifie ce qu elle peut -- que `analyse.json` couvre tous les
articles du corpus et que ses decomptes se reconstituent.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

if hasattr(sys.stdout, "reconfigure"):
    # 🔴 COV-001 : la console Windows est en cp1252 et les emoji la font lever.
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

#: Chemin du referentiel d exigences dans le depot de la couche 3.
CHEMIN_REFERENTIEL = "referentials/eu-ai-act/2026-07-27/referential.yaml"

#: 🔴 Domaine FERME des etats d analyse, et il n en porte que DEUX.
#:
#: La tentation etait d en declarer quatre -- en ajoutant « examine et sans
#: obligation d operateur » et « examine et hors perimetre NeoMundi ». Ils
#: n ont pas ete declares, parce qu AUCUN article n est dans ces etats
#: aujourd hui : un vocabulaire qui prevoit des etats vides laisse croire que le
#: travail est partiellement fait. Ces qualifications appartiennent au lot C03,
#: et le domaine recevra sa version suivante quand elles existeront.
ETATS: tuple[str, ...] = (
    "exigences_extraites",
    "non_analyse",
)


class RapprochementRefuse(Exception):
    """La source est illisible, ou elle ne se rapproche pas du corpus."""


def _octets_a_la_source(depot: Path, ref: str, chemin: str) -> bytes | None:
    try:
        acheve = subprocess.run(
            ["git", "-C", str(depot), "show", f"{ref}:{chemin}"],
            capture_output=True,
            check=False,
        )
    except OSError:
        return None
    return acheve.stdout if acheve.returncode == 0 else None


def _commit_de_la_source(depot: Path, ref: str) -> str | None:
    try:
        acheve = subprocess.run(
            ["git", "-C", str(depot), "rev-parse", ref],
            capture_output=True,
            check=False,
            text=True,
        )
    except OSError:
        return None
    return acheve.stdout.strip() if acheve.returncode == 0 else None


def _articles_des_exigences(referentiel: dict[str, Any]) -> dict[str, list[str]]:
    """Par numero d article, les identifiants d exigence qui s y rattachent.

    ⚠ Une exigence declare son article sous `article`. Les exigences tirees
    d une ANNEXE le declarent aussi -- `AIA-ANNEXIV-3` porte `article: "11"`,
    parce que c est l article 11 qui renvoie a l annexe IV. Le rapprochement
    suit cette declaration : inventer un rattachement a l annexe ici
    contredirait le referentiel, qui est la source.
    """
    par_article: dict[str, list[str]] = {}
    for exigence in referentiel.get("requirements") or []:
        numero = str(exigence.get("article") or "").strip()
        identifiant = str(exigence.get("id") or "").strip()
        if not numero or not identifiant:
            msg = f"exigence sans article ou sans identifiant : {exigence!r:.120}"
            raise RapprochementRefuse(msg)
        par_article.setdefault(numero, []).append(identifiant)
    for identifiants in par_article.values():
        identifiants.sort()
    return par_article


def rapprocher(source: Path, corpus: Path, ref: str) -> dict[str, Any]:
    """L etat d analyse par article, et sa provenance."""
    inventaire = json.loads((corpus / "articles.json").read_text(encoding="utf-8"))
    numeros = [str(a["numero"]) for a in inventaire["articles"]]

    octets = _octets_a_la_source(source, ref, CHEMIN_REFERENTIEL)
    if octets is None:
        msg = (
            f"{CHEMIN_REFERENTIEL} illisible a {ref} dans {source}. "
            "Ce n est PAS un accord : aucun etat d analyse ne peut etre etabli."
        )
        raise RapprochementRefuse(msg)

    commit = _commit_de_la_source(source, ref) or ref

    # 🔴 `yaml` est importe ICI, et non en tete de module. Ce depot n a AUCUNE
    # dependance d execution, a dessein : sans `pyyaml`, charger un referentiel
    # y est impossible et pas seulement interdit. Ce script est un outil
    # humain, hors du paquet ; l import local garde la propriete du paquet
    # intacte tout en laissant l outil faire son travail.
    try:
        import yaml
    except ModuleNotFoundError as absent:  # pragma: no cover - outil humain
        msg = (
            "pyyaml est absent. Ce depot ne le declare PAS en dependance, a "
            "dessein. L installer pour cet outil seul : python -m pip install pyyaml"
        )
        raise RapprochementRefuse(msg) from absent

    referentiel = yaml.safe_load(octets.decode("utf-8"))
    par_article = _articles_des_exigences(referentiel)

    # Rapprochement : tout article cite par une exigence doit exister dans le
    # corpus. Sinon le referentiel et le corpus parlent de deux textes.
    inconnus = sorted(set(par_article) - set(numeros), key=lambda s: (len(s), s))
    if inconnus:
        msg = (
            f"le referentiel cite des articles absents du corpus : {inconnus}. "
            "Le referentiel et le corpus ne decrivent pas le meme texte."
        )
        raise RapprochementRefuse(msg)

    lignes: list[dict[str, Any]] = []
    for article in inventaire["articles"]:
        numero = str(article["numero"])
        identifiants = par_article.get(numero, [])
        lignes.append(
            {
                "numero": numero,
                "etat_analyse": "exigences_extraites" if identifiants else "non_analyse",
                "exigences": identifiants,
                # 🔴 Le statut de relecture voyage avec la ligne. Sans lui, une
                # exigence « hypothese technique » et une exigence relue par un
                # juriste se liraient a l identique.
                "revue_juridique": "not_reviewed",
            }
        )

    avec = [x for x in lignes if x["etat_analyse"] == "exigences_extraites"]
    exigences_totales = sum(len(x["exigences"]) for x in lignes)

    return {
        "document": "etat-d-analyse-du-corpus",
        "schema_version": 1,
        "corpus_id": str(inventaire["corpus_id"]),
        "corpus_version": str(inventaire["corpus_version"]),
        "ce_que_ce_fichier_est": (
            "NOTRE jugement : quels articles du corpus portent au moins une "
            "exigence atomique extraite et sourcee. Ce n est PAS un fait du "
            "texte, et il ne vit donc pas dans articles.json, qui est "
            "reproductible depuis les octets du Journal officiel."
        ),
        "etats_declares": {
            "exigences_extraites": (
                "au moins une exigence atomique extraite et sourcee au "
                "paragraphe dans le referentiel de la couche 3"
            ),
            "non_analyse": "pas encore examine",
        },
        "provenance": {
            "depot": "neomundi-io/neomundi-evidence-dossiers",
            "visibilite": "prive",
            "ref": ref,
            "commit": commit,
            "chemin": CHEMIN_REFERENTIEL,
            "octets": len(octets),
            "sha256": hashlib.sha256(octets).hexdigest(),
            "referential_version": str(referentiel.get("referential_version")),
            # 🔴 `D-EVP-2`. La version date le TEXTE et ne bouge pas quand le
            # contenu bouge : sans cette revision, deux artefacts du meme
            # repertoire ont porte 30 et 41 exigences sous une etiquette
            # unique, et les deux denominateurs etaient plausibles. C est
            # `EVIDENCE-PRODUIT-01` et `-02`.
            "referential_content_revision": str(
                referentiel.get("referential_content_revision")
            ),
            "status_du_referentiel": str(referentiel.get("status")),
        },
        "decomptes": {
            "articles_du_corpus": len(lignes),
            "articles_avec_exigences_extraites": len(avec),
            "articles_non_analyses": len(lignes) - len(avec),
            "exigences_atomiques": exigences_totales,
        },
        "articles": lignes,
        "limites": [
            "🔴 `exigences_extraites` ne signifie PAS que l article est "
            "entierement analyse. Il signifie qu au moins une exigence en a ete "
            "tiree. Un article peut porter dix obligations dont une seule est "
            "decomposee, et cette ligne le dirait quand meme.",
            "🔴 `revue_juridique: not_reviewed` sur TOUTES les lignes. Aucune "
            "interpretation n a ete relue par un juriste, et le referentiel "
            "lui-meme porte `status: proposed`.",
            "🔴 Un article `non_analyse` n est PAS un article hors perimetre. "
            "La qualification « examine, et sans contribution possible » "
            "appartient au lot C03, et le domaine d etats n en porte aucun "
            "aujourd hui -- un vocabulaire qui prevoit des etats vides laisse "
            "croire que le travail est partiellement fait.",
            "⚠ Les exigences tirees d une annexe sont rattachees a l article "
            "qui y renvoie, parce que c est ce que le referentiel declare. "
            "L axe d exhaustivite compte donc des ARTICLES, et un decompte "
            "d annexes analysees serait un troisieme denominateur, non calcule "
            "ici.",
        ],
    }


def main(argv: list[str] | None = None) -> int:
    analyseur = argparse.ArgumentParser(description="Rapprocher l etat d analyse")
    analyseur.add_argument("--source", type=Path, required=True)
    analyseur.add_argument("--corpus", type=Path, required=True)
    analyseur.add_argument("--ref", default="origin/main")
    arguments = analyseur.parse_args(argv)

    try:
        etat = rapprocher(arguments.source, arguments.corpus, arguments.ref)
    except RapprochementRefuse as refus:
        message = str(refus)
        print(f"[REFUS] {message}")
        return 1 if "absents du corpus" in message else 3

    cible = arguments.corpus / "analyse.json"
    octets = (
        json.dumps(etat, ensure_ascii=False, indent=2, sort_keys=False) + "\n"
    ).encode("utf-8")
    cible.write_bytes(octets)

    print(f"[ECRIT] {cible} -- {len(octets)} octets")
    print(f"  referentiel lu a {etat['provenance']['commit'][:12]}, "
          f"sha256 {etat['provenance']['sha256'][:16]}")
    for cle, valeur in etat["decomptes"].items():
        print(f"  {cle:40} {valeur}")
    # 🔴 Le taux n est PAS imprime ici. Il se calcule dans le moteur, avec son
    # numerateur et son denominateur visibles ; un pourcentage sorti d un outil
    # d ecriture serait recopie sans ses deux termes.
    return 0


if __name__ == "__main__":
    sys.exit(main())
