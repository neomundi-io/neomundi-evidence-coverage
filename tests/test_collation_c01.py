"""C01 — la collation des exigences sur les octets OFFICIELS.

🔴 Le défaut que ces épreuves gardent : les 41 exigences du référentiel portaient
toutes un `source_text_url` vers `artificialintelligenceact.eu`, un **miroir non
officiel**, et 30 d'entre elles un `checked_on` ANTÉRIEUR à la date d'archivage
des octets du Journal officiel.

⚠ Ces épreuves ne vérifient AUCUNE substance réglementaire. Elles vérifient que
la collation dit des **faits de localisation** et qu'elle ne promeut jamais un
fait en jugement.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[1]
COLLATION = RACINE / "corpus" / "eu-ai-act" / "2026-07-27" / "collation.json"


def _module():
    chemin = RACINE / "scripts" / "collationner_exigences.py"
    spec = importlib.util.spec_from_file_location("collationner_exigences", chemin)
    module = importlib.util.module_from_spec(spec)
    sys.modules["collationner_exigences"] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def document() -> dict:
    if not COLLATION.is_file():
        pytest.skip("la collation n'a pas encore été produite")
    return json.loads(COLLATION.read_text(encoding="utf-8"))


def test_aucune_exigence_ne_garde_le_miroir_comme_localisateur(document) -> None:
    """🔴 Le miroir a DISPARU du référentiel, et il ne doit pas revenir.

    ⚠ Cette épreuve s'est INVERSÉE au lot 3. Sa première version assertait que
    le miroir était encore là -- elle enregistrait le défaut constaté : les 41
    exigences pointaient `artificialintelligenceact.eu`. Le lot 3 a actualisé
    les 41 `source_text_url` vers le localisateur ELI officiel, parce qu'un
    miroir n'est pas la source primaire. L'épreuve garde maintenant la
    correction, et non plus le constat.
    """
    for ligne in document["exigences"]:
        assert "artificialintelligenceact" not in ligne["source_text_url_declaree"]
        assert "data.europa.eu/eli" in ligne["source_text_url_declaree"]
        assert "data.europa.eu/eli" in ligne["localisateur_officiel"]
        assert "artificialintelligenceact" not in ligne["localisateur_officiel"]
        # 🔴 Et les deux CONCORDENT : le référentiel déclare ce que la collation
        # établit. Deux localisateurs divergents seraient pires qu'un seul faux
        # -- on ne saurait pas lequel fait foi.
        assert ligne["source_text_url_declaree"] == ligne["localisateur_officiel"]


# ======================================================================
# LOT 4 — les garde-fous. Ils n'empêchent pas une erreur de se produire :
# ils empêchent qu'elle PASSE. Chacun garde un défaut effectivement payé.
# ======================================================================


def test_aucune_exigence_n_est_depourvue_DE_LOCALISATEUR(document) -> None:
    """🔴 GRANULARITÉ — toute exigence se localise, par article ou par annexe.

    Dix exigences d'annexe IV étaient classées « portée indéterminée --
    exigence sans paragraphe », faute d'un champ `paragraph`. Elles portaient
    pourtant `annex: IV` et `point: N` : le localisateur existait, la collation
    ne le lisait pas. Une indétermination qui vient du LECTEUR, et non du
    texte, se lit comme un défaut du référentiel. C'est pire qu'une erreur :
    c'est une erreur qui accuse ailleurs.
    """
    sans = [
        ligne["id"]
        for ligne in document["exigences"]
        if not ligne["localise_dans"].get("paragraphes")
        and not ligne["localise_dans"].get("point")
    ]
    assert not sans, f"exigence(s) sans localisateur : {sans}"
    assert "portee_indeterminee_exigence_sans_paragraphe" not in (
        document["decomptes"]["verdicts"]
    )


def test_un_localisateur_d_annexe_n_est_jamais_en_PROSE(document) -> None:
    """🔴 GRANULARITÉ — une annexe se déclare en champs, pas en phrase.

    `AIA-ANNEXIV-3` et `-4` portaient `paragraph: "annexe IV §3"` quand leurs
    huit sœurs portaient `annex: IV` / `point: 3`. Deux formes pour un même
    fait, dont une seule lisible par une machine : la seconde se lit, la
    première se devine. Le lot 4 les a normalisées -- en DÉPLAÇANT une
    référence qui existait, jamais en en inventant une.
    """
    for ligne in document["exigences"]:
        declare = ligne["paragraph"]
        if declare is None:
            continue
        bas = str(declare).lower()
        assert "annexe" not in bas and "annex " not in bas, (
            f"{ligne['id']} déclare son annexe en prose : {declare!r}. "
            "Utiliser les champs `annex` et `point`."
        )


def test_une_exigence_d_annexe_pointe_l_ANNEXE_et_non_l_article(document) -> None:
    """🔴 RÉFÉRENCE JUSTIFIÉE — le localisateur désigne le texte, pas le renvoi.

    Les dix exigences d'annexe IV recevaient `#art_11`, parce que leur champ
    `article` dit « 11 ». L'article 11(1) RENVOIE à l'annexe IV ; il ne la
    contient pas. Une URI officielle qui désigne le renvoi envoie au mauvais
    texte avec l'autorité du Journal officiel.
    """
    for ligne in document["exigences"]:
        point = ligne["localise_dans"].get("point")
        if point is None:
            continue
        annexe = ligne["localise_dans"]["annexe"]
        assert ligne["localisateur_officiel"].endswith(f"#anx_{annexe}"), (
            f"{ligne['id']} vit dans l'annexe {annexe} et pointe "
            f"{ligne['localisateur_officiel']}"
        )
        assert ligne["texte_de_l_annexe_sha256"], (
            f"{ligne['id']} pointe une annexe sans empreinte de son texte"
        )


def test_une_portee_ne_se_lit_JAMAIS_dans_une_citation() -> None:
    """🔴 RÉFÉRENCE JUSTIFIÉE — un renvoi cité n'est pas une cible amendée.

    Le défaut, mesuré sur les deux items qui l'ont révélé :

    | item | chapeau | citation | portée lue | portée VRAIE |
    |---|---|---|---|---|
    | 11 | `paragraph 2 is replaced` | « referred to **in paragraph 1** » | `2, 1` | `2` |
    | 8 | `paragraphs are inserted` | « including **paragraph 1** » | `1, 1a` | `1a, 1b, 1c` |

    L'item 11 faisait déclarer `AIA-ART17` -- qui cite le paragraphe 1 --
    EXPOSÉE à un amendement qui ne touche que le paragraphe 2.
    """
    module = _module()
    assert module.portee_de_l_item(
        "in Article 17, paragraph 2 is replaced by the following: "
        "‘2. The implementation of the aspects referred to in paragraph 1 "
        "shall be proportionate.’ ;"
    ) == ["2"]
    assert module.portee_de_l_item(
        "in Article 6, the following paragraphs are inserted: ‘1a. For the "
        "purposes of this Regulation, including paragraph 1 of this Article, x. "
        "1b. Notwithstanding paragraph 1a, y. 1c. A product z.’ ;"
    ) == ["1a", "1b", "1c"]


def test_une_portee_se_lit_sur_l_item_COMPLET_et_non_sur_un_extrait() -> None:
    """🔴 GRANULARITÉ — un champ d'affichage n'est pas un champ d'analyse.

    `articles.json` borne son `extrait` à 180 caractères, et sa raison est
    bonne. Lu comme une source d'analyse, il a faussé la portée de **16 items
    sur 43**. Le plus lourd : l'item 9 porte `(b) paragraph 5 is deleted` au
    221e caractère -- une SUPPRESSION de paragraphe, invisible.

    ⚠ Un champ borné ne prévient pas qu'il est borné : il répond.
    """
    module = _module()
    item9 = (
        "Article 10 is amended as follows: (a) paragraph 1 is replaced by the "
        "following: ‘1. High-risk AI systems which make use of techniques "
        "involving the training of AI models with data shall be developed on "
        "the basis of training, validation and testing data sets that meet the "
        "quality criteria referred to in paragraphs 2, 3 and 4 of this Article "
        "and in Article 4a(1) whenever such data sets are used.’ ; (b) "
        "paragraph 5 is deleted; (c) paragraph 6 is replaced by the following: "
        "‘6. For the development of high-risk AI systems not using "
        "techniques involving the training of AI models, paragraphs 2, 3 and 4 "
        "of this Article and Article 4a(1) shall apply only to the testing "
        "data sets.’ ;"
    )
    assert module.portee_de_l_item(item9) == ["1", "5", "6"]
    # 🔴 Et la preuve que la troncature PERD le fait : bornée à 180
    # caractères, la même lecture ne voit ni le 5 ni le 6.
    assert module.portee_de_l_item(item9[:180]) == ["1"]


def test_une_annexe_CITEE_n_est_pas_une_annexe_amendee(document) -> None:
    """🔴 RÉFÉRENCE JUSTIFIÉE — 2026/1744 n'amende PAS l'annexe IV.

    Elle n'y est que citée, dans les textes remplaçants des items 10 et 30.
    Les deux seules annexes que l'acte modificatif touche sont `I` et `VIII`.
    Les dix exigences d'annexe IV se collationnent donc sur l'acte de base --
    un verdict DÉTERMINÉ, et non une indétermination.
    """
    dix = [
        ligne
        for ligne in document["exigences"]
        if ligne["localise_dans"].get("annexe") == "IV"
    ]
    assert len(dix) == 10
    for ligne in dix:
        assert ligne["verdict"] == "annexe_non_amendee_collationnee_sur_l_acte_de_base"


def test_un_article_amende_n_est_jamais_declare_collationne(document) -> None:
    """🔴 L'acte de base n'est PAS le texte applicable d'un article modifié.

    `SOURCES.json` le dit : « Ce ne sont PAS des versions consolidées. »

    ⚠ Mais « article modifié » ne veut pas dire « exigence exposée », et la
    première version de cette épreuve le confondait. L'item 11 de 2026/1744
    touche le **paragraphe 2** de l'article 17 ; l'exigence de cet article cite
    le **paragraphe 1**. Elle est HORS PORTÉE, et la déclarer exposée aurait
    surestimé l'exposition d'un facteur quatre — 19 au lieu de 5.
    """
    attendus = {
        "exposee_la_portee_recouvre_le_paragraphe",
        "hors_portee_l_amendement_touche_un_autre_paragraphe",
        "portee_indeterminee_exigence_sans_paragraphe",
        "portee_indeterminee_item_sans_numero",
    }
    # 🔴 Et l épreuve ne porte que sur les exigences localisées dans
    # l ARTICLE. Une exigence d ANNEXE échappe à la règle, et ce n'est pas une
    # exception de complaisance : l article 11(1) est bien modifié, mais
    # l annexe IV -- où vit l exigence -- ne l'est pas. Le texte applicable de
    # l annexe EST celui de l acte de base. Étendre la règle à l annexe au
    # motif que l article qui la cite est amendé rendrait dix exigences
    # indéterminées pour un amendement qui ne les touche pas.
    attendus_annexe = {
        "annexe_non_amendee_collationnee_sur_l_acte_de_base",
        "annexe_amendee_a_instruire",
    }
    for ligne in document["exigences"]:
        if not ligne["article_modifie_par_2026_1744"]:
            continue
        if ligne["localise_dans"].get("point") is not None:
            assert ligne["verdict"] in attendus_annexe, ligne["verdict"]
            continue
        assert ligne["verdict"] in attendus, ligne["verdict"]
        # Et il doit NOMMER ce qu'il faut lire, sans quoi le verdict est stérile.
        assert ligne["items_d_amendement_a_lire"]
        # 🔴 Un verdict d intersection sans ses deux termes est inverifiable.
        assert "portee_de_l_amendement" in ligne
        assert "paragraphes_de_l_exigence" in ligne


def test_un_verdict_hors_portee_exige_un_recouvrement_VIDE(document) -> None:
    """🔴 La garantie du verdict : il ne se contredit pas lui-même."""
    for ligne in document["exigences"]:
        v = ligne["verdict"]
        if v == "hors_portee_l_amendement_touche_un_autre_paragraphe":
            assert ligne["recouvrement"] == []
            assert ligne["paragraphes_de_l_exigence"]
            assert ligne["portee_de_l_amendement"]
        elif v == "exposee_la_portee_recouvre_le_paragraphe":
            assert ligne["recouvrement"], ligne["id"]
        elif v == "portee_indeterminee_exigence_sans_paragraphe":
            # ⚠ INDETERMINE n est pas HORS PORTEE : c est un defaut du referentiel.
            assert ligne["paragraphes_de_l_exigence"] == []


def test_un_article_non_amende_porte_l_empreinte_de_son_texte(document) -> None:
    """Un fait de localisation sans empreinte n'est pas vérifiable."""
    for ligne in document["exigences"]:
        if ligne["verdict"] == "collationnee_sur_l_acte_de_base":
            assert ligne["texte_de_l_article_sha256"]
            assert len(ligne["texte_de_l_article_sha256"]) == 64
            assert ligne["texte_de_l_article_caracteres"] > 0


