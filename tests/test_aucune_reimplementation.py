"""🔴 La porte du lot C00, MESUREE : la couche 4 ne reimplemente pas la couche 3.

## Pourquoi ce controle, et pourquoi par l arbre syntaxique

`EVPACK-028` a ete paye dans `neomundi-evidence-dossiers` le 2026-11-28 :
`referentials/loader.py` portait en dur le vocabulaire des roles et des
categories d un seul texte, tout en AFFIRMANT son independance dans sa propre
documentation. Le defaut a ete trouve en ecrivant le test qui le mesure, pas en
relisant le module.

Ce depot part donc avec le test, et non avec la promesse.

## ⚠ Ce que le controle laisse passage, A DESSEIN

Il porte sur l **arbre syntaxique**, pas sur le texte brut. Un module garde le
droit de **raconter** -- en docstring ou en commentaire -- pourquoi un niveau
existe, ou l histoire d un correctif. Une premiere version du controle equivalent
dans le depot L3 lisait le texte brut et accusait la lecon ecrite dans le
commentaire du correctif : **un garde-fou qui crie a tort finit desarme.**

Ce qui est interdit, c est de **rejouer** la valeur : l ecrire comme une
chaine que le code evalue.
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from neomundi_coverage.contrat_l3 import charger

RACINE_SRC = Path(__file__).resolve().parents[1] / "src" / "neomundi_coverage"


def _modules() -> list[Path]:
    trouves = sorted(RACINE_SRC.rglob("*.py"))
    assert trouves, f"aucun module sous {RACINE_SRC} : le controle ne mesurerait rien"
    return trouves


def _litteraux_executes(module: Path) -> list[tuple[str, int]]:
    """Toutes les chaines que le code EVALUE, docstrings exclues.

    Une docstring est une chaine en premiere position d un module, d une classe
    ou d une fonction. Elle raconte ; elle ne rejoue pas.
    """
    arbre = ast.parse(module.read_text(encoding="utf-8"), filename=str(module))

    docstrings: set[int] = set()
    for noeud in ast.walk(arbre):
        if isinstance(
            noeud, ast.Module | ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef
        ):
            corps = getattr(noeud, "body", None)
            if (
                corps
                and isinstance(corps[0], ast.Expr)
                and isinstance(corps[0].value, ast.Constant)
                and isinstance(corps[0].value.value, str)
            ):
                docstrings.add(id(corps[0].value))

    return [
        (noeud.value, noeud.lineno)
        for noeud in ast.walk(arbre)
        if isinstance(noeud, ast.Constant)
        and isinstance(noeud.value, str)
        and id(noeud) not in docstrings
    ]


@pytest.mark.parametrize("module", _modules(), ids=lambda p: p.name)
def test_aucun_module_ne_RETAPE_un_niveau_du_domaine_ferme(module: Path) -> None:
    """🔴 Le domaine vit dans le contrat L3. Le retaper ici le ferait diverger.

    Les niveaux contre lesquels on mesure sont eux-memes LUS du contrat : ce
    cas ne les retape pas davantage que le code qu il surveille.
    """
    interdits = set(charger().niveaux)
    fautes = [
        f"ligne {ligne} : {valeur!r}"
        for valeur, ligne in _litteraux_executes(module)
        if valeur in interdits
    ]
    assert not fautes, (
        f"{module.name} rejoue un niveau du domaine ferme au lieu de le lire "
        f"dans le contrat L3 -- {'; '.join(fautes)}"
    )


@pytest.mark.parametrize("module", _modules(), ids=lambda p: p.name)
def test_aucun_module_ne_lit_un_referentiel_ou_une_correspondance(
    module: Path,
) -> None:
    """🔴 Charger un referentiel appartient a la couche 3, et a elle seule.

    Un second chargeur de referentiel dans ce depot serait un FORK du moteur
    Dossiers -- interdit par le plan directeur. La couche 4 consomme les
    SORTIES de la couche 3 (un `dossier.json`, deja assemble et valide), pas ses
    entrees.

    Le controle porte sur l IMPORT d un analyseur YAML : c est la seule porte
    par laquelle un referentiel pourrait entrer.
    """
    arbre = ast.parse(module.read_text(encoding="utf-8"), filename=str(module))
    fautes: list[str] = []
    for noeud in ast.walk(arbre):
        if isinstance(noeud, ast.Import):
            fautes += [
                f"ligne {noeud.lineno} : import {a.name}"
                for a in noeud.names
                if a.name.split(".")[0] == "yaml"
            ]
        elif isinstance(noeud, ast.ImportFrom) and (noeud.module or "").split(".")[
            0
        ] == "yaml":
            fautes.append(f"ligne {noeud.lineno} : from {noeud.module}")

    assert not fautes, (
        f"{module.name} importe un analyseur YAML -- un referentiel ou une "
        f"correspondance entrerait par la, et ce serait un fork de la couche 3. "
        f"{'; '.join(fautes)}"
    )


def test_le_controle_lui_meme_detecte_bien_une_faute(tmp_path: Path) -> None:
    """🔴 Le motif se teste d abord lui-meme.

    Sans ce cas, un extracteur casse rendrait « aucune faute » sur n importe
    quel module, et les deux controles ci-dessus seraient verts pour la mauvaise
    raison -- exactement le zero non prouve que `SEC-API-001-HIST` a du
    demontrer par temoin positif.

    Deux temoins, et il faut les DEUX : un module fautif doit etre vu, un module
    qui se contente de NOMMER le niveau en prose ne doit pas l etre.
    """
    niveau = charger().niveaux[0]
    docstring = chr(34) * 3 + "Docstring qui nomme " + niveau + " sans le rejouer." + chr(34) * 3
    commentaire = "# Commentaire qui le nomme aussi : " + niveau
    saut = chr(10)

    fautif = tmp_path / "fautif.py"
    fautif.write_text(
        saut.join([docstring, commentaire, "NIVEAUX = (" + repr(niveau) + ",)", ""]),
        encoding="utf-8",
    )
    assert niveau in [v for v, _ in _litteraux_executes(fautif)], (
        "temoin POSITIF en echec : l extracteur ne voit pas un litteral EXECUTE"
    )

    innocent = tmp_path / "innocent.py"
    innocent.write_text(
        saut.join([docstring, commentaire, "VALEUR = 1", ""]),
        encoding="utf-8",
    )
    assert niveau not in [v for v, _ in _litteraux_executes(innocent)], (
        "temoin NEGATIF en echec : l extracteur accuse une docstring ou un "
        "commentaire -- un garde-fou qui crie a tort finit desarme"
    )
