"""`E4` — la surface privée du diagnostic : lisible, et incapable d'affirmer.

CE QUE CE FICHIER VERROUILLE

Une interface est le dernier endroit où la confusion entre contribution
documentaire et conformité peut encore se corriger. Après, elle est publiée.

Quatre propriétés :

1. **les trois colonnes sont présentes, la troisième comprise** — et elle est
   **vide**. 🔴 La supprimer parce qu'elle est vide laisserait croire que la
   colonne du milieu est un constat ;
2. **aucun nombre n'est écrit sans son état**, et les fourchettes sortent
   entières ;
3. **la page n'AFFIRME aucune conformité** — et le contrôle sait distinguer une
   affirmation d'une dénégation ou d'une **citation** de ce que le règlement
   attend ;
4. **la page est autonome et privée** — aucune ressource externe, aucun script,
   aucune URL.

⚠ Et une cinquième, de lisibilité : la page **dit** qu'il n'y a que six
questions. Un prospect qui voit la liste sait qu'elle finit.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
PAGE = RACINE / "simulateur" / "prive" / "diagnostic.html"
SOURCE = RACINE / "diagnostic" / "resultats" / "2026-12-02" / "diagnostics.json"
GENERATEUR = RACINE / "scripts" / "rendre_diagnostic.py"

#: 🔴 Les zones dont la raison d'être est de DÉNIER, ou de CITER ce que le
#: règlement attend. Elles portent nécessairement les mots qu'on interdit
#: ailleurs, et les supprimer rendrait la page PIRE.
#:
#: ⚠ L'exclusion est étroite, et un test le vérifie : exclure `table`, `td` nu
#: ou `tr` aveuglerait le contrôle sur les colonnes qui, elles, affirment.
ZONES_QUI_NIENT_OU_CITENT: tuple[str, ...] = (
    r'<div class="bandeau">.*?</div>',
    r'<div class="bandeau neutre">.*?</div>',
    r'<p class="note">.*?</p>',
    r'<span class="note">.*?</span>',
    r"<footer>.*?</footer>",
    # La dernière colonne du tableau des exigences cite ce que le texte attend
    # et que NeoMundi ne produit pas : c est une déclaration d ABSENCE.
    r"<td>[^<]*</td></tr>",
)


def _page() -> str:
    return PAGE.read_text(encoding="utf-8")


def partie_affirmante(page: str) -> str:
    for motif in ZONES_QUI_NIENT_OU_CITENT:
        page = re.sub(motif, " ", page, flags=re.DOTALL)
    return page


# ------------------------------------------------- 1. les trois colonnes
def test_la_page_porte_les_TROIS_colonnes() -> None:
    page = _page()
    for colonne in (
        "potentiel théorique",
        "situation déclarée",
        "effectivement observé",
    ):
        assert colonne in page, colonne


def test_la_colonne_OBSERVE_est_vide_et_la_page_le_DIT() -> None:
    """🔴 Vide, affichée quand même, et la raison écrite.

    C'est la distinction que la mission demande : potentiel théorique,
    situation déclarée, résultats effectivement observés.
    """
    page = _page()
    assert "rien — aucune observation" in page
    assert "laisserait croire" in page
    # 🔴 Et le nombre de fois : une fois par infrastructure, pas une seule.
    document = json.loads(SOURCE.read_text(encoding="utf-8"))
    attendu = len(document["diagnostics"])
    assert page.count("effectivement observé") == attendu


# ------------------------------------- 2. aucun nombre sans son état
def test_les_heures_sortent_en_FOURCHETTE_avec_leur_etat() -> None:
    page = _page()
    assert ".." in page, "aucune fourchette rendue"
    assert "plancher est ce qui est" in page
    assert "au mieux" in page
    # 🔴 L état voyage avec le nombre : `simule` est la seule valeur atteinte
    # aujourd hui, et elle doit etre VISIBLE.
    assert "simule" in page


def test_le_prix_et_le_ROI_sortent_NON_CALCULABLES_et_la_page_le_DIT() -> None:
    page = _page()
    assert "non calculable" in page
    assert "décision commerciale" in page
    assert "l’inventer rendrait un chiffre" in page


def test_la_page_DIT_qu_aucune_heure_n_est_chronometree() -> None:
    page = _page()
    assert "chronométrée" in page
    assert "dires d’expert" in page


# --------------------------------- 3. la page n AFFIRME aucune conformite
def test_la_page_n_AFFIRME_aucune_conformite() -> None:
    """🔴 Sur la partie AFFIRMANTE, et dans les deux orthographes."""
    affirmant = partie_affirmante(_page()).lower()
    for mot in (
        "conforme",
        "compliant",
        "conformite",
        "conformité",
        "certifi",
        "garantit",
    ):
        assert mot not in affirmant, f"la page AFFIRME {mot!r}"


def test_les_DENEGATIONS_portent_bien_le_mot_qu_elles_nient() -> None:
    """🟢 La contre-épreuve : si la dénégation ne portait plus le mot, la page
    aurait cessé de dire qu'elle n'établit aucune conformité."""
    page = _page().lower()
    assert "aucune ligne ne dit « conforme »" in page
    assert "conformite" in page or "conformité" in page


def test_l_exclusion_des_zones_qui_CITENT_reste_etroite() -> None:
    """⚠ Une exclusion large aveuglerait le contrôle.

    🔴 Et la contre-épreuve de l'exclusion elle-même : le mot cité est bien
    PRÉSENT dans la page. S'il disparaissait, l'exclusion deviendrait
    décorative sans que personne ne le sache.
    """
    for trop_large in (
        r"<table.*?</table>",
        r"<tr>.*?</tr>",
        r"<details>.*?</details>",
    ):
        assert trop_large not in ZONES_QUI_NIENT_OU_CITENT
    assert "conforme" in _page().lower()


# --------------------------------------- 4. autonome, privee, lisible
def test_la_page_est_AUTONOME_et_sans_aucune_ressource_externe() -> None:
    page = _page()
    for interdit in ("http://", "https://", "<script", "fetch(", "localStorage"):
        assert interdit not in page, interdit


def test_la_page_DIT_qu_elle_est_privee_et_pourquoi() -> None:
    page = _page()
    assert "Interface <strong>privée</strong>" in page
    assert "n’est pas exposée publiquement" in page
    assert "synthétiques" in page


def test_la_page_DIT_qu_il_n_y_a_que_SIX_questions() -> None:
    """⚠ Un questionnaire interminable n'est pas un diagnostic.

    🔴 Et le compte est DÉRIVÉ du générateur, pas écrit ici : si une septième
    question apparaissait, ce contrôle la verrait au lieu de la laisser passer.
    """
    import importlib.util
    import sys

    specification = importlib.util.spec_from_file_location(
        "rendre_diagnostic", GENERATEUR
    )
    assert specification and specification.loader
    module = importlib.util.module_from_spec(specification)
    sys.modules["rendre_diagnostic"] = module
    specification.loader.exec_module(module)

    assert len(module.QUESTIONS) == 6
    page = _page()
    assert "il n’y en a pas d’autres" in page
    for _, question in module.QUESTIONS:
        assert question in page, question


def test_la_page_se_REGENERE_a_l_identique() -> None:
    """Un rendu reproductible, ou ce n'est pas un artefact."""
    import importlib.util
    import sys

    specification = importlib.util.spec_from_file_location(
        "rendre_diagnostic", GENERATEUR
    )
    assert specification and specification.loader
    module = importlib.util.module_from_spec(specification)
    sys.modules["rendre_diagnostic"] = module
    specification.loader.exec_module(module)
    assert module.main(["--verifier"]) == 0


