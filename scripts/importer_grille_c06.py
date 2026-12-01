"""C06 — importer une grille chronometree remplie, SANS changer l architecture.

## 🔴 Ce que cet import prouve avant que la donnee existe

Le modele attend des mesures. Ce script montre que le **chemin** fonctionne :
une grille remplie entre, les durees basculent de `estime` a `mesure`, duree
par duree, et aucun artefact n est restructure.

🟢 **Il est donc testable aujourd hui**, sur une grille synthetique -- et le
test dit explicitement que ses durees ne sont PAS des mesures.

⚠ Eprouver un chemin d import APRES avoir recu les donnees, c est decouvrir ses
defauts quand la donnee est rare et chere. Avant, c est gratuit.

## Ce que l import REFUSE

| refus | pourquoi |
|---|---|
| une duree **vide** | une case vide est une information : elle reste `estime` |
| `equivalence_tenue` a **non** | l ecart de temps ne mesure alors PAS un gain |
| un **bras** inconnu | le domaine est ferme |
| une **tache** inconnue du catalogue | elle ne se rattacherait a rien |
| moins de **trois** seances pour une duree | une mesure sans etendue n est qu une observation |
| un **nom de personne** en clair | la grille porte des durees, pas des identites |
| une colonne **inconnue** | une colonne ajoutee a la main porte souvent du contenu |

🔴 **Et il ne touche JAMAIS au catalogue.** Il produit un artefact de mesures ;
basculer une duree du catalogue de `estime` a `mesure` reste une **operation
humaine**, parce que c est une affirmation sur la realite.

## ⚠ Ce que l import ne peut pas verifier

Qu une duree saisie a bien ete chronometree. Un operateur qui remplirait la
grille de memoire produirait des `mesure` fausses, et aucun controle mecanique
ne les distinguerait. 🔴 C est la limite propre a toute donnee declarative, et
le protocole la nomme : « une case vide est une information ; une case remplie
de memoire est une FAUSSE MESURE ».
"""

from __future__ import annotations

import argparse
import csv
import json
import statistics
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]

RACINE = Path(__file__).resolve().parents[1]
TACHES = RACINE / "economie" / "taches" / "2026-12-01"
SORTIE = RACINE / "experimentation" / "c06" / "2026-12-01" / "mesures-humaines.json"

#: Les colonnes attendues. 🔴 Domaine FERME : une colonne inconnue est
#: refusee, parce qu une colonne ajoutee a la main porte souvent du contenu.
COLONNES: tuple[str, ...] = (
    "date",
    "operateur",
    "exigence",
    "tache",
    "bras",
    "unite",
    "exigences_du_perimetre",
    "humain_actif_min",
    "ecoule_min",
    "machine_s",
    "equivalence_tenue",
    "elements_attendus",
    "elements_produits",
    "ordre_des_bras",
    "incident",
    "remarque",
)

BRAS: tuple[str, ...] = ("manuel", "assiste")

#: 🔴 Le minimum de seances pour qu une duree se declare `mesure`.
#: ⚠ Une mesure sans etendue n est qu une observation -- c est la meme regle
#: que le chargeur du protocole applique aux repetitions machine.
SEANCES_MINIMALES = 3

#: ⚠ Un identifiant d operateur, pas un nom. Un prenom suivi d un nom de
#: famille est refuse : la grille peut circuler, une identite non.
LONGUEUR_OPERATEUR_MAX = 24


class ImportRefuse(Exception):
    """La grille ne se tient pas, ou elle porte ce qu elle ne doit pas porter."""


def _exiger(condition: bool, message: str) -> None:
    if not condition:
        raise ImportRefuse(message)


def lire(chemin: Path) -> list[dict[str, str]]:
    """Lire la grille, en tolerant l entete de consignes qui la precede."""
    _exiger(chemin.is_file(), f"grille absente : {chemin}")
    octets = chemin.read_bytes()
    # ⚠ Une feuille exportee par Google Sheets porte souvent un BOM.
    texte = octets.decode("utf-8-sig")
    # Le separateur : la grille deposee emploie la virgule, mais une feuille
    # re-exportee peut employer le point-virgule. 🔴 On le DETECTE, on ne le
    # suppose pas -- un separateur suppose coupe la prose au mauvais endroit.
    premiere = next(
        (x for x in texte.splitlines() if x.startswith("date")), ""
    )
    _exiger(
        bool(premiere),
        f"{chemin.name} : aucune ligne d entete commencant par `date`. "
        "⚠ La grille porte des lignes de consigne avant l entete, et l import "
        "les saute -- mais il lui faut l entete pour savoir ou commencer.",
    )
    separateur = ";" if premiere.count(";") > premiere.count(",") else ","
    depart = texte.index(premiere)
    lecteur = csv.DictReader(texte[depart:].splitlines(), delimiter=separateur)
    colonnes = tuple(x.strip() for x in (lecteur.fieldnames or []))
    inconnues = [x for x in colonnes if x and x not in COLONNES]
    _exiger(
        not inconnues,
        f"{chemin.name} : colonnes inconnues {inconnues}. 🔴 Le domaine est "
        "ferme : une colonne ajoutee a la main porte souvent du contenu, et un "
        "artefact de mesure doit pouvoir circuler.",
    )
    manquantes = [x for x in COLONNES if x not in colonnes]
    _exiger(
        not manquantes,
        f"{chemin.name} : colonnes manquantes {manquantes}",
    )
    return [dict(x) for x in lecteur]


