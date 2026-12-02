"""Les quatre niveaux ne se confondent jamais, et la cascade dit ou est le travail.

🔴 Le constat du 2026-12-01, et il est severe : **119 inventories, 113 analyses,
17 interpretes, 0 valides juridiquement**. Dire « 119 articles analyses »
confondrait le niveau 1 avec le niveau 2 ; dire « 17 articles traites »
confondrait le niveau 3 avec le niveau 4.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from neomundi_coverage.niveaux import (
    NIVEAUX,
    NiveauxRefuses,
    charger,
    interpretes_sans_analyse,
)

RACINE = Path(__file__).resolve().parents[1]
CORPUS = RACINE / "corpus" / "eu-ai-act" / "2026-07-27"


@pytest.fixture(scope="module")
def cascade():
    return charger(CORPUS)


# --------------------------------------------------------------------------
# La cascade
# --------------------------------------------------------------------------


def test_la_cascade_est_119_113_19_0(cascade) -> None:
    """🔴 Les quatre marches, et aucune ne se deduit d une autre.

    ⚠ La marche `interpretation` est passee de 17 a 19 le 2026-12-02 : non pas
    par un travail nouveau, mais parce que `analyse.json` etait epingle a une
    revision perimee du referentiel -- `EVIDENCE-PRODUIT-01`.
    """
    assert cascade.denominateur == 119
    assert cascade.numerateur("inventaire") == 119
    assert cascade.numerateur("analyse") == 113
    assert cascade.numerateur("interpretation") == 19
    assert cascade.numerateur("validation_juridique") == 0


def test_la_cascade_est_DECROISSANTE_et_ce_n_est_pas_une_obligation(cascade) -> None:
    """⚠ Elle l est aujourd hui ; rien ne l impose.

    Un article pourrait etre interprete sans avoir ete analyse mecaniquement --
    les trente exigences du referentiel ont ete tirees a la main, avant toute
    extraction. `interpretes_sans_analyse` existe pour l EXPOSER plutot que
    pour l interdire, et il rend vide aujourd hui.
    """
    marches = [cascade.numerateur(n) for n in NIVEAUX]
    assert marches == sorted(marches, reverse=True)
    assert interpretes_sans_analyse(cascade) == ()


def test_le_niveau_4_est_a_ZERO_et_not_reviewed_n_est_pas_neutre(cascade) -> None:
    """🔴 `not_reviewed` est un niveau 4 ABSENT, pas un niveau 4 neutre."""
    assert cascade.numerateur("validation_juridique") == 0
    assert all(not a.valide_juridiquement for a in cascade.articles)


def test_les_six_articles_NON_analyses_sont_les_inseres(cascade) -> None:
    """Leur texte vit dans une citation de l acte modificatif."""
    non_analyses = {a.numero for a in cascade.articles if not a.analyse}
    assert non_analyses == {"4a", "60a", "75a", "75b", "75c", "75d"}


# --------------------------------------------------------------------------
# 🔴 La file de travail, et le fait que l etroite soit un plancher
# --------------------------------------------------------------------------


def test_les_articles_10_a_15_ne_nomment_AUCUN_operateur(cascade) -> None:
    """🔴 LA mesure qui interdit de prendre `operateur` pour l applicabilite.

    Les six articles qui portent le coeur des exigences haut risque --
    gouvernance des donnees, documentation, journalisation, transparence,
    controle humain, exactitude -- ecrivent « High-risk AI systems shall... ».
    Le porteur est designe par l article 16.

    Si ce cas echoue un jour, ce n est pas l extracteur qui a change : c est le
    texte, ou la methode de classement, et la file de travail doit etre relue.
    """
    par_numero = {a.numero: a for a in cascade.articles}
    for numero in ("10", "11", "12", "13", "14", "15"):
        article = par_numero[numero]
        assert article.obligations_operateur == 0, (
            f"l article {numero} nomme desormais un operateur : la file de "
            "travail etroite doit etre relue"
        )
        assert article.phrases_indeterminees > 0, numero
        assert article.interprete, (
            f"l article {numero} porte le coeur des exigences haut risque et "
            "n est plus interprete"
        )


def test_la_file_etroite_est_un_PLANCHER_et_l_elargie_la_borne(cascade) -> None:
    """Les deux bornes sortent ensemble, et dans cet ordre."""
    plancher = len(cascade.file_de_travail)
    elargie = len(cascade.file_de_travail_elargie)
    # ⚠ Les DEUX bornes ont baisse de deux le 2026-12-02 -- 33 -> 31 et
    # 77 -> 75 : deux articles de plus sont interpretes, donc deux de moins
    # restent a instruire. La file baisse quand le travail avance, c est le
    # sens attendu, et les comptes restent EXACTS pour que l autre sens se
    # voie. 🔴 Les deux bougent ENSEMBLE, et il faut que ce soit le cas : une
    # borne qui bouge seule signalerait que l une des deux files a ete
    # recalculee sur une autre source que l autre.
    assert plancher == 31
    assert elargie == 75
    assert plancher < elargie, (
        "la file elargie doit contenir l etroite : un article a operateur nomme "
        "porte par construction du normatif"
    )
    etroits = {a.numero for a in cascade.file_de_travail}
    larges = {a.numero for a in cascade.file_de_travail_elargie}
    assert etroits <= larges


def test_aucun_article_INTERPRETE_n_est_dans_une_file(cascade) -> None:
    """Les files sont ce qui RESTE a faire, pas ce qui est fait."""
    interpretes = {a.numero for a in cascade.articles if a.interprete}
    assert interpretes.isdisjoint({a.numero for a in cascade.file_de_travail})
    assert interpretes.isdisjoint(
        {a.numero for a in cascade.file_de_travail_elargie}
    )


def test_les_decomptes_publient_les_DEUX_files(cascade) -> None:
    """🔴 Publier la seule etroite ferait paraitre le travail plus petit."""
    decomptes = cascade.decomptes()
    assert "file_de_travail_plancher" in decomptes
    assert "file_de_travail_elargie" in decomptes
    assert decomptes["phrases_normatives"] == 781
    assert decomptes["obligations_operateur"] == 132
    assert decomptes["phrases_a_destinataire_indetermine"] == 336


# --------------------------------------------------------------------------
# Les refus
# --------------------------------------------------------------------------


def _corpus_modifie(tmp_path: Path, fichier: str, mutation) -> Path:
    racine = tmp_path / "corpus"
    racine.mkdir()
    for nom in ("articles.json", "dispositions.json", "analyse.json"):
        (racine / nom).write_bytes((CORPUS / nom).read_bytes())
    brut = json.loads((racine / fichier).read_text(encoding="utf-8"))
    mutation(brut)
    (racine / fichier).write_text(
        json.dumps(brut, ensure_ascii=False), encoding="utf-8"
    )
    return racine


def test_une_analyse_qui_ne_couvre_PAS_l_inventaire_est_refusee(
    tmp_path: Path,
) -> None:
    """🔴 Reduite aux articles analyses, elle rendrait 113 / 113."""

    def mutation(brut: dict) -> None:
        brut["articles"] = [
            x for x in brut["articles"] if x["analyse_mecanique"] == "faite"
        ]

    with pytest.raises(NiveauxRefuses, match="ne couvre pas l inventaire"):
        charger(_corpus_modifie(tmp_path, "dispositions.json", mutation))


def test_une_interpretation_qui_ne_couvre_PAS_l_inventaire_est_refusee(
    tmp_path: Path,
) -> None:
    """🔴 Reduite aux articles interpretes, elle rendrait 17 / 17 = 100 %."""

    def mutation(brut: dict) -> None:
        brut["articles"] = [x for x in brut["articles"] if x["exigences"]]

    with pytest.raises(NiveauxRefuses, match="ne couvre pas l inventaire"):
        charger(_corpus_modifie(tmp_path, "analyse.json", mutation))


def test_un_artefact_d_un_AUTRE_corpus_est_refuse(tmp_path: Path) -> None:
    def mutation(brut: dict) -> None:
        brut["corpus_version"] = "2024-07-12"

    with pytest.raises(NiveauxRefuses, match="2024-07-12"):
        charger(_corpus_modifie(tmp_path, "dispositions.json", mutation))


def test_un_artefact_de_niveau_absent_se_DECLARE_absent(tmp_path: Path) -> None:
    racine = tmp_path / "partiel"
    racine.mkdir()
    (racine / "articles.json").write_bytes((CORPUS / "articles.json").read_bytes())
    with pytest.raises(NiveauxRefuses, match="analyse \\(niveau 2\\) absent"):
        charger(racine)


def test_un_niveau_hors_du_domaine_ferme_est_refuse(cascade) -> None:
    with pytest.raises(NiveauxRefuses, match="hors du domaine ferme"):
        cascade.numerateur("a_peu_pres_analyse")


# --------------------------------------------------------------------------
# La methode d analyse declare ce qu elle n etablit pas
# --------------------------------------------------------------------------


def test_la_methode_declare_la_variante_ECARTEE_et_son_effet() -> None:
    """🔴 `COV-006` : la premiere methode sous-comptait, et dans le bon sens.

    Elle captait la fin d un groupe nominal au lieu de son sujet, et rendait 74
    obligations d operateur sur 32 articles la ou le texte en porte 132 sur 44.
    Le fichier engendre doit porter cette mesure : une methode jetee sans trace
    se reinvente.
    """
    brut = json.loads((CORPUS / "dispositions.json").read_text(encoding="utf-8"))
    ecartee = brut["methode"]["methode_ECARTEE"]
    assert "74" in ecartee and "132" in ecartee
    assert "32" in ecartee and "44" in ecartee
    assert "COV-006" in ecartee


def test_la_methode_declare_l_unite_ET_le_chiffre_brut() -> None:
    """868 marqueurs pour 781 phrases : les deux sont publies."""
    brut = json.loads((CORPUS / "dispositions.json").read_text(encoding="utf-8"))
    assert brut["decomptes"]["marqueurs_bruts"] == 868
    assert brut["decomptes"]["phrases_normatives"] == 781
    assert "PHRASE" in brut["methode"]["unite"]


def test_la_methode_nomme_ce_qu_elle_n_etablit_PAS() -> None:
    brut = json.loads((CORPUS / "dispositions.json").read_text(encoding="utf-8"))
    reserves = brut["methode"]["ce_que_la_methode_N_ETABLIT_PAS"]
    assert len(reserves) >= 5
    joint = " ".join(reserves)
    # Les trois reserves qui comptent le plus.
    assert "pas une lecture juridique" in joint
    assert "ANALYSER" in joint, "le troisieme verbe de l article 72(2)"
    assert "ANNEXES" in joint, "les annexes ne sont pas analysees dans ce lot"


def test_les_annexes_ne_sont_PAS_analysees_et_le_fichier_le_dit() -> None:
    """⚠ L annexe IV porte des elements documentaires attendus, et elle attend."""
    brut = json.loads((CORPUS / "dispositions.json").read_text(encoding="utf-8"))
    assert "articles" in brut
    assert "annexes" not in brut
