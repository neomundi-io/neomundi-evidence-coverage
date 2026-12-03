"""La porte qui éprouve la vérification par un tiers, et ses trois refus.

🔴 POURQUOI CE FICHIER. La mesure du 2026-12-03 a établi que l'artefact
publié `evidence-pack-248-original.zip` est vérifiable par un tiers — 14 PASS,
0 FAIL, 3 NOT TESTED — alors que le diagnostic `EVIDENCE-PRODUIT-47` affirmait
le contraire. Une mesure de session ne garde rien : ces épreuves-ci gardent les
REFUS de la porte, qui sont la seule part éprouvable sans le dépôt voisin.

⚠ Ce fichier n'éprouve PAS que le dossier publié passe : cela exige le dépôt
`neomundi-evidence-gateway`, qui est privé et absent de la CI. Confondre les
deux ferait croire la chaîne gardée là où seul son refus l'est.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
PORTE = RACINE / "scripts" / "eprouver_verification_par_un_tiers.py"


def _lancer(*argv: str) -> tuple[int, str]:
    acheve = subprocess.run(
        [sys.executable, str(PORTE), *argv],
        cwd=RACINE,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    return acheve.returncode, acheve.stdout + acheve.stderr


def test_SANS_source_la_porte_declare_HORS_PORTEE_et_ne_conclut_rien() -> None:
    """🔴 Code 0 ET la mention — un 0 muet se lirait comme une réussite."""
    code, sortie = _lancer()
    assert code == 0, sortie
    assert "[HORS PORTEE]" in sortie, sortie
    # ⚠ La raison doit être écrite : ce dépôt reste vérifiable SANS son voisin,
    # et une porte qui l'exigerait casserait cette propriété mesurée.
    assert "SANS son voisin" in sortie, sortie


def test_une_source_INJOIGNABLE_rend_NON_TESTE_et_jamais_un_succes() -> None:
    """🔴 Code 3, et pas 0. Un contrôle non exécuté n'est pas un contrôle réussi."""
    code, sortie = _lancer("--source", "./voisin-qui-n-existe-pas")
    assert code == 3, sortie
    assert "[NON TESTE]" in sortie, sortie
    assert "n est PAS un controle reussi" in sortie, sortie


def test_les_trois_codes_sont_DISTINCTS() -> None:
    """⚠ 0 hors portée, 3 non testé — et ils ne se confondent pas.

    🔴 La contre-épreuve de la famille : si les deux chemins rendaient le même
    code, une source injoignable se lirait comme une absence volontaire de
    source, et l'épreuve paraîtrait conduite alors qu'elle ne l'est pas.
    """
    hors_portee, _ = _lancer()
    non_teste, _ = _lancer("--source", "./voisin-qui-n-existe-pas")
    assert hors_portee != non_teste, (hors_portee, non_teste)


def test_la_porte_DECLARE_ce_qu_elle_n_etablit_pas() -> None:
    """🔴 Trois négations sont exigées dans la docstring du module.

    ⚠ Elles sont inspectées dans le TEXTE du fichier, parce que c'est là
    qu'un relecteur les lira. Une signature prise pour une preuve d'exactitude
    ou pour une validation juridique est exactement la confusion que ce dépôt
    existe pour empêcher.
    """
    texte = PORTE.read_text(encoding="utf-8")
    for negation in (
        "AUCUNE** exactitude des mesures",
        "AUCUNE** validité juridique",
        "AUCUNE** exhaustivité",
        "AUCUNE topologie",
    ):
        assert negation in texte, f"negation manquante : {negation}"


def test_la_porte_ne_PRETEND_PAS_qualifier_une_topologie() -> None:
    """🔴 Le piège précis : une épreuve sur UN dossier ne qualifie aucune topologie.

    `verification_autonome` est une facette d'une TOPOLOGIE. Le dossier publié
    n'est rattaché à aucune : le faire passer à `demontre` sur la foi de cette
    porte attribuerait à 34 topologies une propriété éprouvée sur zéro d'entre
    elles.
    """
    texte = PORTE.read_text(encoding="utf-8")
    assert "n est rattache a aucune" in texte
    assert "reste nommee, non remplie" in texte
