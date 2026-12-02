"""`E6` — intégrer des mesures recevables au catalogue des durées.

## 🔴 Ce que ce script est, et ce qu'il n'est pas

Il **propose**. Il n'applique qu'avec `--appliquer`, et il n'écrase **jamais**
un catalogue existant : il en écrit un **nouveau, daté**. Le moteur économique
prend une racine de catalogue en paramètre — remplacer le fichier en place
aurait rendu l'ancienne version irretrouvable, et une estimation passée
inexplicable.

⚠ **La bascule reste une décision humaine.** Faire passer une durée de `estime`
à `mesure`, c'est affirmer quelque chose sur la réalité. L'outil rend cette
affirmation *facile à faire correctement* ; il ne la fait pas à notre place.

## Ce que l'intégration REFUSE

| refus | pourquoi |
|---|---|
| un état autre que `mesure` | 🔴 `simule`, `estime` et `declare` n'améliorent rien — seule une mesure remplace une estimation |
| une campagne **irrecevable** | une condition indispensable manquait : rien n'en sort |
| une tâche **inconnue** du catalogue | elle ne se rattacherait à rien |
| un **bras** sans son jumeau | 🔴 un `assiste` sans `manuel` ne donne **aucun gain** : il donne une durée |
| un résiduel **supérieur** à la référence | ⚠ la mesure dit l'inverse du modèle, et c'est un fait à lire, pas à intégrer |
| une **régression d'état** | une durée déjà `mesure` ne redevient pas `declare` |

## 🔴 Ce que l'intégration N'ÉTABLIT PAS

Qu'une durée mesurée sur ces tâches se transporte à d'autres, ni qu'un gain
mesuré sur ce référentiel vaille pour un autre. Le catalogue porte **sept**
tâches ; une campagne n'en couvre que celles qu'elle nomme, et les autres
**restent `estime`** — durée par durée, jamais par lot.

| code | sens |
|---|---|
| `0` | proposition cohérente, ou catalogue écrit |
| `1` | **rien à intégrer** — aucune mesure recevable |
| `2` | le lot est **refusé**, et chaque refus dit pourquoi |
| `3` | **NON TESTÉ** — artefact de mesures ou catalogue introuvable |
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]

from neomundi_coverage.economie import ETATS, charger_catalogue  # noqa: E402

RACINE = Path(__file__).resolve().parents[1]
MESURES = RACINE / "experimentation" / "c06" / "2026-12-01" / "mesures-humaines.json"
TACHES = RACINE / "economie" / "taches"

#: 🔴 Le seul état qui autorise une bascule. Les autres n'améliorent rien :
#: une durée `estime` remplacée par une autre `estime` n'a rien gagné, et une
#: `simule` serait un recul.
ETAT_REQUIS = "mesure"

#: Les deux bras, et leur destination dans le catalogue.
#:
#: ⚠ `manuel` alimente le temps de **référence**, `assiste` le **résiduel**. Et
#: le résiduel du catalogue est **par niveau de couverture** : une mesure unique
#: ne peut donc renseigner que le niveau que la campagne déclare avoir exercé.
DESTINATION_PAR_BRAS: dict[str, str] = {
    "manuel": "reference",
    "assiste": "residuel_total",
}


class IntegrationRefusee(Exception):
    """Le lot de mesures ne peut pas entrer dans le catalogue."""


def _exiger(condition: bool, message: str) -> None:
    if not condition:
        raise IntegrationRefusee(message)


def _charger_mesures(chemin: Path) -> dict[str, Any]:
    if not chemin.is_file():
        raise FileNotFoundError(
            f"{chemin} : aucun artefact de mesures humaines. ⚠ L integration "
            f"est alors NON TESTEE, et ce n est pas un refus."
        )
    return json.loads(chemin.read_text(encoding="utf-8"))


def proposer(mesures: dict[str, Any], catalogue: Any) -> dict[str, Any]:
    """Les bascules que ce lot autorise, et celles qu'il refuse — avec raisons.

    🔴 Les deux listes sortent ensemble. Un refus qu'on ne voit pas se lit
    comme une absence de donnée, et on le cherche alors au mauvais endroit.
    """
    brute = mesures.get("campagne") or {}
    _exiger(
        bool(brute),
        "l artefact de mesures ne porte aucune CAMPAGNE. 🔴 Des durees sans "
        "perimetre, conditions ni competences declarees ne sont pas un "
        "resultat experimental — et un artefact d avant le lot `E6` n en "
        "portait pas.",
    )
    verdict = str(mesures.get("recevabilite_de_la_campagne") or "")
    _exiger(
        verdict in ("recevable", "degradee"),
        f"campagne {brute.get('campagne')!r} : recevabilite {verdict!r}. 🔴 "
        f"Seules `recevable` et `degradee` entrent — et la seconde en portant "
        f"son affaiblissement.",
    )

    connues = {t.identifiant: t for t in catalogue.taches}
    par_tache: dict[str, dict[str, dict[str, Any]]] = {}
    refus: list[dict[str, str]] = []

    for bloc in mesures.get("mesures") or []:
        tache = str(bloc.get("tache_assistee") or "")
        bras = str(bloc.get("bras") or "")
        etat = str(bloc.get("etat") or "")
        if tache not in connues:
            refus.append(
                {
                    "tache": tache,
                    "bras": bras,
                    "raison": (
                        f"tache inconnue du catalogue {catalogue.version} : "
                        f"elle ne se rattacherait a rien."
                    ),
                }
            )
            continue
        if bras not in DESTINATION_PAR_BRAS:
            refus.append(
                {
                    "tache": tache,
                    "bras": bras,
                    "raison": f"bras {bras!r} sans destination dans le catalogue.",
                }
            )
            continue
        if etat != ETAT_REQUIS:
            refus.append(
                {
                    "tache": tache,
                    "bras": bras,
                    "raison": (
                        f"etat `{etat}` et non `{ETAT_REQUIS}`. 🔴 Remplacer une "
                        f"`estime` par une `{etat}` n ameliorerait rien"
                        + (
                            " — et une campagne SYNTHETIQUE ne peut pas aller "
                            "plus haut, par construction."
                            if etat == "simule"
                            else "."
                        )
                    ),
                }
            )
            continue
        par_tache.setdefault(tache, {})[bras] = bloc

    bascules: list[dict[str, Any]] = []
    for tache, bras_mesures in sorted(par_tache.items()):
        # 🔴 Les deux bras, ou aucun. Un `assiste` seul donne une duree, pas un
        # GAIN : sans son `manuel` de reference mesure dans les memes
        # conditions, l ecart se calculerait contre une estimation.
        manquants = sorted(set(DESTINATION_PAR_BRAS) - set(bras_mesures))
        if manquants:
            for bras in sorted(bras_mesures):
                refus.append(
                    {
                        "tache": tache,
                        "bras": bras,
                        "raison": (
                            f"bras {manquants} absent(s) pour cette tache. 🔴 Un "
                            f"bras seul donne une DUREE, pas un GAIN : l ecart "
                            f"se calculerait contre une estimation, et le "
                            f"resultat porterait l etat le plus faible des deux "
                            f"sans que personne le voie."
                        ),
                    }
                )
            continue

        tache_connue = connues[tache]
        heures = {
            bras: round(float(bloc["mediane_s"]) / 3600.0, 4)
            for bras, bloc in bras_mesures.items()
        }
        if heures["assiste"] >= heures["manuel"]:
            refus.append(
                {
                    "tache": tache,
                    "bras": "les deux",
                    "raison": (
                        f"residuel mesure ({heures['assiste']} h) superieur ou "
                        f"egal a la reference ({heures['manuel']} h). ⚠ La "
                        f"mesure dit l INVERSE du modele. C est un fait a lire "
                        f"et a consigner, pas a integrer en silence — "
                        f"l integrer produirait une economie negative presentee "
                        f"comme un gain."
                    ),
                }
            )
            continue

        bascules.append(
            {
                "tache": tache,
                "libelle": tache_connue.libelle,
                "reference_h": {
                    "avant": tache_connue.reference_h,
                    "apres": heures["manuel"],
                    "etat_avant": tache_connue.etats["reference"],
                    "etat_apres": ETAT_REQUIS,
                    "repetitions": bras_mesures["manuel"]["repetitions"],
                },
                "residuel_total_h": {
                    "avant": tache_connue.residuel_total_h,
                    "apres": heures["assiste"],
                    "etat_avant": tache_connue.etats["residuel_total"],
                    "etat_apres": ETAT_REQUIS,
                    "repetitions": bras_mesures["assiste"]["repetitions"],
                },
                "residuel_partiel_h": {
                    "avant": tache_connue.residuel_partiel_h,
                    "apres": tache_connue.residuel_partiel_h,
                    "etat_avant": tache_connue.etats["residuel_partiel"],
                    "etat_apres": tache_connue.etats["residuel_partiel"],
                    "pourquoi_inchange": (
                        "🔴 La campagne a exerce une couverture TOTALE. Le "
                        "residuel PARTIEL reste `estime` : rien ne l a mesure, "
                        "et le deduire du total serait une extrapolation non "
                        "declaree."
                    ),
                },
            }
        )

    # 🔴 Aucune regression d etat. Une duree deja `mesure` ne redevient pas
    # `declare` parce qu une campagne plus faible est passee ensuite.
    regressions = [
        b
        for b in bascules
        for cle in ("reference_h", "residuel_total_h")
        if ETATS.index(b[cle]["etat_apres"]) < ETATS.index(b[cle]["etat_avant"])
    ]
    _exiger(
        not regressions,
        f"{len(regressions)} regression(s) d etat refusee(s). 🔴 Une duree deja "
        f"`mesure` ne redevient pas plus faible : le domaine est ORDONNE, et le "
        f"catalogue ne perd pas ce qu il a gagne.",
    )

    return {
        "campagne": brute.get("campagne"),
        "nature": brute.get("nature"),
        "recevabilite": verdict,
        "catalogue_de_depart": catalogue.version,
        "bascules": bascules,
        "refus": refus,
        "taches_INCHANGEES": sorted(
            t.identifiant for t in catalogue.taches
            if t.identifiant not in {b["tache"] for b in bascules}
        ),
        "ce_que_cette_integration_N_ETABLIT_PAS": [
            "🔴 Qu une duree mesuree sur ces taches se transporte aux autres. "
            "Les taches inchangees restent `estime`, duree par duree, et jamais "
            "par lot.",
            "🔴 Que le residuel PARTIEL soit mesure. Seul le total l est ; le "
            "deduire serait une extrapolation non declaree.",
            "⚠ Qu un gain mesure sur ce referentiel vaille pour un autre.",
        ],
    }


def ecrire(
    proposition: dict[str, Any],
    catalogue_source: Path,
    cible: Path,
    mesures_chemin: Path,
) -> Path:
    """Écrire un catalogue **nouveau**, daté, et jamais écraser l'ancien."""
    brut = json.loads((catalogue_source / "taches.json").read_text(encoding="utf-8"))
    par_tache = {b["tache"]: b for b in proposition["bascules"]}

    for tache in brut["taches"]:
        bascule = par_tache.get(tache["id"])
        if bascule is None:
            continue
        tache["temps_de_reference_h"] = bascule["reference_h"]["apres"]
        tache["temps_residuel_couverture_totale_h"] = (
            bascule["residuel_total_h"]["apres"]
        )
        tache["etat_par_duree"]["reference"] = ETAT_REQUIS
        tache["etat_par_duree"]["residuel_total"] = ETAT_REQUIS
        tache["source"] = (
            f"MESURE — campagne {proposition['campagne']}, "
            f"{bascule['reference_h']['repetitions']} seance(s) au bras manuel "
            f"et {bascule['residuel_total_h']['repetitions']} au bras assiste. "
            f"Recevabilite : {proposition['recevabilite']}."
        )
        tache["limites"] = [
            *(tache.get("limites") or []),
            "🔴 Le residuel PARTIEL de cette tache reste `estime` : la campagne "
            "a exerce une couverture TOTALE, et deduire le partiel du total "
            "serait une extrapolation non declaree.",
        ]

    brut["catalogue_version"] = cible.name
    brut["provenance_de_l_integration"] = {
        "campagne": proposition["campagne"],
        "nature_de_la_campagne": proposition["nature"],
        "recevabilite": proposition["recevabilite"],
        "catalogue_de_depart": proposition["catalogue_de_depart"],
        "artefact_de_mesures": mesures_chemin.name,
        "artefact_sha256": hashlib.sha256(
            mesures_chemin.read_bytes()
        ).hexdigest(),
        "taches_basculees": [b["tache"] for b in proposition["bascules"]],
        "taches_INCHANGEES": proposition["taches_INCHANGEES"],
        "ce_que_cette_provenance_N_ETABLIT_PAS": (
            "🔴 Que les durees aient ete chronometrees. Elle etablit que CES "
            "octets-la ont produit CE catalogue-la — la reproductibilite, pas "
            "la veracite."
        ),
    }
    cible.mkdir(parents=True, exist_ok=True)
    sortie = cible / "taches.json"
    sortie.write_text(
        json.dumps(brut, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return sortie


def main(argv: list[str] | None = None) -> int:
    analyseur = argparse.ArgumentParser(description=__doc__)
    analyseur.add_argument("--mesures", type=Path, default=MESURES)
    analyseur.add_argument(
        "--catalogue",
        type=Path,
        default=None,
        help="la version de catalogue de depart (defaut : la plus recente)",
    )
    analyseur.add_argument(
        "--vers",
        default=None,
        help="le nom de la NOUVELLE version. Sans lui, rien n est ecrit.",
    )
    analyseur.add_argument(
        "--appliquer",
        action="store_true",
        help=(
            "ecrire le nouveau catalogue. 🔴 DECISION humaine : basculer une "
            "duree de `estime` a `mesure` est une affirmation sur la realite."
        ),
    )
    arguments = analyseur.parse_args(argv)

    versions = sorted(
        (d for d in TACHES.iterdir() if d.is_dir()),
        key=lambda d: d.as_posix(),
    )
    if not versions:
        print(f"[NON TESTE] aucun catalogue sous {TACHES}")
        return 3
    depart = arguments.catalogue or versions[-1]

    try:
        mesures = _charger_mesures(arguments.mesures)
        catalogue = charger_catalogue(depart)
    except (FileNotFoundError, OSError) as erreur:
        print(f"[NON TESTE] {erreur}")
        return 3

    try:
        proposition = proposer(mesures, catalogue)
    except IntegrationRefusee as refus:
        print(f"[REFUS] {refus}")
        return 2

    print(
        f"  campagne {proposition['campagne']} "
        f"({proposition['nature']}, {proposition['recevabilite']})"
    )
    print(f"  catalogue de depart : {proposition['catalogue_de_depart']}")
    for bascule in proposition["bascules"]:
        ref, res = bascule["reference_h"], bascule["residuel_total_h"]
        print(
            f"    {bascule['tache']:26} reference {ref['avant']:6.2f} -> "
            f"{ref['apres']:6.2f} h  [{ref['etat_avant']} -> {ref['etat_apres']}]"
        )
        print(
            f"    {'':26} residuel  {res['avant']:6.2f} -> "
            f"{res['apres']:6.2f} h  [{res['etat_avant']} -> {res['etat_apres']}]"
        )
    for refus in proposition["refus"]:
        print(f"    [REFUSE] {refus['tache']}/{refus['bras']} : {refus['raison']}")
    print(
        f"  taches INCHANGEES, toujours `estime` : "
        f"{len(proposition['taches_INCHANGEES'])}"
    )

    if not proposition["bascules"]:
        print(
            "\n[RIEN A INTEGRER] aucune mesure recevable. ⚠ Ce n est pas une "
            "erreur : c est l etat normal tant qu aucune campagne de TERRAIN "
            "n a eu lieu."
        )
        return 1

    if not arguments.appliquer:
        print(
            "\n⚠ PROPOSITION seulement. Relancer avec --appliquer --vers "
            "<version> pour ecrire un NOUVEAU catalogue. 🔴 L ancien n est "
            "jamais ecrase : une estimation passee doit rester explicable."
        )
        return 0

    if not arguments.vers:
        print("[REFUS] --appliquer exige --vers <version>")
        return 2
    cible = TACHES / arguments.vers
    if cible.exists():
        print(
            f"[REFUS] {cible} existe deja. 🔴 Un catalogue ne s ecrase pas : "
            f"choisir une version neuve."
        )
        return 2
    sortie = ecrire(proposition, depart, cible, arguments.mesures)
    print(f"\n[ECRIT] {sortie.relative_to(RACINE)}")
    print(
        "⚠ Le moteur prend une racine de catalogue en parametre : rien n est "
        "a recompiler. Relancer `simuler_economie.py` et `diagnostiquer.py` "
        "contre la nouvelle version pour voir l effet."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
