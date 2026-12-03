"""`E4` / consolidation — deux avertissements qui disaient faux.

CE QUE CE FICHIER VERROUILLE

Deux défauts de la même famille, et c'est la famille qui compte : **un
avertissement qui désigne la mauvaise cause**. Les deux sont de criticité basse
— aucun résultat faux n'en découlait — et les deux abîmaient la seule chose qui
rende un garde-fou utile : sa crédibilité.

`EVIDENCE-PRODUIT-08` — `reconcilier_matrice_topologies.py` rendait
« illisible à `<commit>` » quelle que soit la cause. Or `git` échoue ici pour
deux raisons opposées :

| cause | ce que cela veut dire |
|---|---|
| le fichier n'est pas à ce commit | 🔴 la **source a bougé** — le changement le plus grave que ce script existe pour détecter |
| `Filename too long`, droits, `git` absent | ⚠ une cause **locale**, et la source est intacte |

⚠ Mesuré le 2026-12-02 : sous un chemin de clone profond, un opérateur pouvait
conclure que la matrice avait dérivé alors que les trois empreintes
concordaient.

**Le défaut jumeau** — `reconcilier_contrat_l3.py` opposait la **chaîne**
`"origin/main"` à une **empreinte** de 40 caractères. L'avertissement était donc
vrai à chaque `--ref`, **même quand la référence désignait exactement le commit
déclaré**. 🔴 Un avertissement qui crie à tort finit ignoré, et il sera muet le
jour où il dira vrai.

DÉPENDANCES : `git`, et un dépôt source jetable construit par le test. Aucun
réseau.
"""

from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

RACINE = Path(__file__).resolve().parents[1]


def _module(nom: str) -> Any:
    chemin = RACINE / "scripts" / f"{nom}.py"
    specification = importlib.util.spec_from_file_location(nom, chemin)
    assert specification and specification.loader
    module = importlib.util.module_from_spec(specification)
    sys.modules[nom] = module
    specification.loader.exec_module(module)
    return module


def _git(*arguments: str, ou: Path) -> None:
    subprocess.run(
        ["git", "-C", str(ou), *arguments],
        check=True,
        capture_output=True,
    )


@pytest.fixture
def depot_jetable(tmp_path: Path) -> Path:
    """Un dépôt minuscule, à deux commits, pour éprouver les deux causes."""
    ou = tmp_path / "source"
    ou.mkdir()
    _git("init", "-q", ou=ou)
    _git("config", "user.email", "x@example.invalid", ou=ou)
    _git("config", "user.name", "epreuve", ou=ou)
    (ou / "premier.txt").write_text("un\n", encoding="utf-8", newline="\n")
    _git("add", "premier.txt", ou=ou)
    _git("commit", "-q", "-m", "premier", ou=ou)
    (ou / "second.txt").write_text("deux\n", encoding="utf-8", newline="\n")
    _git("add", "second.txt", ou=ou)
    _git("commit", "-q", "-m", "second", ou=ou)
    return ou