def test_la_page_montre_les_RESERVES_et_les_CONTRADICTIONS() -> None:
    """🔴 Les deux doivent être VISIBLES, pas repliées : ce sont les deux
    seules choses qui disqualifient une lecture naïve du reste."""
    page = _page()
    document = json.loads(SOURCE.read_text(encoding="utf-8"))
    reserves = sum(
        len(d["declaration"]["reserves"]) for d in document["diagnostics"]
    )
    contradictions = sum(
        len(d["declaration"]["contradictions"]) for d in document["diagnostics"]
    )
    assert reserves >= 1 and contradictions >= 1, (
        "le jeu d epreuve ne porte ni reserve ni contradiction : la surface "
        "n a rien a montrer, et ce controle ne mesurerait rien"
    )
    assert "Déclarée présente n’est pas opérationnelle" in page
    assert "Vos réponses se contredisent" in page
    # ⚠ Dans un bandeau, donc hors de tout `<details>` : visible sans clic.
    sans_details = re.sub(r"<details>.*?</details>", " ", page, flags=re.DOTALL)
    assert "Vos réponses se contredisent" in sans_details


def test_chaque_reponse_porte_son_NIVEAU_et_son_ORIGINE() -> None:
    """🔴 Un fait sur l'infrastructure d'un client sans origine écrite ne se
    conteste pas, et il finit par se lire comme une mesure."""
    page = _page()
    assert "comment nous le savons" in page
    assert "d’où cela vient" in page
    assert "déclaré — vous l’avez dit" in page
    # 🔴 AUCUN champ n est `derive`, et la page ne doit pas le pretendre : la
    # seule derivation porte sur la source `connecteur`, par la matrice.
    assert "dérivé — établi depuis un artefact" not in page
    assert "est le seul <strong>dérivé</strong>" in page
    assert "matrice des topologies" in page


def test_les_niveaux_INATTEIGNABLES_sont_nommes_comme_tels() -> None:
    """⚠ `inspecté` et `mesuré` existent dans le vocabulaire et pas dans les
    faits. La page ne doit pas laisser croire l'inverse."""
    document = json.loads(SOURCE.read_text(encoding="utf-8"))
    niveaux = document["les_quatre_niveaux_de_connaissance"]
    for niveau in ("inspecte", "mesure"):
        assert "INATTEIGNABLE" in niveaux[niveau]
    # ⚠ Et `derive` n est PAS annonce inatteignable : la matrice le produit.
    assert "INATTEIGNABLE" not in niveaux["derive"]
    # 🔴 Et aucune reponse de la page ne les porte.
    for diag in document["diagnostics"]:
        for champ in diag["declaration"]["champs"].values():
            assert champ["niveau"] in ("declare", "derive")
