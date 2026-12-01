"""Reconcilier la copie du contrat L3 avec sa source -- operation HUMAINE.

## 🔴 Pourquoi ce script existe, et pourquoi il n est PAS dans la CI

`contrat-l3/` porte une COPIE a l octet d artefacts de
`neomundi-io/neomundi-evidence-dossiers`. Le depot source est PRIVE, et
l organisation ne porte aucun secret inter-depots (verifie le 2026-12-01) : la
CI de ce depot ne peut donc pas joindre la source.

La CI verifie ce qu elle PEUT verifier -- que la copie est intacte. Elle ne
peut pas verifier que la source n a pas bouge. Ce script comble l ecart, et il
se lance depuis un poste qui a acces aux deux depots.

🔴 Il ne modifie RIEN. Il compare et il rapporte. Mettre a jour une copie est
une decision : la nouvelle version du schema peut avoir change le domaine
ferme, et c est precisement le genre de changement qui doit etre vu par
quelqu un.

## Usage

    python scripts/reconcilier_contrat_l3.py --source /chemin/vers/neomundi-evidence-dossiers

Codes de sortie, et ils se distinguent a dessein :

| code | sens |
|---|---|
| `0` | la copie est a jour -- octets identiques a la source |
| `1` | la source a CHANGE -- la copie est en retard, decision requise |
| `2` | la copie est ALTEREE par rapport a sa propre provenance |
| `3` | la comparaison n a pas pu avoir lieu -- source introuvable, et c est NON TESTE, pas un accord |
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
CONTRAT = RACINE / "contrat-l3"

# 🔴 COV-001, mesure le 2026-12-01 sur le poste de travail. La console Windows
# est en `cp1252`, et le premier message porteur d un emoji a fait PLANTER le
# script par `UnicodeEncodeError` -- en plein milieu du seul cas qui compte,
# celui ou la source a change. Le defaut etait invisible sous Linux, donc
# invisible en CI : seul un lancement sur le poste l a montre.
#
# Et le repli importe : `errors="replace"` et non `"ignore"`. Un caractere
# remplace par `?` se voit ; un caractere SILENCIEUSEMENT supprime laisserait
# lire une phrase amputee comme une phrase entiere.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")


def _empreinte(octets: bytes) -> str:
    return hashlib.sha256(octets).hexdigest()


def _octets_a_la_source(depot: Path, commit: str, chemin: str) -> bytes | None:
    """Lire un fichier au commit demande, sans toucher a l arbre de travail.

    🔴 `git show` et non une lecture de fichier : l arbre de travail du depot
    source peut etre sur une branche de chantier, et deux sessions locales
    partagent un arbre sans verrou. Lire l arbre comparerait a autre chose que
    ce que le commit porte.
    """
    try:
        acheve = subprocess.run(
            ["git", "-C", str(depot), "show", f"{commit}:{chemin}"],
            capture_output=True,
            check=False,
        )
    except (OSError, FileNotFoundError):
        return None
    return acheve.stdout if acheve.returncode == 0 else None


def main(argv: list[str] | None = None) -> int:
    analyseur = argparse.ArgumentParser(description=__doc__)
    analyseur.add_argument(
        "--source",
        type=Path,
        required=True,
        help="chemin local du clone de neomundi-evidence-dossiers",
    )
    analyseur.add_argument(
        "--ref",
        default=None,
        help="ref a comparer (defaut : le commit declare dans PROVENANCE.json)",
    )
    arguments = analyseur.parse_args(argv)

    provenance = json.loads((CONTRAT / "PROVENANCE.json").read_text(encoding="utf-8"))
    commit_declare = str(provenance["source"]["commit"])
    ref = arguments.ref or commit_declare

    code = 0
    for artefact in provenance["artefacts"]:
        local = CONTRAT / str(artefact["chemin"])
        octets_locaux = local.read_bytes()
        empreinte_locale = _empreinte(octets_locaux)

        # 1. La copie est-elle fidele a sa PROPRE provenance ?
        if empreinte_locale != str(artefact["sha256"]):
            print(
                f"[ALTEREE] {artefact['chemin']} -- declaree "
                f"{artefact['sha256']}, obtenue {empreinte_locale}"
            )
            code = max(code, 2)
            continue

        # 2. La source a-t-elle bouge ?
        octets_source = _octets_a_la_source(
            arguments.source, ref, str(artefact["chemin_source"])
        )
        if octets_source is None:
            print(
                f"[NON TESTE] {artefact['chemin']} -- {artefact['chemin_source']} "
                f"illisible a {ref} dans {arguments.source}. Ce n est PAS un accord."
            )
            code = max(code, 3)
            continue

        empreinte_source = _empreinte(octets_source)
        if empreinte_source != empreinte_locale:
            print(
                f"[EN RETARD] {artefact['chemin']} -- source a {ref} : "
                f"{empreinte_source}, copie : {empreinte_locale}. "
                "🔴 Verifier si le DOMAINE FERME a change avant de recopier."
            )
            code = max(code, 1)
        else:
            print(f"[A JOUR] {artefact['chemin']} -- {empreinte_locale}")

    if arguments.ref and arguments.ref != commit_declare:
        print(
            f"⚠ Comparaison conduite sur {ref}, alors que la provenance declare "
            f"{commit_declare}."
        )
    return code


if __name__ == "__main__":
    sys.exit(main())