def _duree(valeur: str) -> float | None:
    """Une duree en minutes, ou `None` si la case est VIDE.

    🔴 Une case vide est une INFORMATION : la duree reste `estime`. Elle ne
    vaut jamais zero.
    """
    brut = (valeur or "").strip().replace(",", ".")
    if not brut:
        return None
    try:
        nombre = float(brut)
    except ValueError as erreur:
        msg = f"duree illisible : {valeur!r}"
        raise ImportRefuse(msg) from erreur
    _exiger(nombre >= 0, f"duree negative : {valeur!r}")
    return nombre


def importer(grille: Path, source: str) -> dict[str, Any]:
    """Transformer une grille remplie en artefact de mesures humaines."""
    from neomundi_coverage.economie import charger_catalogue

    catalogue = charger_catalogue(TACHES)
    taches_connues = {t.identifiant: t for t in catalogue.taches}

    lignes = lire(grille)
    _exiger(bool(lignes), f"{grille.name} ne porte aucune ligne de donnee")

    retenues: list[dict[str, Any]] = []
    ecartees: list[dict[str, str]] = []
    for numero, ligne in enumerate(lignes, start=1):
        tache = (ligne.get("tache") or "").strip()
        bras = (ligne.get("bras") or "").strip()
        if not tache and not bras:
            continue  # ligne vide de la feuille
        _exiger(
            tache in taches_connues,
            f"ligne {numero} : tache {tache!r} inconnue du catalogue "
            f"({catalogue.version}). Elle ne se rattacherait a rien.",
        )
        _exiger(
            bras in BRAS,
            f"ligne {numero} : bras {bras!r} hors du domaine ferme "
            f"({', '.join(BRAS)})",
        )
        operateur = (ligne.get("operateur") or "").strip()
        _exiger(
            len(operateur) <= LONGUEUR_OPERATEUR_MAX,
            f"ligne {numero} : `operateur` fait {len(operateur)} caracteres. "
            "🔴 Un identifiant de ROLE suffit : la grille peut circuler, une "
            "identite non.",
        )
        _exiger(
            " " not in operateur,
            f"ligne {numero} : `operateur` contient une espace ({operateur!r}). "
            "⚠ Un prenom suivi d un nom est une identite ; un identifiant de "
            "role n en est pas une.",
        )

        actif = _duree(ligne.get("humain_actif_min", ""))
        ecoule = _duree(ligne.get("ecoule_min", ""))
        equivalence = (ligne.get("equivalence_tenue") or "").strip().lower()

        if actif is None:
            ecartees.append(
                {
                    "ligne": str(numero),
                    "tache": tache,
                    "bras": bras,
                    "raison": (
                        "`humain_actif_min` est vide. 🔴 Une case vide est une "
                        "information : la duree reste `estime`."
                    ),
                }
            )
            continue
        if equivalence not in ("oui", "o", "yes", "true", "1"):
            ecartees.append(
                {
                    "ligne": str(numero),
                    "tache": tache,
                    "bras": bras,
                    "raison": (
                        f"`equivalence_tenue` vaut {equivalence!r}. 🔴 Si les "
                        "deux bras n ont pas produit l equivalent, l ecart de "
                        "temps ne mesure PAS un gain."
                    ),
                }
            )
            continue
        if ecoule is not None:
            _exiger(
                ecoule >= actif,
                f"ligne {numero} : ecoule ({ecoule}) < actif ({actif}). 🔴 Le "
                "temps ECOULE majore le temps ACTIF par definition : l ecart "
                "est l attente.",
            )

        retenues.append(
            {
                "tache": tache,
                "bras": bras,
                "exigence": (ligne.get("exigence") or "").strip(),
                "operateur": operateur,
                "humain_actif_min": actif,
                "ecoule_min": ecoule,
                "machine_s": _duree(ligne.get("machine_s", "")),
                "incident": bool((ligne.get("incident") or "").strip()),
            }
        )

    # Regrouper par (tache, bras) et ne declarer `mesure` qu avec assez de
    # seances. 🔴 Une mesure sans etendue n est qu une observation.
    groupes: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for ligne in retenues:
        groupes[(str(ligne["tache"]), str(ligne["bras"]))].append(ligne)

    mesures: list[dict[str, Any]] = []
    insuffisantes: list[dict[str, Any]] = []
    for (tache, bras), entrees in sorted(groupes.items()):
        valeurs = [float(x["humain_actif_min"]) for x in entrees]
        bloc = {
            "outil": f"{tache}::{bras}",
            "tache_assistee": tache,
            "bras": bras,
            "composante": "humain_actif",
            "repetitions": len(valeurs),
            "mediane_s": round(statistics.median(valeurs) * 60, 3),
            "min_s": round(min(valeurs) * 60, 3),
            "max_s": round(max(valeurs) * 60, 3),
            "code_de_retour": 0,
            "code_stable": True,
            "etat": "mesure" if len(valeurs) >= SEANCES_MINIMALES else "declare",
            "ce_qu_il_fait": f"temps humain actif chronometre, bras {bras}",
            "ce_qu_il_ne_fait_pas": (
                "il ne dit pas si la duree a REELLEMENT ete chronometree -- "
                "une grille remplie de memoire produit la meme forme"
            ),
        }
        if len(valeurs) < SEANCES_MINIMALES:
            insuffisantes.append(
                {
                    "tache": tache,
                    "bras": bras,
                    "seances": len(valeurs),
                    "raison": (
                        f"{len(valeurs)} seance(s) sur {SEANCES_MINIMALES} "
                        "requises. 🔴 Declaree `declare` et non `mesure` : une "
                        "mesure sans etendue n est qu une observation."
                    ),
                }
            )
        mesures.append(bloc)

    _exiger(
        bool(mesures),
        f"{grille.name} : aucune ligne retenue. {len(ecartees)} ecartee(s) -- "
        "et chacune dit pourquoi.",
    )

    return {
        "document": "mesures-humaines-c06",
        "schema_version": 1,
        "protocole_version": "2026-12-01",
        "terrain": source,
        "ce_que_ce_fichier_est": (
            "Le temps HUMAIN ACTIF chronometre, par tache et par bras, importe "
            "d une grille de collecte remplie."
        ),
        "ce_que_ce_fichier_N_EST_PAS": [
            "🔴 Ce n est PAS le catalogue des taches. Basculer une duree du "
            "catalogue de `estime` a `mesure` reste une OPERATION HUMAINE : "
            "c est une affirmation sur la realite, pas un effet de bord d un "
            "import.",
            "⚠ Ce n est pas une preuve que les durees ont ete chronometrees. "
            "Une grille remplie de memoire produit exactement la meme forme, "
            "et aucun controle mecanique ne les distingue.",
        ],
        "decomptes": {
            "lignes_lues": len(lignes),
            "lignes_retenues": len(retenues),
            "lignes_ecartees": len(ecartees),
            "couples_tache_bras": len(mesures),
            "couples_insuffisants": len(insuffisantes),
            "seances_minimales": SEANCES_MINIMALES,
        },
        "mesures": mesures,
        "lignes_ecartees": ecartees,
        "couples_insuffisants": insuffisantes,
        "reste_a_mesurer": [
            {
                "duree": "reference",
                "bras": "manuel",
                "composante": "ecoule",
                "pourquoi": (
                    "le delai de bout en bout de la production manuelle, "
                    "attentes comprises -- il ne coute rien et il decale une "
                    "date."
                ),
            }
        ],
        "limites": [
            f"🔴 {len(ecartees)} ligne(s) ecartee(s), chacune avec sa raison. "
            "Une case vide reste `estime` : elle ne vaut jamais zero.",
            "🔴 L import ne touche JAMAIS au catalogue des taches.",
            "⚠ Un couple tache x bras sous le minimum de seances sort "
            "`declare`, pas `mesure`.",
        ],
    }


