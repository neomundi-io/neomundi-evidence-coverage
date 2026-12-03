#!/usr/bin/env python3
"""Éprouver qu'un tiers peut vérifier le dossier PUBLIÉ — et rien de plus.

🔴 POURQUOI CETTE PORTE EXISTE.

Le palier `verifiable_par_un_tiers` de la jointure vaut **zéro** sur toutes les
situations. Le diagnostic `EVIDENCE-PRODUIT-47` en a conclu que « le dossier
n'est pas signé, donc nul tiers ne peut le vérifier ». **C'était faux.**

La mesure du 2026-12-03 a établi l'inverse : l'artefact publié
`evidence-pack-248-original.zip`, confronté à son attestation détachée et au
magasin de confiance, rend **14 PASS, 0 FAIL, 3 NOT TESTED**. Le zéro de la
jointure vient d'ailleurs — les topologies déclarent
`verification_autonome: non_teste` sur 16 d'entre elles, et `demontre` sur
AUCUNE. Ce n'est pas un échec : c'est une épreuve qui n'a jamais été conduite,
et conduite ici pour qu'elle cesse d'être ponctuelle.

⚠ **Une mesure qui ne se rejoue pas n'est pas une garantie.** Celle du
2026-12-03 était un relevé de session ; cette porte la rend reproductible.

🔴 CE QUE CETTE PORTE N'ÉTABLIT PAS, et la liste importe autant que le verdict :

  * elle n'établit **AUCUNE** exactitude des mesures contenues dans le dossier.
    Une attestation lie des octets à une identité ; elle ne dit rien de la
    vérité de ce que ces octets affirment ;
  * elle n'établit **AUCUNE** validité juridique des correspondances. Le
    vérificateur le dit lui-même : « une empreinte qui concorde n'établit AUCUNE
    validité juridique » ;
  * elle n'établit **AUCUNE** exhaustivité des interactions du système observé ;
  * elle n'autorise **AUCUNE** topologie à passer `verification_autonome` à
    `demontre` : ce facettage est une propriété d'une topologie, et le dossier
    éprouvé **ici** est l'artefact PUBLIÉ, qui n'est rattaché à aucune.

🟢 **Le rattachement, lui, a été fait le 2026-12-03 — ailleurs, et c'est la
différence.** `verifier/qualification/qualifier_une_topologie.py` du dépôt
`neomundi-evidence-gateway` éprouve un dossier assemblé depuis les
observations d'**une topologie nommée**, et son relevé est cité par la
matrice, qui en est l'autorité. ⚠ Cette porte-ci n'établit donc rien sur une
topologie : elle établit que la **chaîne** tient sur l'artefact distribué.

Codes de sortie :
  0  accord — le dossier publié est accepté, et les falsifications refusées
  1  désaccord — un contrôle a ÉCHOUÉ
  3  NON TESTÉ — la source est injoignable ; aucune conclusion n'est tirée

🔴 Sans `--source`, la porte déclare `[HORS PORTEE]` et sort en 0 : le dépôt
`coverage` doit rester vérifiable SANS son voisin, et c'est une propriété
mesurée (les 97 portes passent le voisin retiré du disque). Une porte qui
exigerait le voisin casserait cette reproductibilité externe.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    # 🔴 COV-001 : la console Windows est en cp1252 et les emoji la font lever.
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

#: Les trois épreuves, et ce que chacune établit. 🔴 Déclarées, pas devinées.
EPREUVES: tuple[dict[str, object], ...] = (
    {
        "nom": "le dossier PUBLIE est accepte, attestation confrontee",
        "argv": (
            "verifier/verify.py",
            "docs/demo/artifacts/evidence-pack-248-original.zip",
            "--attestation",
            "docs/demo/artifacts/evidence-pack-248-original.zip.jws",
            "--trust-store",
            "trust/trust-store.json",
        ),
        "etablit": (
            "la COMPOSITION du dossier publie est etablie : retirer, substituer "
            "ou ajouter une observation rompt l attestation"
        ),
        "n_etablit_pas": (
            "ni l exactitude des mesures, ni l exhaustivite des interactions, "
            "ni la validite juridique des correspondances"
        ),
    },
    {
        "nom": "sept falsifications fabriquees contre l artefact PUBLIE",
        "argv": ("tests/test_dossier_adversarial.py",),
        "etablit": (
            "le verificateur refuse une archive modifiee MEME avec tous ses "
            "checksums internes recalcules"
        ),
        "n_etablit_pas": (
            "que le PAQUET DISTRIBUE se comporte comme la source -- "
            "`EVPACK-023` a montre qu une version distribuee pouvait refuser "
            "des archives saines"
        ),
    },
    {
        "nom": "le banc de conformite fige",
        "argv": ("verifier/conformance/runners/run.py", "--verifier", "python"),
        "etablit": (
            "les attentes vivent dans `conformance/expected/`, ecrites AVANT "
            "qu aucun verificateur n ait tourne : aucune n est derivee d une "
            "execution"
        ),
        "n_etablit_pas": (
            "que les cas declares AMBIGUS soient tranches -- le contrat ne les "
            "tranche pas, et ce banc non plus"
        ),
    },
)


def _lancer(source: Path, argv: tuple[str, ...]) -> tuple[int, str]:
    """Lancer une épreuve DANS le dépôt source, et rendre son code brut.

    ⚠ `check=False` à dessein : le code de sortie est la mesure, et le faire
    lever le remplacerait par une exception qui ne distingue rien.
    """
    acheve = subprocess.run(
        [sys.executable, *argv],
        cwd=source,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    return acheve.returncode, (acheve.stdout or "") + (acheve.stderr or "")


def _bilan(sortie: str) -> str:
    """Extraire la ligne de bilan d'une épreuve, si elle en porte une."""
    for ligne in reversed(sortie.splitlines()):
        if "BILAN" in ligne or "PASS=" in ligne:
            return ligne.strip()
    return ""


