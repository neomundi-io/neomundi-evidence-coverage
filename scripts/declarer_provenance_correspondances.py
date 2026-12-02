"""`E1` / `EVIDENCE-PRODUIT-07` — la provenance des correspondances, DÉRIVÉE.

LE DÉFAUT

Mesuré le 2026-12-02 : `correspondances/eu-ai-act/2026-07-27/v1/` portait
**41 correspondances** et **aucun bloc de provenance**. C'était le **seul**
artefact dérivé du référentiel dans ce cas — `exigences.json`, `analyse.json`,
`contrat-l3/`, `registre-capacites/`, `matrice-topologies/` et
`economie/resultats/` en portent tous un.

🔴 Et c'est le maillon le plus gênant : ces 41 correspondances sont le
**dénominateur de l'axe 2** et l'entrée du moteur économique, donc elles
composent **chaque heure annoncée**. Elles étaient le seul maillon dont on ne
pouvait pas dire de quelle révision du référentiel il dérivait.

POURQUOI UN SCRIPT, ET PAS UN BLOC ÉCRIT À LA MAIN

Ce fichier de correspondances est **instruit par un humain** : son contenu est
un jugement, et aucun script ne l'engendre. Mais sa **provenance** n'est pas un
jugement — c'est un fait sur la source. L'écrire à la main l'exposerait à la
faute que tout ce lot corrige : une étiquette recopiée qui ne bouge pas avec la
donnée.

🔴 La provenance est donc **relevée sur la source**, par `git show` au commit
demandé, exactement comme `rapprocher_analyse.py`. Ce qui reste humain est le
**contenu** ; ce qui est mécanique est **relevé**.

⚠ Ce que ce script n'établit PAS : que les 41 correspondances aient réellement
été écrites en regardant cette révision. Aucun contrôle mécanique ne peut le
dire. Ce qu'il garantit est plus modeste et vérifiable : **à partir
d'aujourd'hui, une divergence crie** — c'est la porte
`verifier_provenances.py`.

LES CODES DE RETOUR

| code | sens |
|---|---|
| `0` | provenance à jour, ou écrite |
| `1` | la provenance déclarée **diffère** de la source, et `--ecrire` est absent |
| `3` | **NON TESTÉ** : source injoignable. 🔴 Jamais un accord |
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
CHEMIN_REFERENTIEL = "referentials/eu-ai-act/2026-07-27/referential.yaml"
CIBLE = (
    RACINE
    / "correspondances"
    / "eu-ai-act"
    / "2026-07-27"
    / "v1"
    / "correspondances.json"
)


def _octets_a_la_source(depot: Path, ref: str, chemin: str) -> bytes | None:
    """Lit à la révision demandée, jamais l'arbre de travail.

    ⚠ L'arbre de travail du dépôt source peut être sur une branche de chantier,
    et deux sessions locales partagent un arbre sans verrou.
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


def _commit(depot: Path, ref: str) -> str | None:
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


def _champ(octets: bytes, cle: str) -> str | None:
    """Lit un scalaire de tête du YAML sans analyseur.

    🔴 Ce dépôt n'a AUCUNE dépendance d'exécution, et c'est structurel : sans
    `pyyaml`, charger ici un référentiel est **impossible**, pas seulement
    interdit. On ne lit donc que les trois scalaires de tête, par préfixe de
    ligne — et on refuse de deviner quoi que ce soit d'autre.
    """
    prefixe = f"{cle}:"
    for brute in octets.decode("utf-8").splitlines():
        if brute.startswith(prefixe):
            valeur = brute[len(prefixe):].split("#")[0].strip()
            return valeur.strip('"').strip("'") or None
    return None


def relever(depot: Path, ref: str) -> dict[str, Any] | None:
    octets = _octets_a_la_source(depot, ref, CHEMIN_REFERENTIEL)
    commit = _commit(depot, ref)
    if octets is None or commit is None:
        return None
    return {
        "depot": "neomundi-io/neomundi-evidence-dossiers",
        "visibilite": "prive",
        "ref": ref,
        "commit": commit,
        "chemin": CHEMIN_REFERENTIEL,
        "octets": len(octets),
        "sha256": hashlib.sha256(octets).hexdigest(),
        "referential_version": _champ(octets, "referential_version"),
        "referential_content_revision": _champ(
            octets, "referential_content_revision"
        ),
        "status_du_referentiel": _champ(octets, "status"),
        "ce_que_cette_provenance_N_ETABLIT_PAS": (
            "\U0001f534 Que les correspondances aient ete INSTRUITES en "
            "regardant cette revision. Leur contenu est un jugement humain, et "
            "aucun controle mecanique ne peut l attester. Ce qui est etabli est "
            "plus modeste : la revision qu elles DECLARENT viser, et toute "
            "divergence avec les autres artefacts actifs fait desormais echouer "
            "`verifier_provenances.py`."
        ),
    }


def main(argv: list[str] | None = None) -> int:
    analyseur = argparse.ArgumentParser(
        description=(
            "Releve sur la source la provenance du referentiel dont derivent "
            "les correspondances v1."
        )
    )
    analyseur.add_argument("--source", type=Path, required=True)
    analyseur.add_argument("--ref", default="origin/main")
    analyseur.add_argument(
        "--ecrire",
        action="store_true",
        help="ecrit le bloc dans le fichier. Sans ce drapeau, rien n est ecrit.",
    )
    arguments = analyseur.parse_args(argv)

    releve = relever(arguments.source, arguments.ref)
    if releve is None:
        print(
            f"[NON TESTE] {CHEMIN_REFERENTIEL} illisible a {arguments.ref} "
            f"dans {arguments.source}. \U0001f534 Ce n est PAS un accord, et "
            f"rien n a ete ecrit."
        )
        return 3

    charge = json.loads(CIBLE.read_text(encoding="utf-8"))
    actuel = charge.get("provenance")

    if actuel == releve:
        print(f"[A JOUR] {CIBLE.name} -- {releve['sha256']}")
        return 0

    if not arguments.ecrire:
        print(
            f"[EN RETARD] {CIBLE.name} : la provenance declaree differe de la "
            f"source a {arguments.ref}."
        )
        print(f"  source : {releve['sha256']} @ {releve['commit'][:8]}")
        if isinstance(actuel, dict):
            print(
                f"  declare: {actuel.get('sha256')} @ "
                f"{str(actuel.get('commit'))[:8]}"
            )
        else:
            print("  declare: AUCUN bloc `provenance`")
        print("  Relancer avec --ecrire pour la relever.")
        return 1

    # 🔴 Inseree APRES `corpus_version`, pour que la provenance se lise avant
    # le contenu. Un lecteur doit savoir d ou vient un fichier avant de le
    # croire -- c est la meme discipline que « verifier l empreinte AVANT
    # toute interpretation ».
    ordonne: dict[str, Any] = {}
    for cle, valeur in charge.items():
        if cle == "provenance":
            continue
        ordonne[cle] = valeur
        if cle == "corpus_version":
            ordonne["provenance"] = releve
    if "provenance" not in ordonne:
        ordonne["provenance"] = releve

    CIBLE.write_text(
        json.dumps(ordonne, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(f"[ECRIT] {CIBLE.name} -- provenance relevee a {arguments.ref}")
    print(f"  commit  : {releve['commit']}")
    print(f"  sha256  : {releve['sha256']}")
    print(f"  revision: {releve['referential_content_revision']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