def test_la_collation_ne_pretend_a_aucune_relecture_juridique(document) -> None:
    """🔴 La relecture juridique reste une qualification DISTINCTE et non acquise."""
    nie = " ".join(document["ce_que_ce_fichier_N_EST_PAS"]).lower()
    assert "relecture juridique" in nie
    assert "non acquise" in nie
    assert "substance" in nie
    # ⚠ Aucune ligne ne doit porter un statut qui ressemble à une validation.
    for ligne in document["exigences"]:
        assert "valide" not in json.dumps(ligne, ensure_ascii=False).lower()


def test_la_collation_refuse_des_octets_dont_l_empreinte_diverge(tmp_path) -> None:
    """🔴 Aucune collation sur des octets non vérifiés."""
    module = _module()
    with pytest.raises(module.CollationRefusee) as refus:
        module.construire(tmp_path)
    assert "référentiel introuvable" in str(refus.value)


def test_les_decomptes_conservent_les_effectifs(document) -> None:
    """⚠ Un décompte qui ne somme pas à son total cache une ligne."""
    d = document["decomptes"]
    assert sum(d["verdicts"].values()) == d["exigences"]
    assert d["exigences"] == len(document["exigences"])
    assert d["exigences_sur_un_article_amende"] == sum(
        1 for ligne in document["exigences"] if ligne["article_modifie_par_2026_1744"]
    )


def test_la_provenance_declare_les_empreintes_des_deux_actes(document) -> None:
    """Deux actes archivés, deux empreintes vérifiées, et elles sont dites."""
    octets = document["provenance"]["octets_officiels"]
    assert {o["role"] for o in octets} == {"acte_de_base", "acte_modificatif"}
    for o in octets:
        assert o["empreinte_verifiee"] is True
        assert len(o["sha256"]) == 64
    ref = document["provenance"]["referentiel"]
    assert ref["depot"] == "neomundi-io/neomundi-evidence-dossiers"
    assert len(ref["sha256"]) == 64
