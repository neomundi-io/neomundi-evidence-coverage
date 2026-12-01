"""Le corpus EU AI Act : rapprochement 113/113, evolutions traitees, conservation.

🔴 C est la porte du lot C01. Elle ne se franchit pas par une affirmation : les
cas ci-dessous mesurent le rapprochement sur les octets officiels archives, et
un extracteur qui perdrait une disposition fait ECHOUER la suite au lieu de
rendre un inventaire qui parait complet.
"""

from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path
from types import ModuleType

import pytest

from neomundi_coverage.corpus import ORIGINES, CorpusRefuse, charger

RACINE = Path(__file__).resolve().parents[1]
CORPUS = RACINE / "corpus" / "eu-ai-act" / "2026-07-27"


def _constructeur() -> ModuleType:
    chemin = RACINE / "scripts" / "construire_corpus.py"
    specification = importlib.util.spec_from_file_location("construire", chemin)
    assert specification and specification.loader
    module = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def corpus():
    return charger(CORPUS)


# --------------------------------------------------------------------------
# Le rapprochement : la porte du lot
# --------------------------------------------------------------------------


def test_les_113_articles_de_l_acte_de_base_sont_TOUS_rapproches(corpus) -> None:
    """🔴 113/113, sans trou, et les numeros sont exactement 1 a 113.

    Un decompte de 113 ne prouve rien a lui seul : un extracteur qui prendrait
    deux fois l article 7 et jamais l article 8 en rendrait 113 aussi. Le cas
    compare donc l ENSEMBLE des numeros, pas leur nombre.
    """
    base = corpus.par_origine("acte_de_base")
    numeros = sorted(int(str(a["numero"])) for a in base)
    assert numeros == list(range(1, 114)), (
        "les numeros de l acte de base ne sont pas exactement 1..113 -- "
        f"manquants {sorted(set(range(1, 114)) - set(numeros))}"
    )


def test_les_evolutions_sont_explicitement_traitees(corpus) -> None:
    """Les six articles inseres par 2026/1744, nommes et rattaches."""
    inseres = {str(a["numero"]) for a in corpus.par_origine("insere_par_2026_1744")}
    assert inseres == {"4a", "60a", "75a", "75b", "75c", "75d"}


def test_le_corpus_consolide_porte_119_articles_et_14_annexes(corpus) -> None:
    """🔴 Le denominateur reel, et il n est pas 113.

    Le plan directeur parle des « 113 articles du texte initial », ce qui est
    exact pour l acte de base. Le corpus EN VIGUEUR en porte **119**, parce que
    2026/1744 en insere six. Un taux d exhaustivite calcule sur 113 serait
    surevalue, et sa surevaluation serait invisible.
    """
    assert corpus.denominateur_articles == 119
    assert corpus.denominateur_annexes == 14


def test_l_annexe_XIV_ajoutee_par_l_amendement_est_presente(corpus) -> None:
    """⚠ Aucun document EVPACK anterieur ne la mentionnait."""
    ajoutees = [a for a in corpus.annexes if a["origine"] == "ajoute_par_2026_1744"]
    assert [a["numero"] for a in ajoutees] == ["XIV"]


def test_les_annexes_de_l_acte_de_base_sont_les_treize_attendues(corpus) -> None:
    """🔴 Le cas qui aurait attrape la perte de l annexe VI.

    Une premiere version du constructeur bornait chaque annexe sur le premier
    `</table>` dans une fenetre de 4 000 caracteres. L annexe VI n en porte
    pas : elle a ete PERDUE, et le decompte est sorti a 12 sans qu une seule
    ligne ne rougisse.
    """
    base = [a["numero"] for a in corpus.annexes if a["origine"] == "acte_de_base"]
    assert base == [
        "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI",
        "XII", "XIII",
    ]


# --------------------------------------------------------------------------
# Le texte officiel est repris VERBATIM, coquilles comprises
# --------------------------------------------------------------------------


def test_les_coquilles_du_journal_officiel_sont_CONSERVEES(corpus) -> None:
    """🔴 Corriger silencieusement un texte de loi est pire que recopier sa coquille.

    Deux coquilles sont dans le JO lui-meme. Si un jour ce cas echoue, ce n est
    pas la coquille qui a disparu : c est que quelqu un a « nettoye » le texte
    officiel, et l inventaire ne fait plus foi.
    """
    assert corpus.article("1")["intitule_officiel"] == "Subject matter`"
    assert "on the marked" in corpus.article("111")["intitule_officiel"]


def test_aucun_numero_ne_garde_l_espace_insecable_du_JO(corpus) -> None:
    """`Article\\xa04a` ne s apparierait avec aucune saisie humaine."""
    for article in corpus.articles:
        assert "\xa0" not in str(article["numero"])
        assert re.fullmatch(r"\d+[a-z]*", str(article["numero"])), article["numero"]


# --------------------------------------------------------------------------
# L ordre, les origines, et ce que l amendement touche
# --------------------------------------------------------------------------


