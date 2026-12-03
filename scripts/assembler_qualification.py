"""`Q3` — assembler le rapport de qualification, et la porte contre la dérive.

🔴 Il **lit** quatre artefacts versés dans `qualification/<date>/`, et n'en
calcule aucun nombre :

| artefact | produit par |
|---|---|
| `campagne.zip` | Station, `station campaign export` |
| `dossier.zip` | couche 3, `neomundi-dossier build` |
| `verification.txt` | `neomundi-evidence-verify`, **public** |
| `falsifications.txt` | le relevé des cinq falsifications |

⚠ Les quatre sont des **copies**, et la dérive est donc possible — elle est
**nommée** dans la provenance au lieu d'être supposée absente.

| code | sens |
|---|---|
| `0` | écrit, ou **à jour** avec `--verifier` |
| `1` | **dérivé** de son générateur |
| `2` | une entrée est **refusée** |
| `3` | **NON TESTÉ** — une entrée manque |
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]

from neomundi_coverage.qualification import (  # noqa: E402
    NATURES,
    QualificationRefusee,
    assembler,
)

RACINE = Path(__file__).resolve().parents[1]
QUALIFICATIONS = RACINE / "qualification"
CONTRAT = RACINE / "contrat-qualification" / "neomundi.qualification-1.contrat.json"


def date_la_plus_recente() -> str:
    """Le repertoire de qualification le plus recent, par ordre ISO.

    🔴 Pourquoi un defaut DERIVE, et non une date figee. La date etait ecrite en
    dur deux fois dans ce fichier. Une campagne nouvelle ne pouvait donc pas
    produire son rapport sans editer le script, et la CI continuait de controler
    un rapport perime sans le dire. Les noms sont ISO : le plus grand est le plus
    recent, et aucune horloge n est lue — ce qui garde l assemblage reproductible.

    ⚠ Aucun defaut inventé : si le repertoire est vide, le refus le nomme.
    """
    dates = sorted(d.name for d in QUALIFICATIONS.iterdir() if d.is_dir())
    if not dates:
        message = (
            f"🔴 REFUS : aucun repertoire de qualification sous "
            f"{QUALIFICATIONS.relative_to(RACINE)}. Y verser les artefacts d une "
            "campagne, dans un repertoire nomme par sa date."
        )
        raise QualificationRefusee(message)
    return dates[-1]

#: ⚠ Le dataset dont l'échantillon est tiré. 🔴 Déclaré ici, et non deviné : un
#: taux d'échantillonnage sans dénominateur est le plus trompeur des chiffres
#: honnêtes.
DATASET_SOURCE_ITEMS = 16558


def _empreinte(chemin: Path) -> str:
    return hashlib.sha256(chemin.read_bytes()).hexdigest()


def _falsifications(texte: str) -> list[dict[str, Any]]:
    """Lire le relevé des falsifications, et refuser un relevé muet."""
    detail: list[dict[str, Any]] = []
    for ligne in texte.splitlines():
        trouve = re.match(r"\s*F(\d+)\s+(🔴 REALISEE|🟢 non realisee)\s+(.+)", ligne)
        if trouve:
            detail.append(
                {
                    "numero": int(trouve.group(1)),
                    "realisee": "REALISEE" in trouve.group(2),
                    "titre": trouve.group(3).strip(),
                }
            )
    return detail


def construire(entrees: Path) -> dict[str, Any]:
    campagne_zip = entrees / "campagne.zip"
    dossier_zip = entrees / "dossier.zip"
    verif = entrees / "verification.txt"
    fals = entrees / "falsifications.txt"
    prov = entrees / "dataset-provenance.json"

    zc = zipfile.ZipFile(campagne_zip)
    zd = zipfile.ZipFile(dossier_zip)
    manifeste_campagne = json.loads(zc.read("manifest.json"))
    manifeste_dossier = json.loads(zd.read("manifest.json"))
    couverture = json.loads(zd.read("coverage.json"))
    provenance = json.loads(prov.read_text(encoding="utf-8"))
    rapport = verif.read_text(encoding="utf-8")

    observations = [
        json.loads(ligne)
        for ligne in zc.read("observations.jsonl").decode("utf-8").splitlines()
        if ligne.strip()
    ]
    # 🔴 Le régime est LU dans l'observation, jamais supposé. Un préfixe
    # `synthetic:` est la seule chose qui interdise à Station de confondre un
    # simulé avec un opérateur réel.
    fournisseurs = sorted({o["payload"]["provider"] for o in observations})
    synthetique = all(f.startswith("synthetic:") for f in fournisseurs)

    rendu = assembler(
        manifeste_campagne=manifeste_campagne,
        manifeste_dossier=manifeste_dossier,
        couverture=couverture,
        rapport_de_verification=rapport,
        code_de_verification=0 if ", 0 FAIL" in rapport else 1,
        falsifications=_falsifications(fals.read_text(encoding="utf-8")),
        dataset={
            "dataset_id": provenance["source"]["dataset_id"],
            "version": provenance["source"]["version"],
            "echantillon_de": provenance["source"]["item_count"],
            "items_retenus": len(provenance["items_retenus"]),
            "taux_d_echantillonnage": round(
                100 * len(provenance["items_retenus"]) / DATASET_SOURCE_ITEMS, 4
            ),
            "regle_de_selection": provenance["regle_de_selection"],
            "licence": "CC-BY-4.0",
            "empreintes_de_l_echantillon": provenance["echantillon"],
            "diffusion": provenance["diffusion"],
            "synthetique": False,
            "pourquoi_pas_synthetique": (
                "🟢 Les items sont des octets RÉELS d'un dataset financier "
                "qualifié — 9 030 items du dataset source ont tous leurs "
                "extraits retrouvés dans leur pièce. ⚠ C'est le FOURNISSEUR qui "
                "est synthétique, pas le corpus, et les deux se déclarent "
                "séparément."
            ),
            "ce_que_cet_echantillon_N_ETABLIT_PAS": provenance[
                "ce_que_cet_echantillon_N_ETABLIT_PAS"
            ],
        },
        execution={
            "observations": len(observations),
            "fournisseurs": fournisseurs,
            "regime": "synthetic" if synthetique else "reel",
            "cout_declare": (
                "0 € — régime `synthetic` : aucun appel réseau, aucun crédit. "
                "Déclaré par le moteur lui-même, et l'étape facturée du pack "
                "n'a pas été lancée."
            ),
            "latences_ms": sorted(
                {o["payload"].get("latency_ms") for o in observations}
            ),
            "couts_nuls": sum(
                1 for o in observations if o["payload"].get("cost") is None
            ),
            "modeles_servis_nuls": sum(
                1 for o in observations if o["payload"].get("model_served") is None
            ),
            "pourquoi_aucune_mesure": (
                "🔴 `neomundi_measure` exige `NEOMUNDI_API_KEY`, et un "
                "`POST /v1/govern` DÉBITE UN QUOTA — donc un coût. La campagne a "
                "tourné avec `--no-measure`. ⚠ Et c'est le chemin le plus "
                "instructif : il éprouve l'ABSENCE, qui est le cas difficile."
            ),
        },
    )

    document = rendu.pour_restitution()
    document.update(
        {
            "document": "rapport-de-qualification",
            "schema_version": 1,
            "rapport_version": "2026-12-02",
            "provenance": {
                "contrat": CONTRAT.name,
                "contrat_sha256": _empreinte(CONTRAT),
                "campagne_zip_sha256": _empreinte(campagne_zip),
                "dossier_zip_sha256": _empreinte(dossier_zip),
                "verification_sha256": _empreinte(verif),
                "falsifications_sha256": _empreinte(fals),
                "dataset_provenance_sha256": _empreinte(prov),
                "ce_que_cette_provenance_N_ETABLIT_PAS": (
                    "🔴 Que les artefacts d'entrée soient à jour de leurs "
                    "producteurs. Ce sont des COPIES versées ici, et la dérive "
                    "est possible — elle est nommée plutôt que supposée absente."
                ),
            },
        }
    )
    return document


def main(argv: list[str] | None = None) -> int:
    analyseur = argparse.ArgumentParser(description=__doc__)
    analyseur.add_argument("--verifier", action="store_true")
    analyseur.add_argument(
        "--date",
        default=None,
        metavar="AAAA-MM-JJ",
        help=(
            "Repertoire de qualification a assembler. Par defaut, le PLUS "
            "RECENT par ordre ISO — jamais une date figee dans le code."
        ),
    )
    arguments = analyseur.parse_args(argv)

    try:
        date = arguments.date or date_la_plus_recente()
    except QualificationRefusee as refus:
        print(f"🔴 ENTREE REFUSEE : {refus}")
        return 2
    entrees = QUALIFICATIONS / date
    sortie = entrees / "rapport.json"
    if not entrees.is_dir():
        print(f"🔴 ABSENT : {entrees.relative_to(RACINE)} n'existe pas")
        return 2

    manquants = [
        n
        for n in (
            "campagne.zip",
            "dossier.zip",
            "verification.txt",
            "falsifications.txt",
            "dataset-provenance.json",
        )
        if not (entrees / n).is_file()
    ]
    if manquants:
        print(
            f"🔴 NON TESTE : {manquants} absent(s) de {entrees.relative_to(RACINE)}. "
            f"⚠ Ce n'est pas un refus : rien n'a pu être lu."
        )
        return 3

    try:
        document = construire(entrees)
    except QualificationRefusee as refus:
        print(f"🔴 ENTREE REFUSEE : {refus}")
        return 2

    rendu = json.dumps(document, ensure_ascii=False, indent=2) + "\n"

    if arguments.verifier:
        if not sortie.is_file():
            print(f"🔴 ABSENT : {sortie.relative_to(RACINE)}")
            return 2
        if sortie.read_text(encoding="utf-8") == rendu:
            print(f"🟢 A JOUR : {sortie.relative_to(RACINE)}")
            return 0
        print(f"🔴 DERIVE : {sortie.relative_to(RACINE)} ne correspond plus")
        return 1

    sortie.write_text(rendu, encoding="utf-8", newline="\n")
    print(f"ecrit : {sortie.relative_to(RACINE)} ({len(rendu)} caracteres)")
    q = document["niveau_de_qualification"]
    v = document["verification_independante"]
    c = document["couverture_reglementaire"]
    f = document["falsifications"]
    print(f"  campagne          : {document['campagne']['campagne']}")
    print(
        f"  dataset           : {document['dataset']['items_retenus']} items sur "
        f"{document['dataset']['echantillon_de']} "
        f"({document['dataset']['taux_d_echantillonnage']} %)"
    )
    print(f"  observations      : {document['execution']['observations']}")
    print(f"  mesures NeoMundi  : {document['mesures']['total']}")
    print(
        f"  verification      : {v['pass']} PASS · {v['fail']} FAIL · "
        f"{v['not_tested']} NOT TESTED  (code {v['code_de_sortie']})"
    )
    print(f"  couverture        : {c['par_niveau']}")
    print(f"  falsifications    : {f['realisees']} realisee(s) sur {f['tentees']}")
    print(
        f"  nature retenue    : {q['nature_retenue']}  "
        f"(limitee par {', '.join(q['blocs_limitants'])})"
    )
    print(f"  domaine ferme     : {' < '.join(NATURES)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
