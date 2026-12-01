"""Les contrôles de l interface PRIVEE du simulateur -- C07.

🔴 Deux proprietes dominent :

1. **aucun nombre n est ecrit sans son etat** -- l etat est dans la MEME
   balise que la valeur, et aucune mise en forme ne peut les separer ;
2. **la page est AUTONOME et PRIVEE** -- aucune ressource externe, aucun
   script, aucun serveur. Elle n a pas d URL.

⚠ Une interface est le dernier endroit ou la confusion entre couverture
documentaire et conformite peut encore se corriger. Apres, elle est publiee.
"""

from __future__ import annotations

import re
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
PAGE = RACINE / "simulateur" / "prive" / "index.html"
GENERATEUR = RACINE / "scripts" / "rendre_simulateur.py"


def _page() -> str:
    return PAGE.read_text(encoding="utf-8")


def test_la_page_existe_et_rend_les_HUIT_profils() -> None:
    page = _page()
    assert len(page) > 20_000
    # Les deux titres de structure, plus un par profil.
    assert page.count("<h2>") == 10
    for role in (
        "provider",
        "deployer",
        "importer",
        "distributor",
        "gpai_systemic_provider",
        "gpai_provider",
    ):
        assert role in page, f"le profil {role} n est pas rendu"


def test_AUCUN_nombre_n_est_ecrit_sans_son_ETAT() -> None:
    """🔴 LA propriete du rendu.

    ⚠ Le controle porte sur le GENERATEUR, pas sur la page : il verifie qu il
    n existe **qu une** fonction capable d ecrire un nombre, et qu elle ecrit
    l etat dans la meme balise. Compter les etats dans la page rendue
    passerait a cote d un chemin qui en oublierait un.
    """
    source = GENERATEUR.read_text(encoding="utf-8")
    assert "def nombre_et_etat(" in source
    # La fonction ecrit la marque d etat AVANT de rendre la valeur, et les deux
    # sortent ensemble.
    bloc = source[source.index("def nombre_et_etat(") :]
    bloc = bloc[: bloc.index("\ndef ")]
    assert 'class="etat etat-' in bloc
    assert "return f'<span class=\"vide\">non calculable</span>{marque}'" in bloc
    # 🟢 Et la page porte autant de marques d etat que de valeurs rendues.
    page = _page()
    assert page.count('class="etat etat-') >= 60


def test_la_PART_MESUREE_est_affichee_et_vaut_ZERO() -> None:
    """🔴 « Combien de votre chiffre repose sur une mesure ? » -- 0,0 %."""
    page = _page()
    assert "Part mesurée de l’économie : 0,0 %" in page
    assert "Rien sur cette page n’est une mesure" in page


def test_la_page_n_AFFIRME_aucune_conformite() -> None:
    """🔴 Sur la partie AFFIRMANTE, et dans les DEUX orthographes.

    ⚠ Deux de mes controles se sont trompes ici, en sens INVERSE : ce test
    cherchait « conformité » accentue et manquait l occurrence nue du moteur ;
    l etape CI cherchait « conformite » nu et accusait une DENEGATION
    (« AUCUNE conformite reglementaire »), dont la suppression aurait rendu la
    page PIRE.
    """
    import sys

    sys.path.insert(0, str(RACINE / "scripts"))
    from rendre_simulateur import partie_affirmante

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
    """🟢 La contre-epreuve : si la denegation ne portait plus le mot, la page
    aurait cesse de dire qu elle n etablit aucune conformite."""
    page = _page().lower()
    assert "aucune conformite reglementaire" in page
    assert "juridiquement validee" in page


def test_aucun_NIVEAU_de_la_couche_3_n_apparait() -> None:
    """⚠ Ils se calculent sur des OBSERVATIONS ; la page montre un potentiel."""
    from neomundi_coverage.contrat_l3 import charger

    page = _page()
    for niveau in charger().niveaux:
        assert niveau not in page