def main() -> int:
    analyseur = argparse.ArgumentParser(description=__doc__)
    analyseur.add_argument("--grille", type=Path, required=True)
    analyseur.add_argument(
        "--source",
        default="grille de collecte remplie",
        help="Le terrain d ou vient la grille. ⚠ Jamais un nom de personne.",
    )
    analyseur.add_argument("--ecrire", action="store_true")
    arguments = analyseur.parse_args()

    document = importer(arguments.grille, arguments.source)
    decomptes = document["decomptes"]
    for cle, valeur in decomptes.items():  # type: ignore[union-attr]
        print(f"  {cle:26} {valeur}")
    for bloc in document["mesures"]:  # type: ignore[union-attr]
        print(
            f"    {bloc['outil']:44} {bloc['repetitions']} seance(s) "
            f"mediane {bloc['mediane_s'] / 60:.1f} min  [{bloc['etat']}]"
        )
    if document["lignes_ecartees"]:  # type: ignore[index]
        print("\n  lignes ECARTEES :")
        for x in document["lignes_ecartees"][:5]:  # type: ignore[index]
            print(f"    ligne {x['ligne']} {x['tache']}/{x['bras']} : {x['raison'][:88]}")

    if not arguments.ecrire:
        print("\n⚠ Rien n a ete ecrit. Relancer avec --ecrire pour archiver.")
        return 0
    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    SORTIE.write_text(
        json.dumps(document, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(f"\necrit : {SORTIE.relative_to(RACINE)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
