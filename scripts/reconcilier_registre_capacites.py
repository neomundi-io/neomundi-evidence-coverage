"""Reconcilier la copie du registre canonique avec sa source -- operation HUMAINE.

## 🔴 Pourquoi ce script existe, et pourquoi il n est PAS dans la CI

`registre-capacites/` porte une COPIE a l octet du registre canonique de
`neomundi-io/neomundi-capability-registry`. Le depot source est PRIVE, et
l organisation ne porte aucun secret inter-depots : la CI de ce depot ne peut
pas le joindre.

La CI verifie ce qu elle PEUT verifier -- que la copie est intacte. Elle ne peut
pas verifier que la source n a pas bouge. Ce script comble l ecart, et il se
lance depuis un poste qui a acces aux deux depots.

🔴 Il ne modifie RIEN. Il compare et il rapporte. Mettre a jour une copie est
une decision : le registre peut avoir gagne une capacite, perdu un temoin, ou
basculer une capacite en `sans_temoin` -- et ce dernier cas INVALIDE toute
correspondance qui s y appuyait.

## Usage

    python scripts/reconcilier_registre_capacites.py \\
        --source /chemin/vers/neomundi-capability-registry

Codes de sortie, et ils se distinguent a dessein :

| code | sens |
|---|---|
| `0` | la copie est a jour -- octets identiques a la source |
| `1` | la source a CHANGE -- la copie est en retard, decision requise |
| `2` | la copie est ALTEREE par rapport a sa propre provenance |
| `3` | la comparaison n a pas pu avoir lieu -- et c est NON TESTE, pas un accord |
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
COPIE = RACINE / "registre-capacites"

if hasattr(sys.stdout, "reconfigure"):
    # 🔴 COV-001 : la console Windows est en cp1252 et les emoji la font lever.
    # Repli `replace` et non `ignore` : un caractere remplace par `?` se voit,
    # un caractere supprime en silence laisserait lire une phrase amputee.
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")


def _empreinte(octets: bytes) -> str:
    return hashlib.sha256(octets).hexdigest()


def _octets_a_la_source(depot: Path, ref: str, chemin: str) -> bytes | None:
    """Lire un fichier au commit demande, sans toucher a l arbre de travail.

    🔴 `git show` et non une lecture de fichier : l arbre de travail du depot
    source peut etre sur une branche de chantier, et deux sessions locales
    partagent un arbre sans verrou.
    """
    try:
        acheve = subprocess.run(
            ["git", "-C", str(depot), "show", f"{ref}:{chemin}"],
            capture_output=True,
            check=False,
        )
    except OSError:
        return None
    return acheve.stdout if acheve.returncode == 0 else None


def _capacites(octets: bytes) -> tuple[set[str], set[str]]:
    """Les identifiants comptabilises et sans temoin, pour un jeu d octets."""
    brut = json.loads(octets.decode("utf-8"))
    comptees: set[str] = set()
    sans: set[str] = set()
    for entree in brut.get("capacites") or []:
        (comptees if entree.get("temoins") else sans).add(str(entree["id"]))
    return comptees, sans


def _copier(depot: Path, ref: str, chemin_source: str | None) -> int:
    """Ecrire la copie et sa provenance. 🔴 DECISION d operateur."""
    fiche = json.loads((COPIE / "PROVENANCE.json").read_text(encoding="utf-8"))
    chemin = chemin_source or str(fiche["artefact"]["chemin_source"])

    acheve = subprocess.run(
        ["git", "-C", str(depot), "rev-parse", ref],
        capture_output=True,
        text=True,
        check=False,
    )
    if acheve.returncode != 0:
        print(f"[NON TESTE] {ref} illisible dans {depot}. Rien n a ete ecrit.")
        return 3
    commit = acheve.stdout.strip()

    octets = _octets_a_la_source(depot, ref, chemin)
    if octets is None:
        print(f"[NON TESTE] {chemin} illisible a {ref}. Rien n a ete ecrit.")
        return 3

    # 🔴 Ce que la recopie peut DETRUIRE, nomme avant d ecrire. Une capacite qui
    # perd son temoin retire le fondement de toute correspondance qui s y
    # appuyait, et c est le changement le moins visible d une comparaison
    # d empreintes.
    anciens = (COPIE / str(fiche["artefact"]["fichier"])).read_bytes()
    comptees_avant, sans_avant = _capacites(anciens)
    comptees_apres, sans_apres = _capacites(octets)
    for intitule, ensemble in (
        ("capacites AJOUTEES et comptabilisees", comptees_apres - comptees_avant),
        (
            "capacites RETIREES",
            (comptees_avant | sans_avant) - (comptees_apres | sans_apres),
        ),
        (
            "🔴 capacites qui PERDENT leur temoin (toute correspondance qui s y "
            "appuyait devient sans fondement)",
            sans_apres & comptees_avant,
        ),
        ("capacites qui GAGNENT un temoin", comptees_apres & sans_avant),
    ):
        if ensemble:
            print(f"  {intitule} : {sorted(ensemble)}")

    (COPIE / str(fiche["artefact"]["fichier"])).write_bytes(octets)
    fiche["source"]["ref"] = ref
    fiche["source"]["commit"] = commit
    fiche["artefact"]["chemin_source"] = chemin
    fiche["artefact"]["octets"] = len(octets)
    fiche["artefact"]["sha256"] = _empreinte(octets)
    fiche["copie_le"] = "2026-12-02"
    with (COPIE / "PROVENANCE.json").open("w", encoding="utf-8", newline="\n") as flux:
        flux.write(json.dumps(fiche, ensure_ascii=False, indent=2) + "\n")

    print(f"[COPIE] {chemin} depuis {commit[:12]}")
    print(f"  {_empreinte(octets)[:16]}  {len(octets)} octets")
    print(f"  comptabilisees : {len(comptees_apres)}  sans temoin : {len(sans_apres)}")
    return 0


def main(argv: list[str] | None = None) -> int:
    analyseur = argparse.ArgumentParser(description=__doc__)
    analyseur.add_argument("--source", type=Path, required=True)
    analyseur.add_argument(
        "--ref", default=None,
        help="ref a comparer (defaut : le commit declare dans PROVENANCE.json)",
    )
    analyseur.add_argument(
        "--copier",
        action="store_true",
        help=(
            "🔴 ECRIRE la copie et sa provenance. C est une DECISION d operateur : "
            "le registre peut avoir bascule une capacite en `sans_temoin`, et ce "
            "cas INVALIDE toute correspondance qui s y appuyait."
        ),
    )
    analyseur.add_argument(
        "--chemin-source",
        default=None,
        help=(
            "le chemin de l artefact dans le depot source. ⚠ A donner quand la "
            "VERSION du registre change : sans lui, la copie resterait sur "
            "l ancienne version en silence."
        ),
    )
    arguments = analyseur.parse_args(argv)

    if arguments.copier:
        return _copier(
            arguments.source,
            arguments.ref or "origin/main",
            arguments.chemin_source,
        )

    fiche = json.loads((COPIE / "PROVENANCE.json").read_text(encoding="utf-8"))
    commit_declare = str(fiche["source"]["commit"])
    ref = arguments.ref or commit_declare
    artefact = fiche["artefact"]

    locaux = (COPIE / str(artefact["fichier"])).read_bytes()
    empreinte_locale = _empreinte(locaux)

    # 1. La copie est-elle fidele a sa PROPRE provenance ?
    if empreinte_locale != str(artefact["sha256"]):
        print(
            f"[ALTEREE] {artefact['fichier']} -- declaree {artefact['sha256']}, "
            f"obtenue {empreinte_locale}"
        )
        return 2

    # 2. La source a-t-elle bouge ?
    distants = _octets_a_la_source(
        arguments.source, ref, str(artefact["chemin_source"])
    )
    if distants is None:
        print(
            f"[NON TESTE] {artefact['chemin_source']} illisible a {ref} dans "
            f"{arguments.source}. Ce n est PAS un accord."
        )
        return 3

    empreinte_source = _empreinte(distants)
    if empreinte_source == empreinte_locale:
        print(f"[A JOUR] {artefact['fichier']} -- {empreinte_locale}")
        return 0

    print(
        f"[EN RETARD] {artefact['fichier']} -- source a {ref} : "
        f"{empreinte_source}, copie : {empreinte_locale}"
    )

    # 🔴 Et le detail qui compte : quelles capacites ont bouge, et dans quel
    # sens. Une capacite qui BASCULE en `sans_temoin` invalide toute
    # correspondance qui s y appuyait -- c est le changement le plus grave, et
    # le moins visible dans une comparaison d empreintes.
    comptees_locales, sans_locales = _capacites(locaux)
    comptees_source, sans_source = _capacites(distants)

    for intitule, ensemble in (
        ("capacites AJOUTEES et comptabilisees", comptees_source - comptees_locales),
        ("capacites RETIREES", (comptees_locales | sans_locales)
         - (comptees_source | sans_source)),
        (
            "🔴 capacites qui PERDENT leur temoin (toute correspondance qui s y "
            "appuyait devient sans fondement)",
            sans_source & comptees_locales,
        ),
        ("capacites qui GAGNENT un temoin", comptees_source & sans_locales),
    ):
        if ensemble:
            print(f"  {intitule} : {sorted(ensemble)}")

    if arguments.ref and arguments.ref != commit_declare:
        print(
            f"⚠ Comparaison conduite sur {ref}, alors que la provenance declare "
            f"{commit_declare}."
        )
    return 1


if __name__ == "__main__":
    sys.exit(main())
