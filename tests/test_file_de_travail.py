"""Les controles de la file de travail adressee a la couche 3.

🔴 La propriete qui compte : cette file dit **ou regarder**, et elle dit aussi
qu elle n est **pas** un sur-ensemble de ce qui reste. Une file presentee comme
exhaustive ferait croire le chantier plus proche de la fin qu il ne l est.
"""

from __future__ import annotations

import json
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
FILE = RACINE / "corpus" / "eu-ai-act" / "2026-07-27" / "file-de-travail-couche-3.json"


def _file() -> dict:
    return json.loads(FILE.read_text(encoding="utf-8"))


def test_la_file_se_charge_et_porte_sa_provenance() -> None:
    brut = _file()
    assert brut["corpus_id"] == "eu-ai-act"
    assert brut["corpus_version"] == "2026-07-27"


def test_les_DEUX_perimetres_sont_coherents_avec_la_mesure_de_reference() -> None:
    """🔴 Le defaut corrige : ma premiere version ADDITIONNAIT les deux.

    Elle annoncait « 44 a instruire » quand la mesure de reference dit
    « 44 articles AU TOTAL », dont 17 deja instruits. Les deux nombres ne se
    reconciliaient pas, et un lecteur ne pouvait pas savoir lequel croire.
    """
    brut = _file()
    strict = brut["les_deux_perimetres"]["strict"]
    large = brut["les_deux_perimetres"]["large"]
    reference = brut["mesures_de_reference"]

    # Le total strict EGALE la mesure de reference de la cascade.
    assert strict["total"] == reference["articles_a_obligation_d_operateur_STRICT"]
    # 🔴 44 -> 46 le 2026-12-03 : l analyse des six articles INSERES par
    # 2026/1744 fait entrer deux articles de plus dans le perimetre strict.
    # ⚠ Le total MONTE quand l analyse s elargit, et c est le sens attendu :
    # une file qui ne monte jamais flatterait l avancement.
    # 🔴 46 -> 45 : la borne du dernier article retire l article 113, dont les
    # 9 « obligations d operateur » venaient des annexes VII et VIII.
    assert strict["total"] == 45
    # Et chaque perimetre se boucle : total = instruits + a instruire.
    assert strict["total"] == strict["deja_instruits"] + strict["a_instruire"]
    assert large["total"] == large["deja_instruits"] + large["a_instruire"]
    # | date | strict total / a instruire | large total / a instruire |
    # |---|---|---|
    # | 2026-12-02 | 44 / 31 | 55 / 42 |
    # | 2026-12-03 | **46 / 33** | **59 / 46** |
    # | 2026-12-06 | 45 / **23** | 58 / **36** -- instruction des 10 derniers
    #   articles candidats : 9 articles QUITTENT la file "a instruire".
    assert strict["a_instruire"] == 23
    assert large["total"] == 58
    assert large["a_instruire"] == 36
    # 🔴 L INVARIANT qui vaut mieux que quatre nombres : le large CONTIENT le
    # strict, donc son total ne peut pas etre inferieur.
    assert large["total"] >= strict["total"]
    assert large["a_instruire"] >= strict["a_instruire"]


def test_le_perimetre_LARGE_contient_le_perimetre_STRICT() -> None:
    """Si l inverse arrivait, l un des deux criteres serait faux."""
    brut = _file()
    strict = {x["article"] for x in brut["articles_a_instruire_perimetre_STRICT"]}
    large = {x["article"] for x in brut["articles_a_instruire_perimetre_LARGE"]}
    assert strict <= large
    # 11 -> 13 le 2026-12-03, par l analyse des six articles INSERES.
    assert len(large - strict) == 13  # inchange : l article 113 etait dans les deux


def test_SIX_articles_instruits_echappent_a_l_analyse_mecanique() -> None:
    """🔴 LE constat de cette file, et il la relativise elle-meme.

    Les articles 10 a 15 ne nomment aucun operateur dans leurs phrases
    normatives -- et la couche 3 les a pourtant instruits. Un lecteur lit mieux
    qu une expression rationnelle, et c est legitime : mais la consequence est
    que la file mecanique n est PAS un sur-ensemble de ce qui reste.
    """
    brut = _file()
    constat = brut["le_constat_le_plus_IMPORTANT"]
    assert constat["articles"] == ["10", "11", "12", "13", "14", "15"]
    assert "n est donc PAS un sur-ensemble" in constat["ce_que_cela_veut_dire"]
    # 🟢 Concordance interne : ces six-la sont exactement ceux dont il avait
    # deja ete mesure qu ils ne nomment aucun operateur -- la raison pour
    # laquelle la file de travail etroite de 33 est un PLANCHER.
    assert len(constat["articles"]) == 6


def test_la_file_declare_qu_elle_n_etend_PAS_le_referentiel() -> None:
    """🔴 Etendre un referentiel depuis un consommateur serait le FORKER."""
    brut = _file()
    deni = " ".join(brut["ce_que_ce_fichier_N_EST_PAS"])
    assert "FORKER" in deni
    assert "PAS une liste d exigences" in deni
    assert "INTERPRETATION" in deni


def test_la_file_dit_pourquoi_le_plafond_n_est_pas_l_effort_de_la_couche_4() -> None:
    brut = _file()
    pourquoi = brut["pourquoi_cette_demande_existe"]
    assert "importe 100 %" in pourquoi
    assert "c est le referentiel" in pourquoi


def test_chaque_article_a_instruire_porte_ses_DEUX_decomptes() -> None:
    """⚠ Les phrases a destinataire INDETERMINE sont comptees a part : ce n est
    pas une absence d obligation, c est une absence de certitude sur qui la
    porte."""
    brut = _file()
    for entree in brut["articles_a_instruire_perimetre_STRICT"]:
        assert int(entree["obligations_d_operateur"]) > 0
        assert int(entree["phrases_a_destinataire_indetermine"]) >= 0


def test_les_articles_a_COMPLETER_ne_sont_pas_comptes_comme_FAITS() -> None:
    """Un article instruit dont des phrases restent indeterminees n est pas
    « fait »."""
    brut = _file()
    # 🔴 18 -> 24 le 2026-12-06 : instruction des 10 derniers articles
    # candidats, dont plusieurs rejoignent "deja instruits a completer".
    assert brut["mesures_de_reference"]["articles_deja_instruits_a_completer"] == 24
    assert len(brut["articles_deja_instruits_a_completer"]) == 24


def test_l_annexe_IV_est_nommee_comme_le_gisement_NON_couvert() -> None:
    """⚠ Elle porte la liste des elements documentaires attendus, et sa
    decomposition demande une autre methode que celle des articles."""
    brut = _file()
    assert any("annexe IV" in x for x in brut["limites"])
    assert any("gisement le plus dense" in x for x in brut["limites"])
