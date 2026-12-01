"""🔴 `COV-002` — un `\\b` mange par le shell devient un BACKSPACE, et se tait.

## Ce qui s est passe, mesure le 2026-12-01

Douze expressions regulieres de `scripts/construire_corpus.py` ont ete ecrites
par un document d entree de shell (`heredoc`) qui, sur ce poste, **mange les
antislashs** -- un piege deja paye ailleurs. Chaque `\\b`, limite de mot, est
devenu le caractere de controle `U+0008`.

Le resultat n a pas ete une erreur. `re.search` a cherche un backspace, n en a
trouve aucun, et a rendu **zero correspondance** :

| ce que le code semblait faire | ce qu il faisait |
|---|---|
| qualifier 43 items d amendement | les qualifier tous `non_qualifie` |
| compter les articles modifies | en compter **0** |

🔴 **Et aucun outil ne le montrait.** L editeur n affiche pas `U+0008`, la
lecture du fichier le rendait invisible, `ruff` et `mypy` sont restes verts, et
la suite de tests de l epoque passait. Seule l inspection des constantes
compilees (`__code__.co_consts`) l a revele.

## Pourquoi ce controle vit ici et pas dans la CI seule

Le defaut naît **sur le poste**, a l ecriture. Un controle qui n existerait
qu en CI le laisserait vivre le temps d un aller-retour, et surtout il ne
dirait rien a qui travaille hors ligne. Il est donc dans la suite.

⚠ Le controle porte sur les caracteres de controle C0 **autres que** la
tabulation, le retour chariot et le saut de ligne. Interdire ceux-la casserait
tout fichier normal -- un garde-fou qui crie a tort finit desarme.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[1]

#: Les C0 legitimes dans un fichier de texte. Tout le reste est un accident.
AUTORISES = {0x09, 0x0A, 0x0D}

#: Les suffixes de fichiers dont le contenu est du TEXTE que nous ecrivons.
#: ⚠ Les sources officielles du JO sont exclues : ce sont des octets d autorite
#: externe, et nous n avons pas a juger leurs caracteres de controle.
SUFFIXES = {".py", ".toml", ".yml", ".yaml", ".md", ".json", ".cfg", ".txt"}


def _fichiers_suivis() -> list[Path]:
    acheve = subprocess.run(
        ["git", "-C", str(RACINE), "ls-files", "-z"],
        capture_output=True,
        check=True,
    )
    noms = [nom for nom in acheve.stdout.decode("utf-8").split("\0") if nom]
    retenus = [
        RACINE / nom
        for nom in noms
        if Path(nom).suffix in SUFFIXES
        # ⚠ Les octets officiels du JO sont exclus : ce sont des artefacts
        # d autorite externe, et nous n avons pas a juger leurs caracteres.
        and "sources" not in Path(nom).parts
    ]
    assert retenus, "aucun fichier de texte suivi : le controle ne mesurerait rien"
    return sorted(retenus)


@pytest.mark.parametrize("fichier", _fichiers_suivis(), ids=lambda p: p.name)
def test_aucun_caractere_de_controle_invisible(fichier: Path) -> None:
    """🔴 Un `U+0008` dans une expression reguliere la rend muette, sans erreur."""
    octets = fichier.read_bytes()
    fautes = [
        (position, hex(octet))
        for position, octet in enumerate(octets)
        if octet < 0x20 and octet not in AUTORISES
    ]
    assert not fautes, (
        f"{fichier.relative_to(RACINE)} porte des caracteres de controle "
        f"invisibles aux positions {fautes[:8]} -- un `\\b` mange par un shell "
        "devient `U+0008` et toute expression reguliere qui le porte cesse de "
        "correspondre, EN SILENCE (COV-002)"
    )


def test_le_controle_lui_meme_voit_bien_un_backspace(tmp_path: Path) -> None:
    """Le motif se teste d abord lui-meme -- temoin positif ET negatif.

    Sans ces deux temoins, un controle casse rendrait « aucune faute » sur
    n importe quel fichier, et les cas ci-dessus seraient verts pour la
    mauvaise raison.
    """
    fautif = tmp_path / "fautif.py"
    fautif.write_bytes(b'MOTIF = r"' + bytes([0x08]) + b'Article"\n')
    octets = fautif.read_bytes()
    assert any(o < 0x20 and o not in AUTORISES for o in octets), (
        "temoin POSITIF en echec : le controle ne voit pas un backspace"
    )

    innocent = tmp_path / "innocent.py"
    innocent.write_bytes(b'MOTIF = r"\\bArticle"\n\t# tabulation et saut de ligne\r\n')
    octets = innocent.read_bytes()
    assert not any(o < 0x20 and o not in AUTORISES for o in octets), (
        "temoin NEGATIF en echec : le controle accuse une tabulation ou un "
        "retour chariot -- un garde-fou qui crie a tort finit desarme"
    )


def test_les_expressions_regulieres_du_constructeur_portent_de_vraies_limites() -> None:
    """🔴 La contre-epreuve au grain qui compte : les constantes COMPILEES.

    C est par la que le defaut a ete trouve, et c est donc par la qu il est
    verrouille. Un controle d octets sur le fichier suffirait aujourd hui ; ce
    cas-ci resterait vrai meme si le backspace arrivait par un autre chemin que
    l ecriture du fichier.
    """
    import importlib.util

    chemin = RACINE / "scripts" / "construire_corpus.py"
    specification = importlib.util.spec_from_file_location("construire", chemin)
    assert specification and specification.loader
    module = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(module)

    constantes = [
        valeur
        for valeur in module._dispositions_touchees.__code__.co_consts
        if isinstance(valeur, str)
    ]
    assert constantes, "aucune constante de chaine : le controle ne mesure rien"
    for valeur in constantes:
        assert "\x08" not in valeur, (
            f"une expression reguliere compilee porte un backspace : {valeur!r}"
        )
    # Et les limites de mot sont bien la, sous leur forme d expression.
    assert any(r"\b" in valeur for valeur in constantes), (
        "plus aucune limite de mot dans le qualificateur : si elles ont ete "
        "retirees a dessein, ce cas doit etre reecrit ; sinon elles ont ete "
        "mangees une seconde fois"
    )


# --------------------------------------------------------------------------
# 🔴 COV-003 — une antiquote dans un corps d'étape de CI est EXÉCUTÉE
# --------------------------------------------------------------------------


def test_aucune_ANTIQUOTE_dans_un_corps_d_etape_de_CI() -> None:
    """🔴 Dans un `python -c "..."`, bash substitue les antiquotes AVANT Python.

    Mesuré le 2026-12-01 : un commentaire Python portant « `supervision` est
    devenue `humain_actif` » faisait exécuter par bash deux commandes
    inexistantes, et le texte entre antiquotes **disparaissait**. L'étape
    passait quand même, parce que le commentaire restait syntaxiquement valide.

    ⚠ Elle passait par **chance**. Une antiquote encadrant un mot qui se trouve
    être une commande l'exécuterait ; une substitution rendant un guillemet ou
    un saut de ligne casserait la source Python.

    🟢 La règle est donc : aucune antiquote dans un corps d'étape. Les guillemets
    français « … » disent la même chose sans rien exécuter.
    """
    # 🔴 Absent -> NON TESTE **en nommant ce qui manque**, jamais un vert
    # muet. La CI installe `[controles]` a dessein, et une etape verifie
    # que ce cas a bien TOURNE.
    yaml = pytest.importorskip(
        "yaml",
        reason=(
            "NON TESTE : `pyyaml` est absent, donc les corps d etape de la "
            "CI n ont PAS ete eprouves. Installer `.[controles]`."
        ),
    )

    racine = Path(__file__).resolve().parents[1]
    fautifs: list[tuple[str, str]] = []
    for chemin in sorted((racine / ".github" / "workflows").glob("*.yml")):
        contenu = yaml.safe_load(chemin.read_text(encoding="utf-8"))
        for travail in (contenu.get("jobs") or {}).values():
            for etape in travail.get("steps") or []:
                corps = etape.get("run") or ""
                for ligne in corps.splitlines():
                    if "`" in ligne:
                        fautifs.append((etape.get("name", "(sans nom)"), ligne.strip()))
    assert not fautifs, (
        "antiquote(s) dans un corps d'étape — bash les substituerait :\n"
        + "\n".join(f"  [{n}] {ligne}" for n, ligne in fautifs[:8])
    )
