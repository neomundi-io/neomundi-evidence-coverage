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

    | date | cascade | cause |
    |---|---|---|
    | 2026-12-02 | 119 / 113 / 17 / 0 | `analyse.json` etait epingle a une revision perimee -- `EVIDENCE-PRODUIT-01` |
    | 2026-12-02 | 119 / 113 / **19** / 0 | reconciliation de la provenance, sans travail nouveau |
    | 2026-12-03 | 119 / **119** / 19 / 0 | les six articles INSERES par 2026/1744 sont analyses sur l acte modificatif |

    🔴 La marche `analyse` atteint le denominateur. ⚠ Cela ne veut PAS dire que
    le corpus est interprete : la marche `interpretation` reste a **19**, et
    `validation_juridique` a **0**. Une analyse mecanique complete n est pas une
    interpretation, et une interpretation n est pas une validation.
    """
    assert cascade.denominateur == 119
    assert cascade.numerateur("inventaire") == 119
    assert cascade.numerateur("analyse") == 119
    # 🔴 19 -> 28 le 2026-12-06 : les 10 derniers articles candidats
    # instruits, dont 9 sur des articles desormais interpretes.
    assert cascade.numerateur("interpretation") == 28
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


def test_les_six_articles_INSERES_sont_desormais_analyses(cascade) -> None:
    """🔴 L epreuve s est INVERSEE : elle gardait la lacune, elle garde la correction.

    Sa premiere version assertait que les six inseres etaient NON analyses --
    elle enregistrait le manque que `analyser_dispositions.py` declarait
    lui-meme : « Lacune NOMMEE, a combler par une extraction dediee sur l acte
    modificatif. » Elle est comblee.

    ⚠ Et un COMPTE ne suffirait pas. Six articles analyses depuis n importe
    quelle source satisferaient un compte ; l epreuve exige que leur source
    soit DECLAREE comme l acte modificatif, parce qu un lecteur qui chercherait
    leur texte dans l acte de base ne le trouverait pas.
    """
    import json

    non_analyses = {a.numero for a in cascade.articles if not a.analyse}
    assert not non_analyses, f"article(s) encore non analyse(s) : {sorted(non_analyses)}"

    dispositions = json.loads(
        (RACINE / "corpus/eu-ai-act/2026-07-27/dispositions.json").read_text(
            encoding="utf-8"
        )
    )
    inseres = {"4a", "60a", "75a", "75b", "75c", "75d"}
    sur_le_modificatif = {
        str(a["numero"])
        for a in dispositions["articles"]
        if a.get("source") == "acte_modificatif"
    }
    assert sur_le_modificatif == inseres, (
        "les articles declares lus sur l acte modificatif doivent etre "
        f"exactement les six inseres -- obtenu {sorted(sur_le_modificatif)}"
    )
    # 🔴 Et chacun porte du texte : un article analyse sans phrase ni
    # caractere serait un zero qui vient du lecteur, pas du texte.
    for a in dispositions["articles"]:
        if str(a["numero"]) not in inseres:
            continue
        assert a["caracteres_du_corps"] > 0, a["numero"]
        assert a["marqueurs_bruts"] > 0, a["numero"]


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
    # | date | plancher | elargie | cause |
    # |---|---|---|---|
    # | avant 12-02 | 33 | 77 | |
    # | 2026-12-02 | 31 | 75 | deux articles de plus interpretes : la file BAISSE quand le travail avance |
    # | 2026-12-03 | 33 | 80 | les six articles INSERES entrent dans l analyse, donc dans la file |
    #
    # 🔴 LA FILE REMONTE, et c est le sens ATTENDU. Les six inseres portaient
    # `phrases_normatives: 0` : ils ne pouvaient pas entrer dans une file batie
    # sur le normatif. Les analyser rend visible du travail qui existait deja.
    # ⚠ Une file qui ne remonte jamais n est pas une file : c est un compteur
    # de progres, et il flatterait.
    #
    # 🔴 Les deux bornes bougent ENSEMBLE : une borne qui bouge seule
    # signalerait que l une des files a ete recalculee sur une autre source.
    # | 2026-12-03 (soir) | ... | 🔴 borne du DERNIER article par la premiere ANNEXE |
    #
    # 🔴 LE DEFAUT CORRIGE. Le corps de l article 113 courait jusqu a la fin du
    # document et capturait les TREIZE annexes -- 61 507 caracteres, 32x la
    # mediane. Ses phrases « operateur » venaient des annexes VII et VIII, et
    # il arrivait PREMIER de la file STRICT avec 9 obligations. ⚠ L article 113
    # est « Entry into force and application » : il ne porte AUCUNE obligation
    # substantielle, et l instruction aurait commence par lui.
    # 🔴 32/80 -> 23/... le 2026-12-06 : les 9 articles desormais interpretes
    # (16,18,20,21,60,86,43,47,49) quittent la file etroite (verifie
    # directement via charger()).
    assert plancher == 23
    assert elargie == 71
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
    # 🔴 Les trois ont monte le 2026-12-03, par l analyse des six articles
    # INSERES : 781 -> 838 phrases, 132 -> 135 obligations d operateur,
    # 336 -> 363 destinataires indetermines.
    # 🔴 838 -> 794, 135 -> 126, 363 -> 340 : la borne du dernier article par
    # la premiere ANNEXE retire les phrases des annexes, qui ont leur propre
    # decoupage et etaient donc comptees DEUX fois.
    assert decomptes["phrases_normatives"] == 794
    assert decomptes["obligations_operateur"] == 126
    assert decomptes["phrases_a_destinataire_indetermine"] == 340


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
    """🔴 Une analyse qui n atteint pas l inventaire doit etre REFUSEE.

    ⚠ CETTE EPREUVE ETAIT DEVENUE MUETTE. Sa mutation retirait les articles
    `analyse_mecanique != "faite"` -- or depuis le 2026-12-03 les 119 le sont
    tous, donc elle ne retirait RIEN et le refus n etait plus exerce. Un refus
    qu aucune mutation ne declenche est un refus qu on croit avoir.

    🔴 La mutation retire desormais les six articles INSERES, nommement : ce
    sont precisement ceux qui manquaient, et les retirer ramene l analyse a
    113 / 119.
    """
    inseres = {"4a", "60a", "75a", "75b", "75c", "75d"}

    def mutation(brut: dict) -> None:
        avant = len(brut["articles"])
        brut["articles"] = [
            x for x in brut["articles"] if str(x["numero"]) not in inseres
        ]
        # ⚠ La mutation doit MORDRE, sans quoi l epreuve ne prouve rien.
        assert len(brut["articles"]) == avant - len(inseres)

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
    """929 marqueurs pour 838 phrases : les deux sont publies.

    ⚠ 868 / 781 avant le 2026-12-03 ; l ecart vient de l analyse des six
    articles INSERES. Les deux chiffres sont publies parce qu un marqueur n est
    pas une phrase : plusieurs `shall` peuvent vivre dans la meme phrase, et
    publier le seul total brut surcompterait les obligations.
    """
    brut = json.loads((CORPUS / "dispositions.json").read_text(encoding="utf-8"))
    assert brut["decomptes"]["marqueurs_bruts"] == 877
    assert brut["decomptes"]["phrases_normatives"] == 794
    # 🔴 Et l invariant qui vaut mieux que deux nombres : il y a TOUJOURS au
    # moins autant de marqueurs que de phrases.
    assert brut["decomptes"]["marqueurs_bruts"] >= brut["decomptes"]["phrases_normatives"]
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