def main() -> int:
    analyseur = argparse.ArgumentParser(
        description=(
            "Eprouver qu un tiers peut verifier le dossier publie. "
            "Sans --source : [HORS PORTEE], code 0."
        )
    )
    analyseur.add_argument(
        "--source",
        type=Path,
        default=None,
        help=(
            "racine du depot `neomundi-evidence-gateway`. 🔴 Absent, la porte "
            "declare [HORS PORTEE] et ne conclut RIEN."
        ),
    )
    arguments = analyseur.parse_args()

    if arguments.source is None:
        print(
            "[HORS PORTEE] `--source` absent : la verification par un tiers "
            "n est PAS eprouvee. 🔴 Ce depot doit rester verifiable SANS son "
            "voisin -- une porte qui l exigerait casserait cette propriete."
        )
        return 0

    source = arguments.source.resolve()
    if not (source / "verifier" / "verify.py").is_file():
        print(
            f"[NON TESTE] source injoignable : {source} ne porte pas "
            "`verifier/verify.py`. 🔴 Aucune conclusion n est tiree -- "
            "un controle non execute n est PAS un controle reussi."
        )
        return 3

    echecs: list[str] = []
    for epreuve in EPREUVES:
        nom = str(epreuve["nom"])
        argv = epreuve["argv"]
        if not isinstance(argv, tuple):  # pragma: no cover - garde de forme
            # 🔴 Un refus ECRIT, et non un `assert` : un assert disparait sous
            # l option -O, et une garde qui peut etre desactivee ne garde rien.
            msg = f"epreuve {nom!r} : `argv` doit etre un tuple"
            raise TypeError(msg)
        code, sortie = _lancer(source, argv)
        bilan = _bilan(sortie)
        if code == 0:
            print(f"[PASS      ] {nom}" + (f" -- {bilan}" if bilan else ""))
        else:
            print(f"[ECHEC     ] {nom} -- code {code}" + (f" -- {bilan}" if bilan else ""))
            echecs.append(nom)
        print(f"             etablit       : {epreuve['etablit']}")
        print(f"             n etablit PAS : {epreuve['n_etablit_pas']}")

    if echecs:
        print()
        print(f"🔴 DESACCORD : {len(echecs)} epreuve(s) en echec -- {', '.join(echecs)}")
        return 1

    print()
    print(
        "🟢 ACCORD : un tiers peut verifier le dossier PUBLIE, et les "
        "falsifications sont refusees."
    )
    print(
        "🔴 Et cela n autorise AUCUNE topologie a passer "
        "`verification_autonome` a `demontre` : ce facettage est une propriete "
        "d une TOPOLOGIE, et le dossier eprouve ICI est l artefact PUBLIE, qui "
        "n est rattache a aucune."
    )
    print(
        "🟢 Le rattachement a ete fait AILLEURS, et c est la difference : "
        "`qualifier_une_topologie.py` du depot gateway eprouve un dossier "
        "assemble depuis les observations d UNE topologie nommee, et son relevé "
        "est cite par la matrice. ⚠ Cette porte-ci n etablit donc rien sur une "
        "topologie : elle etablit que la CHAINE tient sur l artefact distribue."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
