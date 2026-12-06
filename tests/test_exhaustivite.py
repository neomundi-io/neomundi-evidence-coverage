"""L axe 1 : ses deux termes, ses refus, et les pieges qu il rend impossibles.

🔴 Le chiffre que ce module rend aujourd hui est **28 / 119**. Il est bas, et
c est le constat : le referentiel de la couche 3 porte cinquante-et-une
exigences tirees de vingt-huit articles (19 -> 28 le 2026-12-06, instruction
des 10 derniers articles candidats). Tout ce qui ferait monter ce chiffre sans
travail supplementaire serait un defaut, et plusieurs cas ci-dessous existent
pour les nommer.

⚠ Il a dit **17 / 119** jusqu au 2026-12-02, et c etait FAUX : `analyse.json`
restait epingle a la revision d avant l extension du referentiel, et rien ne
comparait les provenances entre elles. C est `EVIDENCE-PRODUIT-01`, et la porte
qui le ferme est `scripts/verifier_provenances.py`. 🔴 L erreur allait dans le
sens qui SOUS-ESTIME NeoMundi -- et c est pour cela qu elle a survecu : personne
ne relit un chiffre prudent.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from neomundi_coverage.corpus import charger as charger_corpus
from neomundi_coverage.exhaustivite import (
    ETATS,
    AnalyseRefusee,
    Axe,
    charger,
)

RACINE = Path(__file__).resolve().parents[1]
CORPUS = RACINE / "corpus" / "eu-ai-act" / "2026-07-27"


@pytest.fixture(scope="module")
def corpus():
    return charger_corpus(CORPUS)


@pytest.fixture(scope="module")
def axe(corpus):
    return charger(CORPUS, corpus)


# --------------------------------------------------------------------------
# Le constat, tel qu il est
# --------------------------------------------------------------------------


def test_l_axe_1_vaut_19_sur_119(axe) -> None:
    """🔴 Le premier chiffre reel du Goal, et il est bas.

    La demonstration visee presente « les 113 articles analyses ». Le constat
    du 2026-12-06 est **28 articles sur 119**, pour **51** exigences atomiques.
    L ecart n est pas une mauvaise nouvelle a cacher : c est la mesure qui dit
    ou est le travail.

    ⚠ Le compte reste EXACT, jamais `>=` : un nombre qui ne peut plus baisser
    ne detecte plus une perte.
    """
    # 🔴 19 -> 28 le 2026-12-06 : instruction des 10 derniers articles
    # candidats, dont 9 sur des articles (16,18,20,21,60,86,43,47,49) qui
    # n'avaient encore aucune exigence.
    assert axe.articles.numerateur == 28
    assert axe.articles.denominateur == 119
    # 🔴 41 -> 51 le 2026-12-06.
    assert axe.exigences_atomiques == 51


def test_les_30_exigences_ne_font_PAS_30_sur_119(axe) -> None:
    """⚠ Trente exigences sur dix-sept articles ne font pas « 30/119 ».

    L axe 1 compte des ARTICLES. Melanger les deux unites gonflerait le
    numerateur de treize sans qu un seul article de plus ait ete lu.
    """
    assert axe.exigences_atomiques > axe.articles.numerateur
    assert axe.articles.numerateur == axe.par_etat["exigences_extraites"]


def test_la_somme_des_etats_est_le_denominateur(axe) -> None:
    assert sum(axe.par_etat.values()) == axe.articles.denominateur
    assert set(axe.par_etat) == set(ETATS)


def test_aucune_interpretation_n_est_relue(axe) -> None:
    """🔴 `not_reviewed` sur les 119 lignes, et il faut que cela se voie."""
    assert axe.revues_juridiques == {"not_reviewed": 119}


def test_la_provenance_du_jugement_est_declaree(axe) -> None:
    """Un etat d analyse sans provenance serait orphelin et irrefutable."""
    assert len(str(axe.provenance["commit"])) == 40
    assert len(str(axe.provenance["sha256"])) == 64
    assert axe.provenance["status_du_referentiel"] == "proposed"


# --------------------------------------------------------------------------
# Ce que l axe refuse de rendre
# --------------------------------------------------------------------------


def test_un_denominateur_nul_rend_NON_CALCULABLE_et_jamais_zero() -> None:
    """🔴 `0 %` ferait lire « rien n est analyse » pour « la question ne se pose pas »."""
    vide = Axe(signifie="rien a compter", numerateur=0, denominateur=0)
    assert vide.taux is None
    assert vide.calculable is False


def test_un_numerateur_au_dessus_de_son_denominateur_est_REFUSE() -> None:
    """Le seul garde-fou qui attrape un double compte, et il rendrait > 100 %."""
    with pytest.raises(AnalyseRefusee, match="compte deux fois"):
        Axe(signifie="double compte", numerateur=120, denominateur=119)


def test_un_effectif_negatif_est_refuse() -> None:
    with pytest.raises(AnalyseRefusee, match="negatifs"):
        Axe(signifie="impossible", numerateur=-1, denominateur=10)


def test_le_taux_ne_voyage_jamais_sans_ses_deux_termes(axe) -> None:
    """Un pourcentage se recopie ; ses deux termes, non."""
    assert axe.articles.signifie
    assert "conformite" in axe.articles.signifie
    assert axe.articles.taux == pytest.approx(28 / 119)


# --------------------------------------------------------------------------
# Les refus de rapprochement
# --------------------------------------------------------------------------


def _etat_modifie(tmp_path: Path, mutation) -> Path:
    racine = tmp_path / "corpus"
    racine.mkdir()
    for nom in ("articles.json", "analyse.json"):
        (racine / nom).write_bytes((CORPUS / nom).read_bytes())
    brut = json.loads((racine / "analyse.json").read_text(encoding="utf-8"))
    mutation(brut)
    (racine / "analyse.json").write_text(
        json.dumps(brut, ensure_ascii=False), encoding="utf-8"
    )
    return racine


def test_un_etat_qui_ne_couvre_PAS_tout_le_corpus_est_refuse(
    tmp_path: Path, corpus
) -> None:
    """🔴 LE piege que ce controle existe pour rendre impossible.

    Un etat d analyse reduit aux seuls articles analyses rendrait **19 / 19**,
    soit **100 %** -- parfaitement coherent avec lui-meme, et parfaitement faux.
    C est pourquoi la couverture est verifiee AVANT tout decompte.
    """

    def mutation(brut: dict) -> None:
        brut["articles"] = [
            x for x in brut["articles"] if x["etat_analyse"] == "exigences_extraites"
        ]

    with pytest.raises(AnalyseRefusee, match="ne couvre pas tout le corpus"):
        charger(_etat_modifie(tmp_path, mutation), corpus)


def test_un_article_etranger_au_corpus_est_refuse(tmp_path: Path, corpus) -> None:
    def mutation(brut: dict) -> None:
        brut["articles"].append(
            {
                "numero": "999",
                "etat_analyse": "non_analyse",
                "exigences": [],
                "revue_juridique": "not_reviewed",
            }
        )

    with pytest.raises(AnalyseRefusee, match="absents du corpus"):
        charger(_etat_modifie(tmp_path, mutation), corpus)


def test_un_etat_hors_du_domaine_ferme_est_refuse(tmp_path: Path, corpus) -> None:
    def mutation(brut: dict) -> None:
        brut["articles"][0]["etat_analyse"] = "analyse_a_peu_pres"

    with pytest.raises(AnalyseRefusee, match="hors du domaine ferme"):
        charger(_etat_modifie(tmp_path, mutation), corpus)


def test_un_article_declare_analyse_SANS_exigence_est_refuse(
    tmp_path: Path, corpus
) -> None:
    """🔴 Il gonflerait le numerateur d un article vide."""

    def mutation(brut: dict) -> None:
        for ligne in brut["articles"]:
            if ligne["etat_analyse"] == "non_analyse":
                ligne["etat_analyse"] = "exigences_extraites"
                break

    with pytest.raises(AnalyseRefusee, match="sans aucune exigence"):
        charger(_etat_modifie(tmp_path, mutation), corpus)


def test_un_etat_d_un_AUTRE_corpus_est_refuse(tmp_path: Path, corpus) -> None:
    """Deux versions de corpus melangees rendraient un taux sur deux textes."""

    def mutation(brut: dict) -> None:
        brut["corpus_version"] = "2024-07-12"

    with pytest.raises(AnalyseRefusee, match="2024-07-12"):
        charger(_etat_modifie(tmp_path, mutation), corpus)


def test_un_etat_d_analyse_absent_se_DECLARE_absent(tmp_path: Path, corpus) -> None:
    """Un axe sans numerateur ne se calcule pas ; il se declare absent."""
    racine = tmp_path / "sans-analyse"
    racine.mkdir()
    (racine / "articles.json").write_bytes((CORPUS / "articles.json").read_bytes())
    with pytest.raises(AnalyseRefusee, match="ne se calcule pas"):
        charger(racine, corpus)


# --------------------------------------------------------------------------
# Ce que l outil de rapprochement garantit
# --------------------------------------------------------------------------


def test_le_rapprochement_sans_source_rend_NON_TESTE() -> None:
    """🔴 Un `0` faute d avoir pu lire signerait un accord jamais constate."""
    import importlib.util

    chemin = RACINE / "scripts" / "rapprocher_analyse.py"
    specification = importlib.util.spec_from_file_location("rapprocher", chemin)
    assert specification and specification.loader
    module = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(module)

    code = module.main(
        ["--source", str(RACINE / "nulle-part"), "--corpus", str(CORPUS)]
    )
    assert code == 3, f"attendu 3 (NON TESTE), obtenu {code}"
