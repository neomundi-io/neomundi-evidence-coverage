"""`E6` — assembler l'artefact de restitution, et la porte contre la dérive.

🔴 Il **projette** ce que la chaîne a déjà produit : il n'ouvre aucun corpus,
n'appelle aucun moteur, et ne calcule aucun nombre. Sa seule entrée est
`diagnostic/resultats/*/diagnostics.json`.

⚠ C'est la raison pour laquelle il est court. Un script d'assemblage long est un
script qui recalcule.

| code | sens |
|---|---|
| `0` | écrit, ou **à jour** avec `--verifier` |
| `1` | **dérivé** de son générateur |
| `2` | la source est **refusée** |
| `3` | **NON TESTÉ** — source introuvable |
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]

from neomundi_coverage.restitution import (  # noqa: E402
    NIVEAUX_DE_QUALIFICATION,
    NIVEAUX_HORS_PORTEE,
    RestitutionRefusee,
    assembler,
)

RACINE = Path(__file__).resolve().parents[1]
SOURCE = RACINE / "diagnostic" / "resultats" / "2026-12-02" / "diagnostics.json"
CONTRAT = RACINE / "contrat-restitution" / "neomundi.restitution-1.contrat.json"
CAMPAGNES = RACINE / "experimentation" / "campagnes" / "2026-12-02"
SORTIE = RACINE / "restitution" / "2026-12-02" / "restitutions.json"

#: Les trois scénarios, et le contrat ne les moyenne **jamais** : une moyenne
#: d'états n'a aucun sens.
SCENARIOS: tuple[str, ...] = ("prudent", "median", "optimiste")


def construire() -> dict[str, Any]:
    source = json.loads(SOURCE.read_text(encoding="utf-8"))

    # ⚠ La campagne synthetique est jointe pour MONTRER l axe experimental a
    # l oeuvre. 🔴 Et elle le tire vers le BAS : une campagne synthetique
    # plafonne a `simulation`. C est le comportement voulu — le dispositif doit
    # rendre une campagne d epreuve visible, pas flatteuse.
    campagnes = [
        json.loads(p.read_text(encoding="utf-8"))
        for p in sorted(CAMPAGNES.glob("*.json"), key=lambda c: c.as_posix())
    ]

    rendus: list[dict[str, Any]] = []
    for diag in source["diagnostics"]:
        par_scenario: dict[str, Any] = {}
        for scenario in SCENARIOS:
            restitution = assembler(diagnostic=diag, scenario=scenario)
            par_scenario[scenario] = restitution.pour_restitution()
        rendus.append(
            {
                "organisation": diag["declaration"]["libelle"],
                "par_scenario": par_scenario,
            }
        )

    # 🔴 La meme projection, AVEC la campagne jointe : c est la demonstration
    # que l axe experimental agit, et dans quel sens.
    avec_campagne = [
        {
            "campagne": campagne["campagne"],
            "nature": campagne["nature"],
            "organisation": source["diagnostics"][0]["declaration"]["libelle"],
            "restitution": assembler(
                diagnostic=source["diagnostics"][0],
                scenario="median",
                campagne=campagne,
            ).pour_restitution(),
        }
        for campagne in campagnes
    ]

    return {
        "document": "restitutions",
        "schema_version": 1,
        "restitutions_version": "2026-12-02",
        "contrat": "neomundi.restitution-1",
        "ce_que_ce_fichier_est": (
            "La PROJECTION des diagnostics vers le contrat de restitution, pour "
            "les trois scenarios. Aucun nombre n y est calcule : chacun est lu "
            "dans l artefact des diagnostics."
        ),
        "ce_que_ce_fichier_N_EST_PAS": [
            "🔴 Ce n est PAS un front-end. Le chantier d interface commerciale "
            "n est pas ouvert, et cet artefact existe pour qu il puisse l etre "
            "sans renegocier la forme des donnees.",
            "🔴 Ce n est PAS une mesure. Les huit organisations sont "
            "SYNTHETIQUES, et le niveau de qualification de chacune le dit.",
            "⚠ Ce n est pas un devis : le prix NeoMundi est absent, donc les "
            "economies nettes et le ROI sortent `non_calculable`.",
        ],
        "provenance": {
            "diagnostics": SOURCE.name,
            "diagnostics_version": source["diagnostics_version"],
            "contrat": CONTRAT.name,
            "campagnes": [c["campagne"] for c in campagnes],
        },
        "decomptes": {
            "organisations": len(rendus),
            "scenarios": len(SCENARIOS),
            "restitutions": len(rendus) * len(SCENARIOS),
            "niveaux_atteints": sorted(
                {
                    r["par_scenario"][s]["niveau_de_qualification"]["niveau"]
                    for r in rendus
                    for s in SCENARIOS
                }
            ),
            "niveaux_HORS_PORTEE": list(NIVEAUX_HORS_PORTEE),
            "domaine_ferme": list(NIVEAUX_DE_QUALIFICATION),
        },
        "restitutions": rendus,
        "avec_une_campagne_jointe": avec_campagne,
        "limites": [
            "🔴 Le niveau de qualification de TOUTES les restitutions est "
            "`simulation`, et il est limite par l axe ECONOMIQUE : les heures "
            "viennent de durees `estime` combinees a des parametres de modele. "
            "⚠ Monter le niveau de connaissance a `inspecte` ne le change PAS — "
            "les deux axes sont independants et ne se somment jamais.",
            "🔴 `mesure_humaine` reste HORS PORTEE : aucune campagne de terrain "
            "recevable n a eu lieu. Le dispositif d acquisition est construit et "
            "qualifie, et il attend des participants.",
            "⚠ Aucune surface ne consomme encore ce contrat. Il est donc "
            "`NON TESTE` du point de vue d un consommateur reel, et c est la "
            "condition de passage vers `EVIDENCE-PACKAGING`.",
        ],
    }


def main(argv: list[str] | None = None) -> int:
    analyseur = argparse.ArgumentParser(description=__doc__)
    analyseur.add_argument("--verifier", action="store_true")
    arguments = analyseur.parse_args(argv)

    if not SOURCE.is_file():
        print(f"🔴 NON TESTE : {SOURCE} absent")
        return 3
    try:
        document = construire()
    except RestitutionRefusee as refus:
        print(f"🔴 SOURCE REFUSEE : {refus}")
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

    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    SORTIE.write_text(rendu, encoding="utf-8", newline="\n")
    print(f"ecrit : {SORTIE.relative_to(RACINE)} ({len(rendu)} caracteres)")
    decomptes = document["decomptes"]
    print(
        f"  {decomptes['restitutions']} restitutions "
        f"({decomptes['organisations']} organisations x "
        f"{decomptes['scenarios']} scenarios)"
    )
    print(f"  niveaux atteints     : {', '.join(decomptes['niveaux_atteints'])}")
    print(f"  niveaux HORS PORTEE  : {', '.join(decomptes['niveaux_HORS_PORTEE'])}")
    for entree in document["avec_une_campagne_jointe"]:
        niveau = entree["restitution"]["niveau_de_qualification"]
        print(
            f"  campagne {entree['campagne']} ({entree['nature']}) -> "
            f"{niveau['niveau']}, limite par "
            f"{niveau['par_axe']['axes_limitants']}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