def test_les_articles_inseres_se_rangent_apres_leur_voisin(corpus) -> None:
    """`4a` apres `4`, `60a` apres `60` -- jamais apres `6`."""
    numeros = [str(a["numero"]) for a in corpus.articles]
    assert numeros.index("4a") == numeros.index("4") + 1
    assert numeros.index("60a") == numeros.index("60") + 1
    assert numeros.index("75d") == numeros.index("75") + 4


def test_le_rattachement_des_inseres_est_declare_comme_DEDUIT(corpus) -> None:
    """🔴 L acte modificatif ne nomme pas le chapitre d accueil.

    Le deduire du voisin numerique est raisonnable ; le presenter comme lu
    serait faux. Le champ dit lequel des deux c est.
    """
    for article in corpus.par_origine("insere_par_2026_1744"):
        assert article["chapitre_source"] == "deduit_du_voisin_numerique"
        assert article["chapitre"], article["numero"]
    for article in corpus.par_origine("acte_de_base"):
        assert article["chapitre_source"] == "texte_officiel"


def test_un_article_seulement_CITE_n_est_pas_marque_modifie(corpus) -> None:
    """🔴 Le defaut que la regle de la cible a corrige.

    L ancienne regle prenait tous les `Article N` de la tete d un item et
    flaguait **41** articles la ou le texte en touche **36**. Les articles 7 et
    12 n apparaissent que DANS des textes remplacants ou ajoutes -- l item 37
    enumere des habilitations, l item 18 renvoie a l article 12. Aucun des deux
    n est modifie.
    """
    assert corpus.article("7")["modifie_par_2026_1744"] is False
    assert corpus.article("12")["modifie_par_2026_1744"] is False
    # Contre-epreuve : un article reellement modifie l est bien.
    assert corpus.article("6")["modifie_par_2026_1744"] is True
    assert corpus.article("72")["modifie_par_2026_1744"] is True


def test_un_article_CREE_n_est_pas_compte_comme_modifie(corpus) -> None:
    """Le compter modifie ferait compter deux fois la meme nouveaute."""
    cibles = {
        str(a["article_cible"]) for a in corpus.amendements if a["article_cible"]
    }
    assert cibles.isdisjoint({"4a", "60a", "75a", "75b", "75c", "75d"})


def test_les_43_items_d_amendement_sont_TOUS_qualifies(corpus) -> None:
    """🔴 Un item `non_qualifie` est un trou, et il doit se voir.

    Deux ont ete trouves ainsi : l item 32 ecrit « the following **a**rticles
    are inserted » en minuscule, et l item 8 insere des *paragraphes* dans un
    article existant -- ce qui n est pas creer un article.
    """
    assert len(corpus.amendements) == 43
    muets = [a["item"] for a in corpus.amendements if a["nature"] == "non_qualifie"]
    assert not muets, f"items d amendement non qualifies : {muets}"


def test_les_origines_restent_dans_le_domaine_ferme(corpus) -> None:
    for entree in [*corpus.articles, *corpus.annexes]:
        assert entree["origine"] in ORIGINES


# --------------------------------------------------------------------------
# Reproductibilite et empreintes des sources officielles
# --------------------------------------------------------------------------


def test_l_inventaire_est_reproductible_a_l_octet() -> None:
    """🔴 Memes octets officiels, meme inventaire -- sinon il n est pas une mesure."""
    assert _constructeur().main(["--corpus", str(CORPUS), "--verifier"]) == 0


def test_une_source_alteree_est_REFUSEE_avant_toute_analyse(tmp_path: Path) -> None:
    """Analyser d abord, ce serait croire des octets non encore etablis."""
    import shutil

    copie = tmp_path / "corpus"
    shutil.copytree(CORPUS, copie)
    cible = copie / "sources" / "base-32024R1689.xhtml"
    cible.write_bytes(cible.read_bytes() + b" ")

    constructeur = _constructeur()
    with pytest.raises(constructeur.CorpusRefuse, match="empreinte declaree"):
        constructeur.construire(copie)


def test_les_sources_officielles_portent_leur_empreinte_declaree() -> None:
    """Les octets du JO, et la declaration qui les accompagne, s accordent."""
    import hashlib

    sources = json.loads((CORPUS / "SOURCES.json").read_text(encoding="utf-8"))
    for source in sources["sources"]:
        octets = (CORPUS / "sources" / str(source["fichier"])).read_bytes()
        assert len(octets) == source["octets"], source["fichier"]
        assert hashlib.sha256(octets).hexdigest() == source["sha256"], source["fichier"]


def test_la_date_d_entree_en_vigueur_est_FONDEE_sur_le_texte(corpus) -> None:
    """🔴 2026-07-27 n est plus une reprise de miroir : elle a un fondement cite.

    Article 4 de 2026/1744 : « third day following that of its publication ».
    Publie le 2026-07-24, donc en vigueur le 2026-07-27. Le cas verifie que le
    fondement est inscrit -- une date sans fondement redeviendrait une
    affirmation.
    """
    amendement = next(s for s in corpus.sources if s["role"] == "acte_modificatif")
    assert amendement["date_journal_officiel"] == "2026-07-24"
    assert amendement["entree_en_vigueur"] == "2026-07-27"
    assert "troisieme jour" in amendement["entree_en_vigueur_fondement"]


