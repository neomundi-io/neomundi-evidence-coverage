"""C06 — chronometrer la part MACHINE de la production documentaire assistee.

🔴 Ce que ce banc mesure : le temps **machine** de chaque outil, median sur
plusieurs repetitions, sur un terrain reel.

🔴 Ce qu il ne mesure PAS : le temps residuel assiste, qui vaut
`machine + supervision`. Un humain lance l outil, lit sa sortie et decide. Le
temps machine est un **plancher** du residuel.

## ⚠ Le banc TRAVAILLE SUR UNE COPIE, toujours

Trois des cinq outils du terrain MED **ecrivent** dans le dossier : ils
regenerent les cas, les chiffres et le manifeste. Les lancer sur l archive
reecrirait une archive. Le banc copie donc le terrain dans un repertoire de
travail, et **verifie apres coup que l archive n a pas bouge**.

## ⚠ Aucun contenu de corpus ne sort d ici

Le banc n enregistre que des **durees**, des **decomptes** et des **codes de
retour**. Les sorties des outils sont lues pour leur code, **jamais
enregistrees** : le corpus MED est sous une licence qui interdit la publication
de son texte, et un message d erreur recopie suffirait a en transporter.

Emploi :
    python scripts/chronometrer_machine.py --terrain <chemin> [--verifier]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]

RACINE = Path(__file__).resolve().parents[1]
SORTIE = RACINE / "experimentation" / "c06" / "2026-12-01" / "mesures.json"
REPETITIONS = 5

#: Le terrain MED, declare -- et le moteur n y est PAS lie : un autre terrain
#: s ajoute en declarant ses outils, sans toucher au code.
#:
#: ⚠ L ORDRE compte : le verificateur passe en PREMIER, sur la copie vierge.
#: Lance apres les outils qui ecrivent, il verifierait un dossier regenere.
TERRAIN_MED: tuple[dict[str, str], ...] = (
    {
        "outil": "verifier_dossier.py",
        "argv": "outils/verifier_dossier.py .",
        "tache_assistee": "TACHE-VERIFICATION",
        "ce_qu_il_fait": "rejoue les controles d integrite du dossier",
        "ce_qu_il_ne_fait_pas": (
            "il n etablit ni l origine ni l heure d un evenement, et un humain "
            "doit encore lire les verdicts et decider"
        ),
    },
    {
        "outil": "reconstituer.py",
        "argv": "outils/reconstituer.py",
        "tache_assistee": "TACHE-COLLECTE",
        "ce_qu_il_fait": "reconstitue les cas depuis les registres sources",
        "ce_qu_il_ne_fait_pas": (
            "il ne collecte rien depuis l exterieur : les registres etaient "
            "deja la. La collecte amont reste entierement humaine"
        ),
    },
    {
        "outil": "analyser_signaux.py",
        "argv": "outils/analyser_signaux.py",
        "tache_assistee": "TACHE-STRUCTURATION",
        "ce_qu_il_fait": "produit les chiffres structures du rapport",
        "ce_qu_il_ne_fait_pas": "il ne conclut rien -- il compte",
    },
    {
        "outil": "diagnostic.py",
        "argv": "06_DIAGNOSTIC_SIGNAUX/outils/diagnostic.py",
        "tache_assistee": "TACHE-STRUCTURATION",
        "ce_qu_il_fait": "produit les chiffres du diagnostic des signaux",
        "ce_qu_il_ne_fait_pas": "aucune interpretation",
    },
    {
        "outil": "manifeste.py",
        "argv": "outils/manifeste.py",
        "tache_assistee": "TACHE-CONSOLIDATION",
        "ce_qu_il_fait": "calcule l empreinte de chaque fichier du dossier",
        "ce_qu_il_ne_fait_pas": (
            "une empreinte etablit l integrite d un etat, pas sa justesse ni "
            "la presentabilite du dossier"
        ),
    },
)


def empreinte_du_dossier(racine: Path) -> str:
    """L empreinte de TOUT un dossier : chemins et octets."""
    condensat = hashlib.sha256()
    # 🔴 `key=c.as_posix()`, et non le `Path` nu : `sorted()` sur des `Path`
    # compare par `_str_normcase` -- minuscule sous Windows, sensible a la casse
    # sous POSIX. Ce balayage alimente un ARTEFACT, dont l ordre deviendrait
    # donc dependant de la plateforme. ⚠ `as_posix()` plutot que `.name` parce
    # que le balayage est RECURSIF : trier sur le seul nom melangerait les
    # repertoires. Mesure le 2026-12-02 sur `diagnostiquer.py`.
    for chemin in sorted(racine.rglob("*"), key=lambda c: c.as_posix()):
        if chemin.is_file():
            condensat.update(chemin.relative_to(racine).as_posix().encode())
            condensat.update(chemin.read_bytes())
    return condensat.hexdigest()


def mediane(valeurs: list[float]) -> float:
    ordonnees = sorted(valeurs)
    milieu = len(ordonnees) // 2
    if len(ordonnees) % 2:
        return ordonnees[milieu]
    return (ordonnees[milieu - 1] + ordonnees[milieu]) / 2


def main() -> int:
    analyseur = argparse.ArgumentParser(description=__doc__)
    analyseur.add_argument(
        "--terrain",
        type=Path,
        help="Racine du terrain experimental (le dossier MED, par exemple).",
    )
    analyseur.add_argument(
        "--verifier",
        action="store_true",
        help=(
            "Ne rien ecrire : recharger l artefact archive et le controler. "
            "⚠ Ne rejoue PAS les durees -- une duree n est pas reproductible a "
            "l identique, et exiger l egalite ferait rougir la CI a chaque "
            "variation de charge de la machine."
        ),
    )
    arguments = analyseur.parse_args()

    if arguments.verifier:
        from neomundi_coverage.experimentation import charger

        if not SORTIE.is_file():
            print(f"🔴 ABSENT : {SORTIE.relative_to(RACINE)}")
            return 2
        protocole = charger(SORTIE.parent)
        decomptes = protocole.decomptes()
        for cle, valeur in decomptes.items():
            print(f"  {cle:22} {valeur}")
        # 🔴 Le controle qui compte : la porte anti-fuite a bien ETE franchie,
        # et le protocole DIT ce qui lui manque.
        if not protocole.reste_a_mesurer:
            print("🔴 le protocole ne declare aucun manque")
            return 1
        print(f"\n🟢 ARTEFACT VALIDE : {SORTIE.relative_to(RACINE)}")
        return 0

    if arguments.terrain is None:
        print("🔴 --terrain est requis hors mode --verifier")
        return 2
    terrain = arguments.terrain.resolve()
    if not terrain.is_dir():
        print(f"🔴 terrain absent : {terrain}")
        return 2

    avant = empreinte_du_dossier(terrain)
    fichiers = sum(1 for p in terrain.rglob("*") if p.is_file())
    print(f"terrain  : {terrain.name}  ({fichiers} fichiers)")
    print(f"empreinte: {avant[:32]}…")

    travail = Path(tempfile.mkdtemp(prefix="c06-"))
    copie = travail / terrain.name
    shutil.copytree(terrain, copie)
    print(f"copie    : {copie}")
    print()

    mesures: list[dict[str, object]] = []
    for entree in TERRAIN_MED:
        argv = entree["argv"].split()
        if not (copie / argv[0]).is_file():
            print(f"  ABSENT  {entree['outil']}")
            continue
        durees: list[float] = []
        codes: list[int] = []
        for _ in range(REPETITIONS):
            debut = time.perf_counter()
            # ⚠ `capture_output` est la pour que la sortie n aille pas polluer
            # le journal -- elle n est JAMAIS enregistree.
            fin = subprocess.run(
                [sys.executable, *argv],
                cwd=copie,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            durees.append(time.perf_counter() - debut)
            codes.append(fin.returncode)
        stable = len(set(codes)) == 1
        mesures.append(
            {
                "outil": entree["outil"],
                "tache_assistee": entree["tache_assistee"],
                "bras": "assiste",
                "composante": "machine",
                "repetitions": REPETITIONS,
                "mediane_s": round(mediane(durees), 3),
                "min_s": round(min(durees), 3),
                "max_s": round(max(durees), 3),
                "code_de_retour": codes[0] if stable else None,
                "code_stable": stable,
                "etat": "mesure",
                "ce_qu_il_fait": entree["ce_qu_il_fait"],
                "ce_qu_il_ne_fait_pas": entree["ce_qu_il_ne_fait_pas"],
            }
        )
        marque = "OK  " if stable and codes[0] == 0 else "⚠   "
        print(
            f"  {marque}{entree['outil']:26} mediane {mediane(durees):7.3f} s  "
            f"[{min(durees):.3f}–{max(durees):.3f}]  code="
            f"{codes[0] if stable else codes}"
        )

    apres = empreinte_du_dossier(terrain)
    shutil.rmtree(travail, ignore_errors=True)
    print()
    if avant != apres:
        print("🔴 L ARCHIVE A BOUGE pendant le banc. Rien n est enregistre.")
        return 1
    print("🟢 archive d origine INTACTE -- empreinte identique avant et apres")

    total = sum(float(m["mediane_s"]) for m in mesures)  # type: ignore[arg-type]
    document = {
        "document": "mesures-c06",
        "schema_version": 1,
        "protocole_version": "2026-12-01",
        "terrain": "MED -- 16 reponses classees incorrectes, 2026-11-07",
        "ce_que_ce_fichier_est": (
            "Le temps MACHINE de chaque outil de production documentaire "
            "assistee, median sur 5 repetitions, sur un terrain reel."
        ),
        "ce_que_ce_fichier_N_EST_PAS": [
            "🔴 Ce n est PAS le temps residuel assiste. Le residuel vaut "
            "`machine + supervision`, et la supervision n est pas mesuree. Le "
            "temps machine est un PLANCHER du residuel.",
            "🔴 Ce n est PAS le temps de reference manuel. Celui-la exige qu un "
            "humain produise la meme documentation a la main, chronometre.",
            "⚠ AUCUN contenu du corpus n est ici : ni question, ni choix, ni "
            "etiquette de reference. Le jeu de donnees amont en interdit la "
            "publication, et le schema est ferme et type pour l empecher.",
        ],
        "le_resultat_le_plus_UTILE_de_ce_lot": (
            f"🔴 La chaine automatisee entiere tourne en {total:.3f} s, contre "
            "180 s de residuel SUPPOSE pour la seule verification -- un facteur "
            f"d environ {180 / max(total, 0.001):.0f}. Le residuel assiste est "
            "donc presque entierement de la SUPERVISION HUMAINE, pas du temps "
            "machine. ⚠ C est un resultat NEGATIF, et c est le plus utile : "
            "mesurer la machine ne dira presque rien de l economie, et le "
            "savoir evite de construire l instrument qui ne mesure pas ce qui "
            "compte."
        ),
        "terrain_mesure": {
            "fichiers": fichiers,
            "empreinte_sha256": avant,
            "archive_intacte": True,
        },
        "machine": {
            "plateforme": platform.platform(),
            "python": platform.python_version(),
            "remarque": (
                "⚠ Une duree machine depend de la MACHINE. Elle n est "
                "comparable qu a elle-meme, sur ce materiel, et doit etre "
                "rejouee ailleurs avant toute generalisation."
            ),
        },
        "total_machine_s": round(total, 3),
        "mesures": mesures,
        "reste_a_mesurer": [
            {
                "duree": "reference",
                "bras": "manuel",
                "pourquoi": (
                    "il faut qu un humain produise la MEME documentation a la "
                    "main, chronometre, a qualite et perimetre equivalents. "
                    "Aucun script ne peut le faire a sa place."
                ),
            },
            {
                "duree": "residuel_total",
                "bras": "assiste",
                "pourquoi": (
                    "la composante SUPERVISION manque : lire la sortie des "
                    "outils, arbitrer, corriger. Le temps machine est mesure, "
                    "la supervision ne l est pas."
                ),
            },
            {
                "duree": "residuel_partiel",
                "bras": "assiste",
                "pourquoi": (
                    "meme manque, et c est le cas le PLUS FREQUENT -- quatorze "
                    "exigences sur trente sont partiellement couvertes."
                ),
            },
        ],
        "limites": [
            "🔴 Un seul terrain, un seul operateur, une seule machine. Une "
            "duree machine mesuree ici n est comparable qu a elle-meme.",
            "⚠ `verifier_dossier.py` rend le code 1 sur ce terrain : le "
            "manifeste du dossier couvre 73 fichiers et 9 fichiers du "
            "sous-dossier de diagnostic ne sont pas inventories. Aucun fichier "
            "manquant, aucune empreinte divergente -- un inventaire incomplet. "
            "La duree reste valide ; le verdict du terrain, non.",
            "⚠ Les cinq outils ne couvrent que quatre des sept taches du "
            "catalogue. `TACHE-MAINTENANCE`, `TACHE-PREPARATION-AUDIT` et "
            "`TACHE-PRESENTATION` n ont aucun outil sur ce terrain.",
        ],
    }
    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    SORTIE.write_text(
        json.dumps(document, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(f"\n  total machine : {total:.3f} s")
    print(f"  ecrit : {SORTIE.relative_to(RACINE)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
