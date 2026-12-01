"""Les quatre codes de sortie de la reconciliation, et COV-001.

🔴 Ces codes sont un CONTRAT : un operateur -- ou un jour une automatisation --
decide sur eux. Les confondre ferait lire « la source a bouge » comme « je n ai
pas pu comparer », et le second n est pas un accord.
"""

from __future__ import annotations

import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path
from types import ModuleType

import pytest

RACINE = Path(__file__).resolve().parents[1]


def _module() -> ModuleType:
    """Charger le script, qui vit hors du paquet."""
    chemin = RACINE / "scripts" / "reconcilier_contrat_l3.py"
    specification = importlib.util.spec_from_file_location("reconcilier", chemin)
    assert specification and specification.loader
    module = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(module)
    return module


def _depot_d_epreuve(racine: Path, octets: bytes) -> str:
    """Un vrai depot git portant l artefact, et le commit qui le porte."""
    racine.mkdir(parents=True, exist_ok=True)
    schemas = racine / "schemas"
    schemas.mkdir()
    (schemas / "neomundi.evidence.dossier-1.schema.json").write_bytes(octets)

    def git(*arguments: str) -> str:
        acheve = subprocess.run(
            ["git", "-C", str(racine), *arguments],
            capture_output=True,
            check=True,
            text=True,
        )
        return acheve.stdout.strip()

    git("init", "-q")
    git("config", "user.email", "epreuve@local")
    git("config", "user.name", "epreuve")
    git("config", "core.autocrlf", "false")
    git("add", "-A")
    git("commit", "-qm", "artefact")
    return git("rev-parse", "HEAD")


@pytest.fixture
def contrat_reel() -> bytes:
    chemin = RACINE / "contrat-l3" / "neomundi.evidence.dossier-1.schema.json"
    return chemin.read_bytes()


def test_code_0_quand_la_copie_est_a_jour(tmp_path: Path, contrat_reel: bytes) -> None:
    commit = _depot_d_epreuve(tmp_path / "source", contrat_reel)
    assert _module().main(["--source", str(tmp_path / "source"), "--ref", commit]) == 0


def test_code_1_quand_la_SOURCE_a_change(tmp_path: Path, contrat_reel: bytes) -> None:
    """Et c est le cas qui compte : il appelle une decision humaine."""
    commit = _depot_d_epreuve(tmp_path / "source", contrat_reel + b"\n")
    assert _module().main(["--source", str(tmp_path / "source"), "--ref", commit]) == 1


def test_code_3_quand_la_comparaison_n_a_PAS_pu_avoir_lieu(tmp_path: Path) -> None:
    """🔴 Une source illisible n est pas un accord, et le code le distingue de 0."""
    assert _module().main(["--source", str(tmp_path / "nulle-part")]) == 3


def test_code_2_quand_la_COPIE_est_alteree(tmp_path: Path, contrat_reel: bytes) -> None:
    """Le script tourne sur une copie du depot, alteree a dessein."""
    faux = tmp_path / "depot"
    shutil.copytree(RACINE / "contrat-l3", faux / "contrat-l3")
    (faux / "scripts").mkdir()
    shutil.copy(
        RACINE / "scripts" / "reconcilier_contrat_l3.py",
        faux / "scripts" / "reconcilier_contrat_l3.py",
    )
    cible = faux / "contrat-l3" / "neomundi.evidence.dossier-1.schema.json"
    cible.write_bytes(contrat_reel + b" ")

    specification = importlib.util.spec_from_file_location(
        "reconcilier_altere", faux / "scripts" / "reconcilier_contrat_l3.py"
    )
    assert specification and specification.loader
    module = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(module)

    commit = _depot_d_epreuve(tmp_path / "source", contrat_reel)
    assert module.main(["--source", str(tmp_path / "source"), "--ref", commit]) == 2


def test_cov001_la_sortie_survit_a_une_console_non_utf8(
    tmp_path: Path, contrat_reel: bytes
) -> None:
    """🔴 COV-001 : la console Windows est en `cp1252` et l emoji la faisait PLANTER.

    Le defaut etait invisible sous Linux -- donc invisible en CI -- et il
    frappait exactement le chemin le plus utile : celui qui annonce que la
    source a change. Ce cas le rejoue en forcant un encodage etroit sur un
    sous-processus reel, parce que reconfigurer `sys.stdout` dans le processus
    de test ne reproduirait pas la condition.
    """
    commit = _depot_d_epreuve(tmp_path / "source", contrat_reel + b"\n")
    acheve = subprocess.run(
        [
            sys.executable,
            str(RACINE / "scripts" / "reconcilier_contrat_l3.py"),
            "--source",
            str(tmp_path / "source"),
            "--ref",
            commit,
        ],
        capture_output=True,
        check=False,
        env={**_environnement_cp1252()},
    )
    assert acheve.returncode == 1, (
        "le script devait annoncer EN RETARD (code 1) et non planter -- "
        f"sortie {acheve.returncode}, stderr : {acheve.stderr[-400:]!r}"
    )
    # 🔴 LA LIGNE QUI ATTRAPE REELLEMENT LE DEFAUT, et contre-eprouvee le
    # 2026-12-01 en neutralisant le correctif. Le code de retour SEUL passait
    # a tort : Python sort en `1` sur une trace non rattrapee, exactement comme
    # le code `1` qui signifie « EN RETARD ». Un controle de code de sortie
    # aurait donc declare le defaut corrige alors que la sortie etait VIDE.
    assert b"EN RETARD" in acheve.stdout, (
        "la sortie est vide : le script a plante au lieu de rapporter"
    )


def _environnement_cp1252() -> dict[str, str]:
    """Un environnement qui impose une console etroite au sous-processus."""
    import os

    base = dict(os.environ)
    # 🔴 `PYTHONIOENCODING` sans `errors` : c est bien la condition d origine,
    # ou Python n a aucun repli et leve.
    base["PYTHONIOENCODING"] = "cp1252"
    base.pop("PYTHONUTF8", None)
    return base


def test_la_provenance_citee_dans_le_script_existe() -> None:
    """Un document qui nomme un fichier doit nommer un fichier qui existe."""
    assert (RACINE / "contrat-l3" / "PROVENANCE.json").is_file()
    provenance = json.loads(
        (RACINE / "contrat-l3" / "PROVENANCE.json").read_text(encoding="utf-8")
    )
    cite = provenance["limites"][-1]
    assert "scripts/reconcilier_contrat_l3.py" in cite
    assert (RACINE / "scripts" / "reconcilier_contrat_l3.py").is_file()