# --------------------------------------------------------------------------
# Les invariants de conservation refusent un inventaire qui ne s accorde pas
# --------------------------------------------------------------------------


def _inventaire_modifie(tmp_path: Path, mutation) -> Path:
    brut = json.loads((CORPUS / "articles.json").read_text(encoding="utf-8"))
    mutation(brut)
    racine = tmp_path / "corpus"
    racine.mkdir()
    (racine / "articles.json").write_text(
        json.dumps(brut, ensure_ascii=False), encoding="utf-8"
    )
    return racine


def test_un_decompte_qui_ne_se_reconstitue_pas_est_REFUSE(tmp_path: Path) -> None:
    """Un decompte recopie qui a cesse de suivre ses listes."""

    def mutation(brut: dict) -> None:
        brut["decomptes"]["articles_corpus_consolide"] = 200

    with pytest.raises(CorpusRefuse, match="articles_corpus_consolide"):
        charger(_inventaire_modifie(tmp_path, mutation))


def test_un_article_en_DOUBLE_est_refuse(tmp_path: Path) -> None:
    """🔴 Un article compte deux fois gonfle le denominateur en silence."""

    def mutation(brut: dict) -> None:
        brut["articles"].append(dict(brut["articles"][0]))
        brut["decomptes"]["articles_corpus_consolide"] = len(brut["articles"])
        brut["decomptes"]["articles_acte_de_base"] += 1

    with pytest.raises(CorpusRefuse, match="en double"):
        charger(_inventaire_modifie(tmp_path, mutation))


def test_une_origine_inventee_sur_un_ARTICLE_casse_la_conservation(
    tmp_path: Path,
) -> None:
    """⚠ Et c est la conservation qui parle la premiere, a dessein.

    Le controle du domaine ferme aurait refuse aussi. Mais le message de
    conservation dit **davantage** : il donne les trois nombres et nomme la
    cause -- « une origine inattendue est entree ». Le controle qui dit le plus
    doit parler le premier, c est la meme raison qui met `pytest` avant `mypy`
    dans la CI.
    """

    def mutation(brut: dict) -> None:
        brut["articles"][0]["origine"] = "venu_de_nulle_part"
        brut["decomptes"]["articles_acte_de_base"] -= 1

    with pytest.raises(CorpusRefuse, match="la somme ne se conserve pas"):
        charger(_inventaire_modifie(tmp_path, mutation))


def test_une_origine_inventee_sur_une_ANNEXE_est_refusee_par_le_domaine(
    tmp_path: Path,
) -> None:
    """Les annexes n ont pas d invariant de somme : le domaine ferme les garde."""

    def mutation(brut: dict) -> None:
        brut["annexes"][0]["origine"] = "venu_de_nulle_part"

    with pytest.raises(CorpusRefuse, match="hors du domaine ferme"):
        charger(_inventaire_modifie(tmp_path, mutation))


def test_une_disposition_sans_intitule_est_refusee(tmp_path: Path) -> None:
    """Elle serait comptee au denominateur et invisible au lecteur."""

    def mutation(brut: dict) -> None:
        brut["articles"][0]["intitule_officiel"] = ""

    with pytest.raises(CorpusRefuse, match="sans intitule officiel"):
        charger(_inventaire_modifie(tmp_path, mutation))


def test_un_article_absent_est_refuse_en_le_NOMMANT(corpus) -> None:
    with pytest.raises(CorpusRefuse, match="114"):
        corpus.article("114")


# --------------------------------------------------------------------------
# 🔴 Ce que l inventaire ne doit PAS porter
# --------------------------------------------------------------------------


def test_l_inventaire_ne_porte_AUCUN_etat_d_analyse() -> None:
    """🔴 L etat d analyse est NOTRE jugement, pas un fait du texte.

    L inscrire dans un fichier engendre depuis le Journal officiel ferait
    passer notre avancement pour une propriete de la loi -- et le rendrait
    reproductible, donc indiscutable, alors qu il est precisement discutable.
    """
    brut = json.loads((CORPUS / "articles.json").read_text(encoding="utf-8"))
    interdits = {"etat_analyse", "couverture", "niveau", "exigences", "applicable"}
    for article in brut["articles"]:
        presents = interdits & set(article)
        assert not presents, f"article {article['numero']} porte {presents}"


def test_l_inventaire_ne_recopie_pas_le_texte_des_articles() -> None:
    """Une seconde copie du JO divergerait de la premiere.

    Les extraits d amendement sont BORNES, et la borne est annoncee dans le
    constructeur. Le cas verifie qu aucun extrait ne depasse sa borne.
    """
    brut = json.loads((CORPUS / "articles.json").read_text(encoding="utf-8"))
    for item in brut["amendements"]:
        assert len(item["extrait"]) <= 180, item["item"]
