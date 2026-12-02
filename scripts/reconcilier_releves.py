"""`E5` — réconcilier la copie des relevés d'exécution avec sa source.

🔴 Même discipline que `reconcilier_matrice_topologies.py` et
`reconcilier_registre_capacites.py` : la copie vit ici, la **porte** est tenue
à la source, et la dérive est **nommée** au lieu d'être supposée absente.

| code | sens |
|---|---|
| `0` | à jour |
| `1` | la **source a changé** — décision requise |
| `2` | la **copie est altérée** |
| `3` | **NON TESTÉ** — source injoignable. 🔴 Ce n'est PAS un accord |

⚠ Et la cause d'un échec de `git` est **relayée** : « illisible à `<commit>` »
se lit comme une dérive de la source, alors que `Filename too long` est local.
C'est `EVIDENCE-PRODUIT-08`, et la leçon s'applique ici dès le premier jour.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

RACINE = Path(__file__).resolve().parents[1]
COPIE = RACINE / "inspection" / "releves-temoins"
FICHE = COPIE / "PROVENANCE.json"

sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]


def _octets_a_la_source(
    depot: Path, ref: str, chemin: str
) -> tuple[bytes | None, str]:
    """Lire au commit demandé, et rendre AUSSI la cause d'un échec."""
    try:
        acheve = subprocess.run(
            ["git", "-C", str(depot), "show", f"{ref}:{chemin}"],
            capture_output=True,
            check=False,
        )
    except OSError as erreur:
        return None, f"`git` injoignable depuis ce poste : {erreur}"
    if acheve.returncode == 0:
        return acheve.stdout, ""
    return None, acheve.stderr.decode("utf-8", errors="replace").strip()


def _commit_resolu(depot: Path, ref: str) -> str | None:
    try:
        acheve = subprocess.run(
            ["git", "-C", str(depot), "rev-parse", ref],
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError:
        return None
    return acheve.stdout.strip() if acheve.returncode == 0 else None


def main(argv: list[str] | None = None) -> int:
    analyseur = argparse.ArgumentParser(description=__doc__)
    analyseur.add_argument("--source", type=Path, required=True)
    analyseur.add_argument(
        "--ref",
        default=None,
        help="ref a comparer (defaut : le commit declare dans PROVENANCE.json)",
    )
    analyseur.add_argument(
        "--copier",
        action="store_true",
        help=(
            "recopier la source et mettre la fiche a jour. 🔴 DECISION "
            "d operateur : sans ce drapeau, rien n est ecrit."
        ),
    )
    arguments = analyseur.parse_args(argv)

    fiche: dict[str, Any] = json.loads(FICHE.read_text(encoding="utf-8"))
    declare = str(fiche["source"]["commit"])
    ref = arguments.ref or declare
    repertoire = str(fiche["source"]["repertoire"])

    code = 0
    altere = 0
    for artefact in fiche["artefacts"]:
        local = COPIE / str(artefact["fichier"])
        if not local.is_file():
            print(f"[ALTEREE] {artefact['fichier']} : copie absente")
            altere += 1
            continue
        octets = local.read_bytes()
        empreinte = hashlib.sha256(octets).hexdigest()
        if empreinte != artefact["sha256"]:
            print(
                f"[ALTEREE] {artefact['fichier']} : la copie ne correspond plus "
                f"a son empreinte declaree"
            )
            altere += 1
    if altere:
        print(
            f"[ECHEC] {altere} copie(s) alteree(s). 🔴 Rien n a ete compare a la "
            f"source : une copie alteree doit se corriger AVANT de savoir si la "
            f"source a bouge."
        )
        return 2

    distants: list[tuple[str, bytes]] = []
    for artefact in fiche["artefacts"]:
        chemin = f"{repertoire}/{artefact['fichier']}"
        octets, pourquoi = _octets_a_la_source(arguments.source, ref, chemin)
        if octets is None:
            print(
                f"[NON TESTE] {chemin} illisible a {ref} dans "
                f"{arguments.source}. 🔴 Ce n est PAS un accord, et ce n est pas "
                f"non plus une derive de la source tant que la cause n est pas "
                f"lue. Cause rendue par `git` : {pourquoi}"
            )
            return 3
        distants.append((str(artefact["fichier"]), octets.replace(b"\r\n", b"\n")))

    changes: list[str] = []
    for nom, octets in distants:
        attendue = next(
            a["sha256"] for a in fiche["artefacts"] if a["fichier"] == nom
        )
        if hashlib.sha256(octets).hexdigest() != attendue:
            changes.append(nom)

    nouveaux = {nom for nom, _ in distants}
    anciens = {str(a["fichier"]) for a in fiche["artefacts"]}
    ajoutes = sorted(nouveaux - anciens)
    retires = sorted(anciens - nouveaux)

    if not changes and not ajoutes and not retires:
        print(f"[A JOUR] {len(distants)} releves -- identiques a {ref}")
    else:
        for nom in changes:
            print(f"[EN RETARD] {nom} a change a la source")
        for nom in retires:
            print(
                f"[EN RETARD] {nom} a DISPARU de la source. 🔴 C est le "
                f"changement le plus grave : un releve retire retire le "
                f"fondement de tout constat qui s y appuyait."
            )
        print(
            f"[DECISION] {len(changes)} releve(s) change(s). Relancer avec "
            f"--copier pour recopier."
        )
        code = 1

    resolu = _commit_resolu(arguments.source, ref) if arguments.ref else None
    if arguments.ref and resolu is None:
        print(
            f"⚠ La reference {arguments.ref!r} ne se resout pas dans "
            f"{arguments.source} : impossible de dire si elle designe le commit "
            f"declare {declare[:8]}."
        )
    elif resolu is not None and resolu != declare:
        print(
            f"⚠ Comparaison conduite sur {arguments.ref} = {resolu[:8]}, alors "
            f"que la provenance declare {declare[:8]}."
        )

    if code and arguments.copier:
        commit = _commit_resolu(arguments.source, ref)
        if commit is None:
            print("[NON TESTE] commit irresolvable : rien n a ete ecrit")
            return 3
        artefacts = []
        for nom, octets in distants:
            (COPIE / nom).write_bytes(octets)
            artefacts.append(
                {
                    "fichier": nom,
                    "chemin_source": f"{repertoire}/{nom}",
                    "octets": len(octets),
                    "sha256": hashlib.sha256(octets).hexdigest(),
                }
            )
        fiche["artefacts"] = artefacts
        fiche["source"]["commit"] = commit
        FICHE.write_text(
            json.dumps(fiche, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        print(f"[ECRIT] {len(artefacts)} releves recopies depuis {commit[:12]}")
        return 0

    return code


if __name__ == "__main__":
    raise SystemExit(main())