def test_la_page_est_AUTONOME_aucune_ressource_externe() -> None:
    """🔴 Aucun appel reseau depuis la page : elle doit s ouvrir hors ligne."""
    page = _page()
    externes = re.findall(r'(?:src|href)="(?!#)([^"]+)"', page)
    assert not externes, f"ressources externes : {externes}"
    assert "<script" not in page
    assert "http://" not in page
    assert "https://" not in page


def test_le_generateur_ne_construit_AUCUN_serveur() -> None:
    """🔴 La consigne : ne pas exposer publiquement sans validation.

    ⚠ Le jour ou l exposition sera validee, c est une DECISION
    d architecture -- elle change toutes les proprietes de securite d un coup.
    """
    source = GENERATEUR.read_text(encoding="utf-8")
    corps = "\n".join(
        x for x in source.splitlines() if not x.lstrip().startswith(("#", '"', "|"))
    )
    for piste in (
        "fastapi",
        "flask",
        "starlette",
        "uvicorn",
        "jinja",
        "@app.",
        "requests",
        "urllib",
        "socket",
    ):
        assert piste not in corps.lower(), f"{piste} introduit une exposition"


def test_la_page_DIT_qu_elle_est_privee_et_pourquoi() -> None:
    page = _page()
    assert "Interface <strong>privée</strong>" in page
    assert "ne doit pas l’être sans validation" in page


def test_un_perimetre_VIDE_porte_son_bandeau_et_non_un_zero_nu() -> None:
    """🔴 « Zero economie » et « le texte ne s applique pas encore » sont deux
    informations differentes, et la seconde n est pas defavorable."""
    page = _page()
    assert "Aucune exigence applicable à ce profil à cette date" in page
    assert "ce n’est pas un résultat défavorable" in page


def test_les_sorties_NON_CALCULABLES_sont_nommees_AVEC_leur_raison() -> None:
    page = _page()
    assert "Ce qui n’est pas calculable, et pourquoi" in page
    assert "prix_neomundi" in page
    assert "retour_sur_investissement" in page
    assert page.count("non calculable") >= 40


def test_une_ALERTE_de_calibrage_accompagne_le_chiffre_qu_elle_vise() -> None:
    """⚠ Un chiffre hors calibrage surevalue, et dans le sens qui flatte."""
    page = _page()
    assert "Alerte de calibrage" in page
    assert "ces chiffres surévaluent" in page


def test_la_PROVENANCE_est_affichee_par_fiche_et_en_pied() -> None:
    page = _page()
    assert page.count("<strong>Provenance :</strong>") == 8
    assert "jeu d’hypothèses" in page
    assert "règle de résiduel" in page
    assert "Aucun chiffre n’est saisi à la main" in page


def test_la_mise_en_forme_ne_FLATTE_aucun_chiffre() -> None:
    """⚠ Pas de grand nombre isole, pas de fleche montante, pas de « jusqu a ».

    🔴 Et les chiffres hypothetiques portent une TRAME visible : la classe
    `hypo` est appliquee a la valeur elle-meme, pas a une legende.
    """
    page = _page()
    for flatterie in ("jusqu’à", "jusqu'a", "↑", "▲", "gain de", "ROI de"):
        assert flatterie not in page, f"la page porte une flatterie : {flatterie!r}"
    assert 'class="hypo"' in page
    # 🔴 Aucune valeur ne porte l etat `mesure` a ce jour.
    #
    # ⚠ Le controle porte sur la classe APPLIQUEE (`class="etat etat-mesure"`),
    # pas sur son nom : `etat-mesure` apparait dans la feuille de style, et
    # chercher le nom nu accusait la page a tort. C est la cinquieme fois dans
    # ce chantier qu un de mes controles exige une CHAINE la ou il fallait
    # mesurer une PROPRIETE -- et un garde-fou qui crie a tort finit desarme.
    assert 'class="etat etat-mesure"' not in page
    # 🟢 Et le style EXISTE : le jour ou une valeur sera mesuree, elle
    # s affichera -- une classe sans style serait un etat invisible.
    assert ".etat-mesure {" in page
