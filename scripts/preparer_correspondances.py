"""Preparer le squelette des correspondances exigence ↔ capacite.

## 🔴 Preparer n est pas presumer

Ce script cree **la structure** du rapprochement, et **rien d autre** : une
ligne par exigence, toutes a l etat `non_evalue`, avec zero capacite candidate.

Il n attribue aucune capacite a aucune exigence. Proposer un candidat serait
deja une interpretation, et l interpretation du rapprochement est le lot `C03`.

## Pourquoi un squelette separe, et pourquoi il ne se REGENERE pas

`articles.json` et `dispositions.json` sont engendres et la CI exige leur
identite a l octet : ce sont des derives d octets officiels. Les
correspondances, elles, seront **remplies a la main** par `C03`. Les
regenerer effacerait ce travail.

🔴 Ce script REFUSE donc d ecraser un fichier existant. Il cree, ou il refuse.

## Integrite referentielle, et c est la porte du lot

Le chargeur -- pas ce script -- exige que :

1. toute exigence citee existe dans l etat d analyse de la couche 3 ;
2. toute capacite citee existe dans le registre `C02` **et y soit
   comptabilisee** -- une capacite sans temoin ne peut pas porter une
   correspondance ;
3. aucune ligne ne porte de niveau de couverture. Les cinq niveaux
   appartiennent a la couche 3, qui les calcule sur des observations ; les
   ecrire ici serait trancher la couverture sans l avoir instruite.

## Usage

    python scripts/preparer_correspondances.py \\
        --corpus corpus/eu-ai-act/2026-07-27 \\
        --sortie correspondances/eu-ai-act/2026-07-27/v0
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

if hasattr(sys.stdout, "reconfigure"):
    # 🔴 COV-001 : la console Windows est en cp1252 et les emoji la font lever.
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")


class PreparationRefusee(Exception):
    """La sortie existe deja, ou l entree manque."""


def preparer(corpus: Path) -> dict[str, Any]:
    etat = json.loads((corpus / "analyse.json").read_text(encoding="utf-8"))

    lignes: list[dict[str, Any]] = []
    for article in etat["articles"]:
        for exigence in article.get("exigences") or []:
            lignes.append(
                {
                    "exigence": str(exigence),
                    "article": str(article["numero"]),
                    # 🔴 VIDE, et c est le point. Proposer un candidat serait
                    # deja une interpretation.
                    "capacites_candidates": [],
                    "etat": "non_evalue",
                    "pourquoi_non_evalue": (
                        "le rapprochement exigence ↔ capacite n a pas ete "
                        "instruit : c est le lot C03, et il exige une relecture "
                        "juridique de l exigence avant toute allegation"
                    ),
                }
            )

    return {
        "document": "squelette-des-correspondances",
        "schema_version": 1,
        "corpus_id": str(etat["corpus_id"]),
        "corpus_version": str(etat["corpus_version"]),
        "correspondances_version": "v0",
        "ce_que_ce_fichier_est": (
            "La STRUCTURE du rapprochement exigence ↔ capacite, et rien d autre. "
            "Toutes les lignes sont `non_evalue` et aucune ne porte de capacite "
            "candidate : preparer n est pas presumer."
        ),
        "etats_declares": {
            "non_evalue": (
                "le rapprochement n a pas ete instruit. 🔴 C est le SEUL etat "
                "declare a ce jour : un vocabulaire qui prevoirait des etats "
                "vides -- « couvert », « partiellement couvert » -- laisserait "
                "croire que le travail est commence."
            )
        },
        "ce_que_ce_fichier_NE_porte_PAS": [
            "🔴 Aucun niveau de couverture. Les cinq niveaux "
            "(`documented_by_measurement`, `partially_documented`, "
            "`evidence_missing`, `not_covered`, `not_assessable`) appartiennent a "
            "la couche 3, qui les calcule sur des OBSERVATIONS. Les ecrire ici "
            "serait trancher la couverture sans l avoir instruite, et le chargeur "
            "les refuse.",
            "🔴 Aucun verdict de conformite, et il n en existe pas de niveau.",
            "⚠ Aucune exigence des 102 articles non interpretes. Ce squelette ne "
            "porte que les trente exigences deja tirees : son denominateur est "
            "celui de l INTERPRETATION faite, pas celui du reglement.",
        ],
        "decomptes": {
            "lignes": len(lignes),
            "etats": {"non_evalue": len(lignes)},
            "capacites_candidates_citees": 0,
        },
        "correspondances": lignes,
    }


def main(argv: list[str] | None = None) -> int:
    analyseur = argparse.ArgumentParser(description="Preparer les correspondances")
    analyseur.add_argument("--corpus", type=Path, required=True)
    analyseur.add_argument("--sortie", type=Path, required=True)
    arguments = analyseur.parse_args(argv)

    cible = arguments.sortie / "correspondances.json"
    if cible.exists():
        # 🔴 Creer ou refuser. Ce fichier sera rempli a la main par C03, et le
        # regenerer effacerait ce travail.
        print(
            f"[REFUS] {cible} existe deja. Ce fichier se remplit a la main : "
            "le regenerer effacerait le travail de C03."
        )
        return 1

    squelette = preparer(arguments.corpus)
    arguments.sortie.mkdir(parents=True, exist_ok=True)
    cible.write_bytes(
        (
            json.dumps(squelette, ensure_ascii=False, indent=2, sort_keys=False) + "\n"
        ).encode("utf-8")
    )
    print(f"[ECRIT] {cible}")
    for cle, valeur in squelette["decomptes"].items():
        print(f"  {cle:34} {valeur}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