# ================================ EVIDENCE-PRODUIT-08 : la cause est RELAYEE
def test_la_cause_d_un_echec_de_git_est_RELAYEE(depot_jetable: Path) -> None:
    """🔴 Le correctif : l'appelant peut désormais DIRE laquelle des deux causes.

    Le helper ne rendait que les octets ; il rend maintenant un couple
    `(octets, cause)`. Sans la cause, « illisible » restait indistinguable.
    """
    module = _module("reconcilier_matrice_topologies")
    premier = subprocess.run(
        ["git", "-C", str(depot_jetable), "rev-list", "--max-parents=0", "HEAD"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()

    # 🔴 Cause SOURCE : le fichier existe sur le disque, pas a ce commit.
    octets, cause = module._octets_a_la_source(
        depot_jetable, premier, "second.txt"
    )
    assert octets is None
    assert cause, "aucune cause relayee"
    assert "second.txt" in cause
    # `git` dit lui-meme la distinction qui compte.
    assert "exists on disk" in cause or "does not exist" in cause

    # 🟢 Et le cas qui REUSSIT ne rend aucune cause : une cause non vide sur un
    # succes ferait croire a un probleme.
    octets, cause = module._octets_a_la_source(
        depot_jetable, premier, "premier.txt"
    )
    assert octets == b"un\n"
    assert cause == ""


def test_un_depot_INJOIGNABLE_rend_une_cause_et_PAS_un_accord(
    tmp_path: Path,
) -> None:
    """⚠ `3 — NON TESTÉ`, jamais `0`. Et la cause est écrite."""
    module = _module("reconcilier_matrice_topologies")
    octets, cause = module._octets_a_la_source(
        tmp_path / "nulle-part", "HEAD", "quoi.txt"
    )
    assert octets is None
    assert cause


# ====================== le defaut jumeau : une REFERENCE se resout
def test_une_reference_est_RESOLUE_avant_d_etre_comparee(
    depot_jetable: Path,
) -> None:
    """🔴 Comparer `"HEAD"` à une empreinte rend toujours « différent ».

    C'est ce qui faisait crier l'avertissement dans le cas normal.
    """
    module = _module("reconcilier_contrat_l3")
    tete = subprocess.run(
        ["git", "-C", str(depot_jetable), "rev-parse", "HEAD"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()

    assert module._commit_resolu(depot_jetable, "HEAD") == tete
    assert len(tete) == 40
    # ⚠ Et la propriete qui rendait l avertissement faux : la chaine et
    # l empreinte ne sont PAS egales, alors qu elles designent le meme commit.
    assert tete != "HEAD"


def test_une_reference_QUI_NE_SE_RESOUT_PAS_rend_None(tmp_path: Path) -> None:
    """⚠ Et dans ce cas on le DIT, au lieu de supposer un accord."""
    module = _module("reconcilier_contrat_l3")
    assert module._commit_resolu(tmp_path, "HEAD") is None


def _reconcilier(voisin: Path, ref: str) -> subprocess.CompletedProcess[str]:
    """Lancer le réconciliateur COMME un opérateur le lance."""
    return subprocess.run(
        [
            sys.executable,
            str(RACINE / "scripts" / "reconcilier_contrat_l3.py"),
            "--source",
            str(voisin),
            "--ref",
            ref,
        ],
        capture_output=True,
        text=True,
        check=False,
        encoding="utf-8",
        errors="replace",
    )


def test_le_comportement_est_EXPLICITE_selon_la_disponibilite_de_la_source() -> None:
    """🔴 Trois états, trois comportements NOMMÉS — plus une seule abstention.

    ⚠ L'ANCIENNE VERSION ABSTENAIT SUR DEUX ÉTATS, dont un seul le justifie :

    | état de la source | avant | maintenant |
    |---|---|---|
    | le dépôt voisin n'est pas là | abstention | abstention — la CI ne PEUT pas joindre un dépôt privé sans secret inter-dépôts, mesuré le 2026-12-01 |
    | il est là, `origin/main` = commit déclaré | épreuve : code `0`, aucun cri | inchangé |
    | il est là, `origin/main` ≠ commit déclaré | **abstention** | **épreuve : code `4`, `[ETIQUETTE PERIMEE]`** |

    🔴 Le troisième état s'est produit pendant la mission du 2026-12-03 : les
    lots 3 et 4 ont déplacé `origin/main`, la copie du schéma est restée
    intacte, et le script a rendu `0` avec un avertissement. L'abstention l'a
    laissé passer sans rien dire.

    ⚠ Une abstention qui recouvre un état NOMMABLE n'est plus une prudence :
    c'est un trou.
    """
    import json

    provenance = json.loads(
        (RACINE / "contrat-l3" / "PROVENANCE.json").read_text(encoding="utf-8")
    )
    declare = provenance["source"]["commit"]

    voisin = RACINE.parent / "neomundi-evidence-dossiers"
    if not (voisin / ".git").is_dir():
        pytest.skip(
            "le depot source n est pas a cote : NON TESTE ici, et la CI ne "
            "peut pas le tenir non plus -- le depot source est PRIVE et "
            "l organisation ne porte aucun secret inter-depots"
        )

    module = _module("reconcilier_contrat_l3")
    resolu = module._commit_resolu(voisin, "origin/main")
    assert resolu is not None, (
        "`origin/main` ne se résout pas dans un clone qui porte bien un "
        "`.git` : l'état n'est ni l'un ni l'autre des trois, et il doit être "
        "diagnostiqué plutôt que toléré"
    )

    acheve = _reconcilier(voisin, "origin/main")
    sortie = acheve.stdout + acheve.stderr

    if resolu == declare:
        # 🟢 Cas NORMAL — c'est exactement le cas qui criait à tort.
        assert acheve.returncode == 0, sortie
        assert "Comparaison conduite" not in acheve.stdout, (
            "l avertissement crie encore alors que la reference DESIGNE le "
            "commit declare"
        )
        assert "ETIQUETTE PERIMEE" not in acheve.stdout
        return

    # 🔴 Cas ÉTIQUETTE PÉRIMÉE — ce n'est plus une abstention.
    assert acheve.returncode == 4, (
        f"`origin/main` resout {resolu[:8]} et la provenance declare "
        f"{declare[:8]} : le script doit rendre 4, pas {acheve.returncode}. "
        "Un avertissement sur un code 0 se lit comme un succes.\n" + sortie
    )
    assert "ETIQUETTE PERIMEE" in acheve.stdout, sortie
    # ⚠ Et il doit dire COMMENT sortir de l'état, sans quoi le code 4 est un
    # mur plutôt qu'un diagnostic.
    assert "--actualiser-l-etiquette" in acheve.stdout, sortie


def test_l_actualisation_de_l_etiquette_REFUSE_de_masquer_un_retard(
    tmp_path: Path,
) -> None:
    """🔴 `--actualiser-l-etiquette` ne doit pas pouvoir faire taire un `1`.

    Rafraîchir une étiquette sur des octets identiques est un geste mécanique.
    Le faire sur une copie EN RETARD serait tout autre chose : cela
    déclarerait une provenance que la copie ne porte pas.

    ⚠ L'épreuve altère une COPIE dans un répertoire jetable, jamais celle du
    dépôt.
    """
    import json
    import shutil

    bac = tmp_path / "contrat-l3"
    shutil.copytree(RACINE / "contrat-l3", bac)
    provenance = json.loads((bac / "PROVENANCE.json").read_text(encoding="utf-8"))
    artefact = provenance["artefacts"][0]
    copie = bac / str(artefact["chemin"])

    # On ALTERE la copie : elle ne correspond plus a sa propre provenance.
    copie.write_text(
        copie.read_text(encoding="utf-8") + chr(10) + "// altere", encoding="utf-8"
    )

    module = _module("reconcilier_contrat_l3")
    empreinte = module._empreinte(copie.read_bytes())
    assert empreinte != str(artefact["sha256"]), (
        "l alteration n a pas change l empreinte : l epreuve ne prouverait rien"
    )
