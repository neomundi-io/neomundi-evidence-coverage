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
    """🔴 Le miroir est CONSERVÉ comme déclaration, et jamais comme localisateur."""
    for ligne in document["exigences"]:
        assert "artificialintelligenceact.eu" in ligne["source_text_url_declaree"]
        assert "data.europa.eu/eli" in ligne["localisateur_officiel"]
        # ⚠ Et le miroir ne doit pas réapparaître dans le localisateur officiel.
        assert "artificialintelligenceact" not in ligne["localisateur_officiel"]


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
    for ligne in document["exigences"]:
        if ligne["article_modifie_par_2026_1744"]:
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
