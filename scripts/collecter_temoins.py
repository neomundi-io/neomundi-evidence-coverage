"""Collecter les TEMOINS des capacites NeoMundi -- operation humaine.

## 🔴 Pourquoi des temoins copies, et pas des references

Le lot `C02` a une porte : **aucune capacite comptabilisee sans temoin
tracable**. Une porte declarative ne tient pas. Si un temoin n etait qu une
chaine -- « depot X, commit Y, chemin Z » --, rien ici ne pourrait verifier
qu il resout, et le registre compterait des capacites dont le temoin a disparu.

Les temoins sont donc **copies a l octet**, avec leur empreinte, et le
chargeur du registre **refuse** une capacite dont le temoin ne resout pas.

| temoin | ce qu il etablit | d ou il vient |
|---|---|---|
| contrat RGC **servi** | les champs de mesure reellement produits | `neomundi-evidence-dossiers`, copie du contrat servi |
| contrat `govern-rest` **servi** | la surface REST reellement servie | idem ; 🔴 son sha256 est l `ETag` releve en production le 2026-11-28 |
| index des cas de **conformite** | ce que le verificateur accepte et refuse, cas par cas | `neomundi-evidence-public`, `conformance/expected/` |

## Ce que ce script NE fait pas

Il ne juge aucune capacite. Il copie des artefacts et fabrique un index. La
liste des capacites et leur rattachement a un temoin sont un **jugement**, et
ils vivent dans `capacites/.../capacites.json`, ecrit a la main et relu.

## Usage

    python scripts/collecter_temoins.py \\
        --dossiers /chemin/vers/neomundi-evidence-dossiers \\
        --evidence-public /chemin/vers/neomundi-evidence-public

Codes de sortie :

| code | sens |
|---|---|
| `0` | temoins collectes |
| `3` | une source est illisible -- **NON TESTE**, et ce n est pas un accord |
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

if hasattr(sys.stdout, "reconfigure"):
    # 🔴 COV-001 : la console Windows est en cp1252 et les emoji la font lever.
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

RACINE = Path(__file__).resolve().parents[1]
TEMOINS = RACINE / "temoins"

#: Les contrats SERVIS a copier, depuis le depot de la couche 3 qui les
#: conserve a l octet. ⚠ « servi » n est pas « publie » : un contrat publie
#: dans un depot peut differer de celui que l API rend, et c est `EVPACK-007`.
CONTRATS = {
    "rgc-0.1.0.servi.json": "schemas/_rgc-0.1.0.servi.json",
    "govern-rest-1.0.servi.json": "schemas/_govern-rest-1.0.servi.json",
}

#: Le prefixe des attendus de conformite dans le depot du verificateur.
PREFIXE_CONFORMITE = "conformance/expected/"


class CollecteRefusee(Exception):
    """Une source est illisible. Ce n est pas un accord."""


def _git(depot: Path, *arguments: str) -> bytes | None:
    try:
        acheve = subprocess.run(
            ["git", "-C", str(depot), *arguments], capture_output=True, check=False
        )
    except OSError:
        return None
    return acheve.stdout if acheve.returncode == 0 else None


def _commit(depot: Path, ref: str) -> str | None:
    sortie = _git(depot, "rev-parse", ref)
    return sortie.decode().strip() if sortie else None


def _empreinte(octets: bytes) -> str:
    return hashlib.sha256(octets).hexdigest()


def _copier_contrats(depot: Path, ref: str) -> list[dict[str, Any]]:
    """Copier les contrats servis, et declarer ce qui a ete copie."""
    copies: list[dict[str, Any]] = []
    for nom, chemin in CONTRATS.items():
        octets = _git(depot, "show", f"{ref}:{chemin}")
        if octets is None:
            msg = f"{chemin} illisible a {ref} dans {depot}"
            raise CollecteRefusee(msg)
        (TEMOINS / nom).write_bytes(octets)
        copies.append(
            {
                "fichier": nom,
                "chemin_source": chemin,
                "octets": len(octets),
                "sha256": _empreinte(octets),
            }
        )
    return copies


def _index_de_conformite(depot: Path, ref: str) -> dict[str, Any]:
    """L index des cas de conformite : identifiant, famille, verdict attendu.

    🔴 Un INDEX, pas une copie des fixtures. Les archives d epreuve pesent des
    dizaines de mega-octets et appartiennent au depot du verificateur ; les
    recopier ici en ferait une seconde source qui divergerait. Ce qui est
    necessaire au registre, c est de pouvoir etablir qu un cas EXISTE et ce
    qu il attend.
    """
    liste = _git(depot, "ls-tree", "-r", "--name-only", ref)
    if liste is None:
        msg = f"arbre illisible a {ref} dans {depot}"
        raise CollecteRefusee(msg)

    chemins = sorted(
        nom
        for nom in liste.decode("utf-8").splitlines()
        if nom.startswith(PREFIXE_CONFORMITE) and nom.endswith(".json")
    )
    if not chemins:
        msg = f"aucun attendu de conformite sous {PREFIXE_CONFORMITE} a {ref}"
        raise CollecteRefusee(msg)

    cas: list[dict[str, Any]] = []
    versions: set[str] = set()
    for chemin in chemins:
        octets = _git(depot, "show", f"{ref}:{chemin}")
        if octets is None:  # pragma: no cover - l arbre vient de le lister
            msg = f"{chemin} illisible a {ref}"
            raise CollecteRefusee(msg)
        attendu = json.loads(octets.decode("utf-8"))
        versions.add(str(attendu.get("corpus_version")))
        cas.append(
            {
                "id": str(attendu["id"]),
                "famille": str(attendu.get("family") or ""),
                "verdict_attendu": str((attendu.get("expected") or {}).get("verdict")),
                "code_attendu": (attendu.get("expected") or {}).get("exit_code"),
                "code_strict_attendu": (attendu.get("expected") or {}).get(
                    "exit_code_strict"
                ),
                "niveau_atteste": (attendu.get("expected") or {}).get("attested_level"),
                "chemin_source": chemin,
                "sha256_attendu": _empreinte(octets),
            }
        )

    return {
        "document": "index-des-cas-de-conformite",
        "schema_version": 1,
        "ce_que_ce_fichier_est": (
            "Un INDEX des cas de conformite du verificateur Evidence : "
            "identifiant, famille, verdict et codes attendus. Ce n est PAS une "
            "copie des archives d epreuve, qui restent dans le depot du "
            "verificateur -- les recopier en ferait une seconde source."
        ),
        "corpus_versions": sorted(versions),
        "nombre_de_cas": len(cas),
        "cas": cas,
    }


def _index_des_tests(depot: Path, ref: str, nom_depot: str) -> dict[str, Any]:
    """L index des tests d un depot : fichier et nom de chaque cas.

    🔴 Pourquoi un index de NOMS, et non un rapport d execution. Un nom de test
    etablit qu une propriete est **nommee et surveillee**. Qu elle PASSE est un
    fait d execution, qui vit dans un run de CI -- un temoin d un autre type, et
    ce script ne pretend pas le fournir.

    ⚠ La distinction importe : « la propriete est testee » et « le test est
    vert » ne sont pas la meme affirmation, et les confondre ferait passer une
    intention pour un resultat.
    """
    liste = _git(depot, "ls-tree", "-r", "--name-only", ref)
    if liste is None:
        msg = f"arbre illisible a {ref} dans {depot}"
        raise CollecteRefusee(msg)

    fichiers = sorted(
        nom
        for nom in liste.decode("utf-8").splitlines()
        if re.fullmatch(r"tests/test_[A-Za-z0-9_]+\.py", nom)
    )
    if not fichiers:
        msg = f"aucun fichier de test sous tests/ a {ref} dans {depot}"
        raise CollecteRefusee(msg)

    cas: list[dict[str, str]] = []
    for chemin in fichiers:
        octets = _git(depot, "show", f"{ref}:{chemin}")
        if octets is None:  # pragma: no cover - l arbre vient de le lister
            continue
        for nom in re.findall(
            r"^def (test_[A-Za-z0-9_]+)\(", octets.decode("utf-8"), re.M
        ):
            cas.append({"fichier": chemin, "nom": nom})

    return {
        "document": "index-des-tests",
        "schema_version": 1,
        "depot": nom_depot,
        "ce_que_ce_fichier_est": (
            "Les NOMS des cas de test du depot, par fichier. Un nom etablit "
            "qu une propriete est nommee et surveillee ; qu elle PASSE est un "
            "fait d execution, qui vit dans un run de CI."
        ),
        "nombre_de_fichiers": len(fichiers),
        "nombre_de_cas": len(cas),
        "cas": cas,
    }


def collecter(dossiers: Path, evidence_public: Path, ref: str) -> dict[str, Any]:
    TEMOINS.mkdir(exist_ok=True)

    commit_dossiers = _commit(dossiers, ref)
    commit_evidence = _commit(evidence_public, ref)
    if commit_dossiers is None:
        msg = f"{dossiers} : {ref} ne resout pas. Ce n est PAS un accord."
        raise CollecteRefusee(msg)
    if commit_evidence is None:
        msg = f"{evidence_public} : {ref} ne resout pas. Ce n est PAS un accord."
        raise CollecteRefusee(msg)

    contrats = _copier_contrats(dossiers, ref)
    index = _index_de_conformite(evidence_public, ref)
    tests = _index_des_tests(dossiers, ref, "neomundi-io/neomundi-evidence-dossiers")

    def ecrire(nom: str, charge: dict[str, Any]) -> bytes:
        octets = (
            json.dumps(charge, ensure_ascii=False, indent=2, sort_keys=False) + "\n"
        ).encode("utf-8")
        (TEMOINS / nom).write_bytes(octets)
        return octets

    octets_index = ecrire("conformance-index.json", index)
    octets_tests = ecrire("tests-dossiers-index.json", tests)

    return {
        "document": "provenance-des-temoins",
        "schema_version": 1,
        "collecte_le": "2026-12-01",
        "pourquoi": (
            "La porte du lot C02 est : aucune capacite comptabilisee sans temoin "
            "tracable. Une porte declarative ne tient pas -- un temoin qui ne "
            "serait qu une chaine de caracteres ne pourrait pas etre verifie "
            "ici. Ces artefacts sont donc copies, et le chargeur du registre "
            "REFUSE une capacite dont le temoin ne resout pas."
        ),
        "sources": [
            {
                "role": "contrats_servis",
                "depot": "neomundi-io/neomundi-evidence-dossiers",
                "visibilite": "prive",
                "ref": ref,
                "commit": commit_dossiers,
                "artefacts": contrats,
            },
            {
                "role": "index_de_conformite",
                "depot": "neomundi-io/neomundi-evidence-public",
                "visibilite": "prive",
                "ref": ref,
                "commit": commit_evidence,
                "artefacts": [
                    {
                        "fichier": "conformance-index.json",
                        "chemin_source": PREFIXE_CONFORMITE,
                        "octets": len(octets_index),
                        "sha256": _empreinte(octets_index),
                        "nombre_de_cas": index["nombre_de_cas"],
                    }
                ],
            },
            {
                "role": "index_des_tests_couche_3",
                "depot": "neomundi-io/neomundi-evidence-dossiers",
                "visibilite": "prive",
                "ref": ref,
                "commit": commit_dossiers,
                "artefacts": [
                    {
                        "fichier": "tests-dossiers-index.json",
                        "chemin_source": "tests/test_*.py",
                        "octets": len(octets_tests),
                        "sha256": _empreinte(octets_tests),
                        "nombre_de_cas": tests["nombre_de_cas"],
                    }
                ],
            },
        ],
        "limites": [
            "🔴 Ce sont des COPIES, pas des liens vifs. Les depots sources sont "
            "PRIVES et l organisation ne porte aucun secret inter-depots : la CI "
            "de ce depot ne peut PAS joindre les sources. La derive est donc "
            "possible, et elle est NOMMEE ici au lieu d etre supposee absente.",
            "🔴 « servi » n est pas « publie ». Un contrat publie dans un depot "
            "peut differer de celui que l API rend -- c est `EVPACK-007`, "
            "ouvert. Ces copies viennent des fichiers que la couche 3 conserve "
            "comme SERVIS, et le sha256 de `govern-rest-1.0.servi.json` est "
            "l `ETag` releve en production le 2026-11-28.",
            "⚠ L index de conformite etablit qu un cas EXISTE et ce qu il "
            "attend. Il n etablit PAS que le verificateur en service le passe : "
            "cela se lit dans une execution de CI du depot du verificateur, qui "
            "est un temoin d un autre type.",
            "⚠ De meme pour l index des tests : un nom de cas etablit qu une "
            "propriete est NOMMEE et surveillee. Qu elle PASSE est un fait "
            "d execution. « La propriete est testee » et « le test est vert » "
            "ne sont pas la meme affirmation, et les confondre ferait passer une "
            "intention pour un resultat.",
        ],
    }


def main(argv: list[str] | None = None) -> int:
    analyseur = argparse.ArgumentParser(description="Collecter les temoins")
    analyseur.add_argument("--dossiers", type=Path, required=True)
    analyseur.add_argument("--evidence-public", type=Path, required=True)
    analyseur.add_argument("--ref", default="origin/main")
    arguments = analyseur.parse_args(argv)

    try:
        provenance = collecter(
            arguments.dossiers, arguments.evidence_public, arguments.ref
        )
    except CollecteRefusee as refus:
        print(f"[REFUS] {refus}")
        return 3

    fiche = TEMOINS / "PROVENANCE.json"
    fiche.write_bytes(
        (
            json.dumps(provenance, ensure_ascii=False, indent=2, sort_keys=False) + "\n"
        ).encode("utf-8")
    )
    print(f"[ECRIT] {fiche}")
    for source in provenance["sources"]:
        print(f"  {source['role']:22} {source['commit'][:12]}")
        for artefact in source["artefacts"]:
            extra = (
                f" ({artefact['nombre_de_cas']} cas)"
                if "nombre_de_cas" in artefact
                else ""
            )
            print(
                f"    {artefact['fichier']:32} {artefact['octets']:>8} octets  "
                f"{artefact['sha256'][:16]}{extra}"
            )
    return 0


if __name__ == "__main__":
    sys.exit(main())
