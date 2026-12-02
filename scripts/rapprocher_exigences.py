"""Rapprocher les EXIGENCES et leur applicabilite -- operation humaine, declaree.

## 🔴 Ce que ce script extrait, et ce qu il n invente pas

Le referentiel de la couche 3 porte, pour chaque exigence atomique : son
article, son paragraphe, son point, son annexe le cas echeant, les **roles**
concernes, les **categories de systeme**, les **dates d applicabilite** par
categorie, les **verbes** de l obligation, et l **attendu documentaire**.

Ce script les **extrait** et les archive avec leur provenance. Il n ajoute
aucune condition, ne complete aucune date, et ne deduit aucun role.

⚠ C est une EXTRACTION, pas une analyse. Le contenu extrait reste
l interpretation de la couche 3 -- `status: proposed`, `legal_review:
not_reviewed` -- et le fichier produit le declare.

## Pourquoi une operation humaine

Le depot de la couche 3 est PRIVE et l organisation ne porte aucun secret
inter-depots : la CI de ce depot ne peut pas le joindre. L extraction se lance
depuis un poste qui a acces aux deux, et le fichier produit declare le commit
source et l empreinte du referentiel lu.

🔴 Il lit par `git show <ref>:<chemin>`, et non l arbre de travail : deux
sessions locales partagent un arbre sans verrou, et le depot voisin peut etre
sur une branche de chantier.

## Usage

    python scripts/rapprocher_exigences.py \\
        --source /chemin/vers/neomundi-evidence-dossiers \\
        --corpus corpus/eu-ai-act/2026-07-27

| code | sens |
|---|---|
| `0` | `exigences.json` ecrit |
| `1` | le referentiel ne se rapproche pas du corpus |
| `3` | source illisible -- **NON TESTE**, et ce n est pas un accord |
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

if hasattr(sys.stdout, "reconfigure"):
    # 🔴 COV-001 : la console Windows est en cp1252 et les emoji la font lever.
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

CHEMIN_REFERENTIEL = "referentials/eu-ai-act/2026-07-27/referential.yaml"

#: Borne des textes repris du referentiel. 🔴 Annoncee : l attendu documentaire
#: est utile a C04, mais recopier des paragraphes entiers ferait de ce fichier
#: une seconde copie du referentiel, qui divergerait de la premiere.
BORNE_TEXTE = 600


class RapprochementRefuse(Exception):
    """La source est illisible, ou elle ne se rapproche pas du corpus."""


def _git(depot: Path, *arguments: str) -> bytes | None:
    try:
        acheve = subprocess.run(
            ["git", "-C", str(depot), *arguments], capture_output=True, check=False
        )
    except OSError:
        return None
    return acheve.stdout if acheve.returncode == 0 else None


def rapprocher(source: Path, corpus: Path, ref: str) -> dict[str, Any]:
    """Les exigences et leur applicabilite, avec leur provenance."""
    octets = _git(source, "show", f"{ref}:{CHEMIN_REFERENTIEL}")
    if octets is None:
        msg = (
            f"{CHEMIN_REFERENTIEL} illisible a {ref} dans {source}. "
            "Ce n est PAS un accord : aucune applicabilite ne peut etre etablie."
        )
        raise RapprochementRefuse(msg)
    commit = _git(source, "rev-parse", ref)
    commit_resolu = commit.decode().strip() if commit else ref

    # 🔴 `yaml` est importe ICI, et non en tete de module. Ce depot n a AUCUNE
    # dependance d execution, a dessein : sans `pyyaml`, charger un referentiel
    # y est impossible et pas seulement interdit. Ce script est un outil
    # humain, hors du paquet.
    try:
        import yaml
    except ModuleNotFoundError as absent:  # pragma: no cover - outil humain
        msg = (
            "pyyaml est absent. Ce depot ne le declare PAS en dependance, a "
            "dessein. L installer pour cet outil seul : python -m pip install pyyaml"
        )
        raise RapprochementRefuse(msg) from absent

    referentiel = yaml.safe_load(octets.decode("utf-8"))
    vocabulaire = referentiel["vocabulary"]
    roles_fermes = [str(r) for r in vocabulaire["roles"]]
    categories_fermees = [str(c) for c in vocabulaire["system_categories"]]

    inventaire = json.loads((corpus / "articles.json").read_text(encoding="utf-8"))
    articles_du_corpus = {str(a["numero"]) for a in inventaire["articles"]}
    annexes_du_corpus = {str(a["numero"]) for a in inventaire["annexes"]}

    lignes: list[dict[str, Any]] = []
    for exigence in referentiel.get("requirements") or []:
        identifiant = str(exigence["id"])
        article = str(exigence.get("article") or "").strip()
        if article not in articles_du_corpus:
            msg = (
                f"{identifiant} cite l article {article!r}, absent du corpus "
                f"({len(articles_du_corpus)} articles). Le referentiel et le "
                "corpus ne decrivent pas le meme texte."
            )
            raise RapprochementRefuse(msg)

        annexe = exigence.get("annex")
        annexe = str(annexe).strip() if annexe else None
        if annexe and annexe not in annexes_du_corpus:
            msg = (
                f"{identifiant} cite l annexe {annexe!r}, absente du corpus "
                f"({sorted(annexes_du_corpus)})"
            )
            raise RapprochementRefuse(msg)

        roles = [str(r) for r in (exigence.get("roles") or [])]
        hors = [r for r in roles if r not in roles_fermes]
        if hors:
            msg = f"{identifiant} : roles hors du vocabulaire ferme -- {hors}"
            raise RapprochementRefuse(msg)

        categories = [str(c) for c in (exigence.get("system_categories") or [])]
        hors = [c for c in categories if c not in categories_fermees]
        if hors:
            msg = f"{identifiant} : categories hors du vocabulaire ferme -- {hors}"
            raise RapprochementRefuse(msg)

        # 🔴 `applicable_from` est un dictionnaire PAR CATEGORIE, ou une date
        # unique. Les deux formes existent dans le referentiel ; les
        # confondre ferait appliquer une date de l annexe III a un systeme de
        # l annexe I, dont l echeance est HUIT MOIS plus tard.
        brut_dates = exigence.get("applicable_from")
        if isinstance(brut_dates, dict):
            dates = {str(k): str(v) for k, v in brut_dates.items()}
        elif brut_dates:
            dates = {c: str(brut_dates) for c in categories}
        else:
            dates = {}

        # Une categorie declaree SANS date est une applicabilite indeterminee,
        # et elle doit se voir. Jamais comblee par une date voisine.
        sans_date = sorted(c for c in categories if c not in dates)

        lignes.append(
            {
                "exigence": identifiant,
                "article": article,
                "paragraphe": (
                    str(exigence["paragraph"]) if exigence.get("paragraph") else None
                ),
                "point": str(exigence["point"]) if exigence.get("point") else None,
                "annexe": annexe,
                "intitule": str(exigence.get("title_fr") or "")[:BORNE_TEXTE],
                "roles": sorted(roles),
                "categories": sorted(categories),
                "applicable_depuis": dict(sorted(dates.items())),
                "categories_sans_date": sans_date,
                "verbes": [str(v) for v in (exigence.get("verbs") or [])],
                # 🔴 LE BESOIN DE PREUVE. C est l entree de C04 : ce que
                # l exigence attend comme element documentaire.
                "besoin_de_preuve": re.sub(
                    r"\s+", " ", str(exigence.get("expected_evidence") or "")
                ).strip()[:BORNE_TEXTE],
                "source_texte": str(exigence.get("source_text_url") or ""),
                "relu_le": str(exigence.get("checked_on") or ""),
            }
        )

    identifiants = [x["exigence"] for x in lignes]
    doublons = sorted({i for i in identifiants if identifiants.count(i) > 1})
    if doublons:
        msg = f"exigences en double dans le referentiel -- {doublons}"
        raise RapprochementRefuse(msg)

    muettes = [x["exigence"] for x in lignes if not x["besoin_de_preuve"]]
    if muettes:
        msg = (
            f"exigences sans attendu documentaire -- {muettes}. C04 ne peut pas "
            "evaluer une couverture d un besoin qui n est pas enonce."
        )
        raise RapprochementRefuse(msg)

    return {
        "document": "exigences-et-applicabilite",
        "schema_version": 1,
        "corpus_id": str(inventaire["corpus_id"]),
        "corpus_version": str(inventaire["corpus_version"]),
        "ce_que_ce_fichier_est": (
            "Les exigences atomiques du referentiel de la couche 3, avec leur "
            "applicabilite -- roles, categories de systeme, dates par categorie "
            "-- et leur BESOIN DE PREUVE. C est une EXTRACTION declaree, pas une "
            "analyse : le contenu reste l interpretation de la couche 3."
        ),
        "vocabulaire_ferme": {
            "roles": roles_fermes,
            "categories": categories_fermees,
        },
        "dates_d_application_du_referentiel": {
            str(k): str(v)
            for k, v in (referentiel.get("application_dates") or {}).items()
        },
        "provenance": {
            "depot": "neomundi-io/neomundi-evidence-dossiers",
            "visibilite": "prive",
            "ref": ref,
            "commit": commit_resolu,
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
            "exigences": len(lignes),
            "articles_distincts": len({x["article"] for x in lignes}),
            "exigences_tirees_d_une_annexe": sum(1 for x in lignes if x["annexe"]),
            "annexes_distinctes": len({x["annexe"] for x in lignes if x["annexe"]}),
            "exigences_sans_date_pour_une_categorie": sum(
                1 for x in lignes if x["categories_sans_date"]
            ),
        },
        "exigences": lignes,
        "limites": [
            "🔴 `status: proposed` et aucune relecture juridique. Les roles, les "
            "categories et les dates sont l interpretation de la couche 3, et "
            "elles ENGAGENT quand elles sont publiees -- pas avant.",
            "🔴 Les dates sont celles du referentiel, lui-meme etabli sur un "
            "MIROIR non officiel pour les textes d article. Le corpus, lui, est "
            "collationne sur le Journal officiel ; les deux ne sont pas au meme "
            "niveau de preuve.",
            "⚠ Une categorie declaree SANS date rend une applicabilite "
            "INDETERMINEE. Elle est nommee dans `categories_sans_date` et jamais "
            "comblee par une date voisine : l annexe I echoit HUIT MOIS apres "
            "l annexe III.",
            "⚠ Aucune CONDITION d applicabilite autre que role, categorie et "
            "date n est portee ici, parce que le referentiel n en porte pas. "
            "L article 6 de 2026/1744 a pourtant introduit des conditions de "
            "qualification (composant de securite, aspects non lies a la "
            "securite) et l article 17 une proportionnalite a la TAILLE du "
            "fournisseur. Ces dimensions manquent, et leur absence est une "
            "LACUNE du referentiel, pas une absence de condition.",
            "⚠ Les trente exigences couvrent dix-sept articles sur cent "
            "dix-neuf. Le denominateur d applicabilite est donc celui de "
            "l INTERPRETATION faite, pas celui du reglement.",
        ],
    }


def main(argv: list[str] | None = None) -> int:
    analyseur = argparse.ArgumentParser(description="Rapprocher les exigences")
    analyseur.add_argument("--source", type=Path, required=True)
    analyseur.add_argument("--corpus", type=Path, required=True)
    analyseur.add_argument("--ref", default="origin/main")
    arguments = analyseur.parse_args(argv)

    try:
        charge = rapprocher(arguments.source, arguments.corpus, arguments.ref)
    except RapprochementRefuse as refus:
        message = str(refus)
        print(f"[REFUS] {message}")
        return 3 if "illisible" in message else 1

    cible = arguments.corpus / "exigences.json"
    octets = (
        json.dumps(charge, ensure_ascii=False, indent=2, sort_keys=False) + "\n"
    ).encode("utf-8")
    cible.write_bytes(octets)

    print(f"[ECRIT] {cible} -- {len(octets)} octets")
    print(
        f"  referentiel lu a {charge['provenance']['commit'][:12]}, "
        f"sha256 {charge['provenance']['sha256'][:16]}, "
        f"status {charge['provenance']['status_du_referentiel']}"
    )
    for cle, valeur in charge["decomptes"].items():
        print(f"  {cle:46} {valeur}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
