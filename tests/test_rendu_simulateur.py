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
    # Les trois titres de structure, plus un par profil. ⚠ Porte de 10 a 11 le
    # 2026-12-02 : le lot `E3` ajoute « Le travail humain ». Le compte reste
    # EXACT, jamais `>=` -- un nombre qui ne peut plus baisser ne detecte plus
    # la disparition d une section.
    assert page.count("<h2>") == 11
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


# --------------------------------------------------------------------------
# `E3` -- la jointure atteint enfin la surface
# --------------------------------------------------------------------------


def test_la_page_porte_le_vocabulaire_de_la_JOINTURE() -> None:
    """🔴 LE controle qui ferme `EVIDENCE-PRODUIT-03`.

    Mesure du 2026-12-02, AVANT ce lot : zero occurrence de `situation`,
    `fourchette`, `plancher`, `plafond`, `connecteur`, `campagne` et
    `topologie` dans cette page. La correction du proxy vivait dans le moteur,
    et le rendu continuait de repondre a la question d avant.

    ⚠ Le controle porte sur le VOCABULAIRE et non sur un nombre : une page qui
    ne peut pas NOMMER la variable corrigee ne peut pas la montrer. C est un
    garde-fou bon marche, et il attrape la regression la plus probable --
    quelqu un qui regenere la page sans la jointure.
    """
    page = _page().lower()
    for mot in (
        "situation",
        "fourchette",
        "plancher",
        "plafond",
        "connecteur",
        "campagne",
        "topo-",
    ):
        assert mot in page, f"la page ne NOMME pas {mot!r}"


def test_une_source_INCONNUE_rend_une_fourchette_et_non_un_nombre() -> None:
    """⚠ `inconnu` ne se tranche pas en silence. La page doit MONTRER les deux
    bornes, et dire pourquoi."""
    page = _page()
    assert "inconnue" in page.lower()
    assert ".." in page, "aucune fourchette n est rendue"
    assert "non renseignée" in page


def test_la_page_DIT_le_sens_des_deux_bornes() -> None:
    """Une fourchette sans le sens de ses bornes est deux nombres cote a cote.

    🔴 Publier le seul plafond ferait paraitre la couverture plus grande
    qu elle n est ACQUISE ; le seul plancher, plus petite qu elle ne peut ETRE.
    """
    page = _page().lower()
    assert "acquis" in page
    assert "au mieux" in page


def test_une_situation_SANS_aucune_source_rend_zero_et_le_dit() -> None:
    """🔴 Le sens que le proxy supprime ne pouvait JAMAIS rendre."""
    page = _page()
    assert "aucune_source" in page
    assert "0,00 h" in page


def test_la_page_montre_ce_qui_RESTE_a_la_charge_du_client() -> None:
    """Sans `ce_qui_manque`, une couverture PARTIELLE se lit comme une
    couverture."""
    page = _page()
    assert "reste à la charge du client" in page
    assert 'class="manque"' in page


def test_l_exclusion_de_la_zone_de_CITATION_reste_NARROWE() -> None:
    """🔴 Le garde-fou de l exclusion elle-meme.

    `td.manque` rapporte ce que le reglement ATTEND et que NeoMundi ne produit
    pas : il cite donc le vocabulaire du texte, « conforme » compris. Il est
    exclu de la partie affirmante. ⚠ Mais l exclusion doit rester etroite :
    exclure `table`, `td` nu ou `tr` aveuglerait le controle sur les colonnes
    qui AFFIRMENT.
    """
    import sys

    sys.path.insert(0, str(RACINE / "scripts"))
    from rendre_simulateur import BLOCS_DE_DENEGATION

    assert r'<td class="manque">.*?</td>' in BLOCS_DE_DENEGATION
    for trop_large in (r"<table.*?</table>", r"<td>.*?</td>", r"<tr>.*?</tr>"):
        assert trop_large not in BLOCS_DE_DENEGATION

    # 🟢 Et la contre-epreuve : le mot cite est bien PRESENT dans la page, donc
    # l exclusion sert vraiment a quelque chose. Si la citation disparaissait,
    # ce test le dirait au lieu de laisser l exclusion devenir decorative.
    assert "conforme" in _page().lower()


def test_les_decomptes_du_BANDEAU_sont_DERIVES_et_non_ecrits() -> None:
    """🔴 `EVIDENCE-PRODUIT-04`, dans cette page meme.

    Le bandeau annoncait « vingt-et-une durees et vingt-quatre parametres ».
    Les durees sont bien vingt-et-une ; les parametres sont DOUZE par jeu, et
    aucun ne porte `hypothese`, qui ne fait plus partie du domaine ferme.
    """
    page = _page()
    assert "vingt-et-une" not in page
    assert "vingt-quatre" not in page
    assert "hypothèse</code>" not in page
    assert "21 durées" in page
    assert "12 paramètres" in page


def test_la_page_explique_COMMENT_la_lire() -> None:
    """La sophistication reste dans l infrastructure ; la page, elle, doit etre
    lisible sans mode d emploi exterieur."""
    page = _page()
    assert "Comment lire cette page" in page
    assert "couverture potentielle" in page.lower()
    assert "situation déclarée" in page.lower()
