"""`C01` couche 3 — les épreuves de l'instruction réglementaire.

🔴 Ce que ces épreuves gardent, et ce qu'elles ne prétendent pas garder.

Elles gardent des **propriétés de structure** : l'exactitude des attributions,
l'atomicité déclarée, l'absence de doublon injustifié, la conservation des
conditions et des exceptions, la traçabilité vers les octets officiels, la
reproductibilité, et la compatibilité avec les consommateurs du référentiel.

⚠ Elles ne gardent **aucune** substance réglementaire. Qu'une phrase soit bien
une obligation, que son destinataire soit bien celui que la grammaire désigne,
que sa nature de preuve soit la bonne — rien de cela n'est éprouvable sans un
juriste, et aucune épreuve ici ne le simule.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import sys
from collections import Counter
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[1]
CORPUS = RACINE / "corpus" / "eu-ai-act" / "2026-07-27"
INSTRUCTION = CORPUS / "instruction-couche-3.json"


def _module(nom: str):
    chemin = RACINE / "scripts" / f"{nom}.py"
    specification = importlib.util.spec_from_file_location(nom, chemin)
    assert specification and specification.loader
    module = importlib.util.module_from_spec(specification)
    sys.modules[nom] = module
    specification.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def document() -> dict:
    if not INSTRUCTION.is_file():
        pytest.skip("l'instruction de la couche 3 n'a pas encore été produite")
    return json.loads(INSTRUCTION.read_text(encoding="utf-8"))


# ======================================================================
# La barrière — elle passe avant tout le reste
# ======================================================================


def test_AUCUNE_exigence_candidate_n_est_relue(document) -> None:
    """🔴 LA BARRIÈRE. `review_status: extracted`, `checked_on: null`, partout.

    Ce fichier décompose, situe et source. Il ne relit pas. Une seule entrée
    qui porterait un `checked_on` pourrait être recopiée dans `requirements` et
    passer le chargeur du référentiel — et le dénominateur de couverture
    changerait de sens en silence.
    """
    for ligne in document["exigences_candidates"]:
        assert ligne["review_status"] == "extracted", ligne["exigence_candidate_id"]
        assert ligne["checked_on"] is None, ligne["exigence_candidate_id"]


def test_le_fichier_ne_porte_JAMAIS_de_cle_requirements(document) -> None:
    """🔴 Le verrou de `candidats.py`, hérité et re-vérifié ici.

    ⚠ Le re-vérifier n'est pas redondant : ce fichier peut être lu par un
    consommateur qui ne passe pas par `candidats.py`.
    """
    assert "requirements" not in document
    assert "exigences_candidates" in document


def test_la_methode_declare_ce_qu_elle_N_ETABLIT_PAS(document) -> None:
    """⚠ Une méthode qui ne dit pas sa limite se lit comme sans limite."""
    reserves = " ".join(document["ce_que_ce_fichier_N_EST_PAS"])
    assert "AUCUNE validation juridique" in reserves
    assert "resolution d ambiguite" in reserves
    assert "PHRASE" in reserves
    limites = " ".join(document["limites"])
    assert "AUCUNE exigence n est relue" in limites
    assert "MOTIFS DE FORME" in limites


# ======================================================================
# L'exactitude des attributions
# ======================================================================


def test_chaque_exigence_est_attribuee_a_un_article_de_la_FILE(document) -> None:
    """🔴 Aucune exigence ne doit porter un article que la file ne demande pas.

    ⚠ C'est la garde contre la faute payée trois fois dans ce chantier : un
    corps d'article qui déborde sur son voisin et attribue à l'un ce qui
    appartient à l'autre.
    """
    demandes = set(document["articles_instruits"])
    for ligne in document["exigences_candidates"]:
        assert ligne["article"] in demandes, ligne["exigence_candidate_id"]


# ======================================================================
# Le PÉRIMÈTRE, et l'exhaustivité dans ce périmètre
# ======================================================================


def test_le_perimetre_par_defaut_est_NORMATIF_et_non_par_destinataire(document) -> None:
    """🔴 LE DÉFAUT CORRIGÉ, et c'était une affirmation fausse de ma part.

    J'ai écrit au jalon précédent que la file LARGE « porte les articles 10 à
    15 ». Mesure : elle ne les porte PAS. Les deux files exigent l'opérateur
    comme destinataire — `SEUL` pour STRICT, `L UN DES` pour LARGE — et les
    articles 10 à 15 écrivent « High-risk AI systems shall… » : **32 de leurs
    35 phrases sont `indetermine`**. Ils étaient dans AUCUNE des deux files.

    ⚠ C'est le sixième défaut capitalisé de ce chantier : **confusion entre
    absence d'obligation et absence d'extraction**. Un article dont le
    destinataire n'est pas nommé n'est pas un article sans obligation : c'est
    un article dont le porteur se LIT, et l'article 16 le désigne.

    🔴 Un périmètre bâti sur le destinataire grammatical ne peut pas atteindre
    un texte dont le sujet est le SYSTÈME.
    """
    assert document["perimetre"] == "normatif"
    for numero in ("10", "11", "12", "13", "14", "15"):
        assert numero in document["articles_instruits"], (
            f"l article {numero} porte le coeur des exigences haut-risque et "
            "doit etre instruit : un perimetre par destinataire le manque par "
            "construction"
        )


def test_CHAQUE_phrase_normative_est_instruite_UNE_fois(document) -> None:
    """🔴 L'EXHAUSTIVITÉ dans le périmètre déclaré, et elle est vérifiable.

    L'instruction doit couvrir exactement les phrases que le niveau 2 a
    relevées : ni une de moins — ce serait une lacune silencieuse — ni une de
    plus — ce serait une fabrication.

    ⚠ L'épreuve compare TROIS fois : le total, la distribution par classe
    d'acteur, et le compte article par article. Un total juste avec une
    distribution fausse signalerait une attribution déplacée, et le total seul
    ne le verrait pas.
    """
    import json
    from collections import Counter

    dispositions = json.loads(
        (CORPUS / "dispositions.json").read_text(encoding="utf-8")
    )
    assert (
        document["decomptes"]["exigences_candidates"]
        == dispositions["decomptes"]["phrases_normatives"]
    )
    assert (
        document["decomptes"]["par_acteur"]
        == dispositions["decomptes"]["phrases_par_classe"]
    )
    par_article = Counter(x["article"] for x in document["exigences_candidates"])
    ecarts = [
        (str(a["numero"]), a["phrases_normatives"], par_article.get(str(a["numero"]), 0))
        for a in dispositions["articles"]
        if a["phrases_normatives"] != par_article.get(str(a["numero"]), 0)
    ]
    assert not ecarts, f"article(s) dont le compte diverge : {ecarts}"


def test_un_perimetre_hors_du_domaine_FERME_est_refuse() -> None:
    module = _module("instruire_articles")
    with pytest.raises(module.InstructionRefusee, match="hors du domaine ferme"):
        module.instruire(CORPUS, Path("/absent.json"), perimetre="tout")


# ======================================================================
# L'atomicité — exposée, jamais résolue
# ======================================================================


def test_une_phrase_a_PLUSIEURS_obligations_EXPOSE_ses_clauses(document) -> None:
    """🔴 LA LIMITE D'ATOMICITÉ, examinée et DÉCLARÉE plutôt que contournée.

    Mesure sur les 794 phrases normatives : **78** portent plusieurs
    marqueurs, et **17** seulement portent une énumération `(a) (b) (c)…` que
    le JO marque lui-même. Or l'énumération **ne s'aligne pas** sur les
    marqueurs :

        art. 17 — « That system shall be documented [...] and shall include at
                   least the following aspects: (a) ... (m) »

    Les treize items appartiennent au **second** `shall`. Découper à
    l'énumération rattacherait les items à la mauvaise obligation.

    🔴 Savoir QUEL marqueur gouverne une énumération est une **lecture**, pas
    une forme. La limite ne se lève donc pas mécaniquement sans dégrader la
    traçabilité. Le moteur **expose** la multiplicité — une clause par
    marqueur, avec sa position et son acteur de préfixe — et ne fabrique
    aucune exigence par clause.
    """
    multiples = [
        x for x in document["exigences_candidates"] if x["obligations_dans_la_phrase"] > 1
    ]
    assert multiples, "aucune phrase multi-obligations : la mesure a change"
    for ligne in multiples:
        assert len(ligne["clauses_normatives"]) >= 2, ligne["exigence_candidate_id"]
        joint = " ".join(ligne["ambiguites_conservees"])
        assert "plusieurs_obligations_dans_une_phrase" in joint
    # 🔴 Et le nombre d exigences reste celui des PHRASES, pas des clauses :
    # exposer la multiplicite ne doit pas gonfler le denominateur.
    assert document["decomptes"]["clauses_normatives"] > document["decomptes"][
        "exigences_candidates"
    ]


def test_chaque_clause_est_SITUEE_dans_sa_phrase(document) -> None:
    """🔴 Une clause qui ne se retrouve pas dans sa phrase ne situe rien."""
    for ligne in document["exigences_candidates"]:
        rangs = [c["rang"] for c in ligne["clauses_normatives"]]
        assert rangs == list(range(1, len(rangs) + 1)), ligne["exigence_candidate_id"]
        for clause in ligne["clauses_normatives"]:
            assert clause["extrait_borne"] in ligne["phrase"]
            assert 0 <= clause["debut_dans_la_phrase"] < len(ligne["phrase"])
            assert clause["nature"] in ("obligation", "interdiction")


def test_l_article_113_n_est_PAS_dans_la_file(document) -> None:
    """🔴 Épreuve de non-régression — le défaut du 2026-12-03.

    L'article 113 — « Entry into force and application » — arrivait **premier**
    de la file STRICT avec **9** obligations d'opérateur. Son corps capturait
    les TREIZE annexes : 61 507 caractères pour 32× la médiane, et ses phrases
    « opérateur » venaient des annexes VII et VIII.

    ⚠ L'instruction aurait commencé par le mauvais article, et rien ne
    l'aurait dit.
    """
    # ⚠ Le perimetre `normatif` INSTRUIT l article 113 -- il porte bien quatre
    # phrases normatives, qui sont ses dates d application. Ce qu il ne doit
    # PLUS porter, c est une obligation d OPERATEUR venue des annexes.
    lignes = [x for x in document["exigences_candidates"] if x["article"] == "113"]
    assert lignes, "l article 113 porte des phrases normatives et doit etre instruit"
    acteurs = {a for x in lignes for a in x["acteurs"]}
    assert "operateur" not in acteurs, (
        "l article 113 -- « Entry into force and application » -- ne porte "
        "AUCUNE obligation d operateur. En trouver une signale que son corps "
        "deborde sur les annexes VII et VIII"
    )


def test_aucun_corps_d_article_ne_deborde_sur_les_ANNEXES() -> None:
    """🔴 La garde au niveau GÉNÉRAL, et non au niveau du seul article 113.

    Le défaut n'était pas « l'article 113 est mal borné » : il était « le
    dernier article d'un découpage n'est pas borné ». Poser la garde sur le
    numéro 113 laisserait le défaut revenir sur tout nouveau dernier article.
    """
    module = _module("analyser_dispositions")
    octets = (CORPUS / "sources" / "base-32024R1689.xhtml").read_text(encoding="utf-8")
    corps = dict(module._articles_du_texte(octets))
    for numero, texte in corps.items():
        assert "ANNEX I" not in texte, (
            f"le corps de l article {numero} contient « ANNEX I » : il deborde "
            "sur les annexes, qui ont leur propre decoupage"
        )
    # ⚠ Et la borne doit MORDRE : sans elle le dernier article serait énorme.
    tailles = sorted(len(t) for t in corps.values())
    mediane = tailles[len(tailles) // 2]
    assert max(tailles) < 20 * mediane, (
        f"un corps d article fait {max(tailles)} caracteres pour une mediane "
        f"de {mediane} : la borne ne mord pas"
    )


# ======================================================================
# L'atomicité, et les doublons
# ======================================================================


def test_les_identifiants_sont_UNIQUES(document) -> None:
    identifiants = [x["exigence_candidate_id"] for x in document["exigences_candidates"]]
    doublons = [i for i, n in Counter(identifiants).items() if n > 1]
    assert not doublons, f"identifiant(s) en doublon : {doublons}"


def test_une_phrase_a_PLUSIEURS_marqueurs_est_signalee_et_NON_decoupee(
    document,
) -> None:
    """🔴 L'atomicité est DÉCLARÉE à la phrase, et son défaut est NOMMÉ.

    ⚠ Découper une phrase qui porte deux `shall` produirait des exigences que
    le texte ne porte pas. La méthode préfère signaler que fabriquer.
    """
    for ligne in document["exigences_candidates"]:
        marqueurs = len(re.findall(r"\bshall\b", ligne["phrase"]))
        if marqueurs <= 1:
            continue
        joint = " ".join(ligne["ambiguites_conservees"])
        assert "plusieurs_obligations_dans_une_phrase" in joint, (
            f"{ligne['exigence_candidate_id']} porte {marqueurs} marqueurs et "
            "ne le signale pas"
        )


def test_un_doublon_de_PHRASE_est_un_doublon_LEGITIME(document) -> None:
    """🟢 Deux articles peuvent porter la MÊME phrase, et c'est le texte.

    Mesure du 2026-12-03 sur les candidats : 17 empreintes en doublon, dont
    **11** sont la même clause de comitologie ou la même clause de mandat dans
    des articles différents, et **6** une répétition interne légitime —
    l'article 108 insère le même alinéa dans plusieurs règlements, l'annexe
    VIII répète ses items dans ses sections A, B et C.

    🔴 L'épreuve exige donc qu'un doublon d'empreinte porte des IDENTIFIANTS
    distincts, et non qu'il n'existe pas.
    """
    par_empreinte: dict[str, list[str]] = {}
    for ligne in document["exigences_candidates"]:
        par_empreinte.setdefault(ligne["empreinte_de_phrase"], []).append(
            ligne["exigence_candidate_id"]
        )
    for empreinte, identifiants in par_empreinte.items():
        assert len(set(identifiants)) == len(identifiants), (
            f"l empreinte {empreinte[:12]} porte deux fois le meme identifiant"
        )


# ======================================================================
# La conservation des conditions, exceptions et dépendances
# ======================================================================


def test_une_RESERVE_n_est_jamais_comptee_comme_une_EXCEPTION(document) -> None:
    """🔴 « Without prejudice to » PRÉSERVE une autre règle ; elle n'écarte pas
    celle-ci. Les confondre inverserait le sens de la disposition.
    """
    for ligne in document["exigences_candidates"]:
        for exception in ligne["exceptions"]:
            assert "without prejudice" not in exception["extrait"].lower(), (
                f"{ligne['exigence_candidate_id']} compte une reserve comme "
                "une exception"
            )
        assert "reserves_sans_prejudice" in ligne


def test_les_conditions_et_exceptions_sont_des_EXTRAITS_de_la_phrase(document) -> None:
    """🔴 TRAÇABILITÉ — rien n'est reformulé.

    Une condition reformulée serait une interprétation. Chaque extrait doit se
    retrouver **littéralement** dans la phrase dont il est tiré.
    """
    for ligne in document["exigences_candidates"]:
        for releve in (
            ligne["conditions_d_applicabilite"]
            + ligne["exceptions"]
            + ligne["reserves_sans_prejudice"]
        ):
            assert releve["extrait"] in ligne["phrase"], (
                f"{ligne['exigence_candidate_id']} : l extrait "
                f"{releve['extrait'][:50]!r} ne se retrouve pas dans la phrase"
            )


def test_une_dependance_nomme_une_CIBLE_lisible(document) -> None:
    """⚠ Une dépendance sans cible nommée n'oriente vers rien."""
    genres = {"article_du_meme_acte", "annexe_du_meme_acte", "autre_acte"}
    for ligne in document["exigences_candidates"]:
        for dependance in ligne["dependances_reglementaires"]:
            assert dependance["genre"] in genres, dependance
            assert dependance["cible"], ligne["exigence_candidate_id"]


# ======================================================================
# La nature de preuve, et la conservation des ambiguïtés
# ======================================================================


def test_la_nature_de_preuve_est_dans_le_domaine_FERME(document) -> None:
    module = _module("instruire_articles")
    for ligne in document["exigences_candidates"]:
        assert ligne["nature_de_preuve_proposee"] in module.NATURES_DE_PREUVE


def test_une_nature_INDETERMINEE_est_une_ambiguite_CONSERVEE(document) -> None:
    """🔴 Un `indeterminee` muet se lirait comme un classement.

    ⚠ `indeterminee` est le cas le plus fréquent — 121 sur 260 — et c'est le
    plus honnête : une obligation de « veiller à ce que » ne dit pas par quoi
    on la prouve.
    """
    for ligne in document["exigences_candidates"]:
        if ligne["nature_de_preuve_proposee"] != "indeterminee":
            continue
        joint = " ".join(ligne["ambiguites_conservees"])
        assert "nature_de_preuve_indeterminee" in joint, ligne["exigence_candidate_id"]


def test_un_destinataire_INDETERMINE_est_une_ambiguite_CONSERVEE(document) -> None:
    """🔴 La mesure qui interdit de prendre `operateur` pour l'applicabilité.

    Les articles 10 à 15 écrivent « High-risk AI systems shall… » : le porteur
    est désigné par l'article 16, et c'est une LECTURE, pas une mesure.
    """
    for ligne in document["exigences_candidates"]:
        if ligne["acteurs"] != ["indetermine"]:
            continue
        joint = " ".join(ligne["ambiguites_conservees"])
        assert "destinataire_indetermine" in joint, ligne["exigence_candidate_id"]


def test_une_nature_MESURABLE_n_est_jamais_qualifiee_d_appreciation(document) -> None:
    """🔴 LE PLUS PRUDENT L'EMPORTE.

    « appropriate technical documentation » porte un objet documentaire ET un
    qualificatif d'appréciation. C'est le qualificatif qui décide si la
    documentation suffit, et aucune mesure ne tranche « appropriate ».
    """
    module = _module("instruire_articles")
    motif = dict(module.MOTIFS_DE_NATURE)["appreciation_juridique"]
    for ligne in document["exigences_candidates"]:
        if ligne["nature_de_preuve_proposee"] != "mesurable":
            continue
        assert not re.search(motif, ligne["phrase"], re.IGNORECASE), (
            f"{ligne['exigence_candidate_id']} est dite mesurable alors que sa "
            "phrase porte un qualificatif d appreciation"
        )


# ======================================================================
# La traçabilité et la reproductibilité
# ======================================================================


def test_chaque_exigence_porte_son_LOCALISATEUR_officiel(document) -> None:
    for ligne in document["exigences_candidates"]:
        assert ligne["localisateur_officiel"].startswith("http://data.europa.eu/eli/")
        assert ligne["localisateur_officiel"].endswith(f"#art_{ligne['article']}")
        assert "artificialintelligenceact" not in ligne["localisateur_officiel"]


def test_l_empreinte_de_phrase_est_celle_de_la_PHRASE_portee(document) -> None:
    """🔴 Une empreinte qui ne vérifie pas sa chaîne ne prouve rien."""
    for ligne in document["exigences_candidates"]:
        attendue = hashlib.sha256(ligne["phrase"].encode("utf-8")).hexdigest()
        assert ligne["empreinte_de_phrase"] == attendue, ligne["exigence_candidate_id"]


def test_le_lien_FAIBLE_est_nomme_comme_tel(document) -> None:
    """🔴 Deux liens vers le candidat, et ils ne se confondent pas.

    `candidate_id` prouve l'identité **octet pour octet** de la phrase.
    `candidate_id_rapproche_par_prefixe` prouve seulement que les deux lectures
    parlent de la même phrase — l'`excerpt` du candidat est borné à 300
    caractères, nos phrases vont jusqu'à 622.

    ⚠ Les fusionner ferait passer un lien faible pour une preuve d'identité.
    """
    faibles = 0
    for ligne in document["exigences_candidates"]:
        assert "candidate_id" in ligne
        assert "candidate_id_rapproche_par_prefixe" in ligne
        if ligne["candidate_id"] is not None:
            # 🔴 Un lien STRICT exclut le lien faible : sinon on ne saurait pas
            # lequel a servi.
            assert ligne["candidate_id_rapproche_par_prefixe"] is None
        elif ligne["candidate_id_rapproche_par_prefixe"] is not None:
            faibles += 1
    assert faibles == document["decomptes"][
        "phrases_rapprochees_par_PREFIXE_seulement"
    ]


def test_la_provenance_declare_les_empreintes_des_DEUX_actes(document) -> None:
    octets = document["provenance"]["octets_officiels"]
    assert len(octets) == 2
    for declaree in octets:
        chemin = CORPUS / "sources" / declaree["fichier"]
        obtenue = hashlib.sha256(chemin.read_bytes()).hexdigest()
        assert obtenue == declaree["sha256"], declaree["fichier"]


def test_l_instruction_REFUSE_des_octets_dont_l_empreinte_diverge(tmp_path) -> None:
    """🔴 Le refus, éprouvé — pas seulement déclaré."""
    import shutil

    bac = tmp_path / "corpus"
    shutil.copytree(CORPUS, bac)
    cible = bac / "sources" / "base-32024R1689.xhtml"
    cible.write_bytes(cible.read_bytes() + b"<!-- altere -->")
    module = _module("instruire_articles")
    with pytest.raises(module.InstructionRefusee, match="empreinte"):
        module.instruire(
            bac,
            RACINE.parent
            / "neomundi-evidence-dossiers"
            / "referentials/eu-ai-act/2026-07-27/candidates.json",
        )


def test_les_decomptes_CONSERVENT_les_effectifs(document) -> None:
    lignes = document["exigences_candidates"]
    decomptes = document["decomptes"]
    assert decomptes["exigences_candidates"] == len(lignes)
    assert decomptes["articles_instruits"] == len(document["articles_instruits"])
    assert sum(decomptes["par_nature_de_preuve"].values()) == len(lignes)
    assert sum(decomptes["par_acteur"].values()) == len(lignes)
    # 🔴 Et les trois états du lien se bouclent.
    assert (
        decomptes["phrases_sans_lien_strict_d_empreinte"]
        == decomptes["phrases_rapprochees_par_PREFIXE_seulement"]
        + decomptes["phrases_sans_aucun_lien"]
    )


# ======================================================================
# La compatibilité avec les consommateurs existants
# ======================================================================


def test_le_REFERENTIEL_n_est_pas_touche_par_l_instruction() -> None:
    """🔴 LA COMPATIBILITÉ, et c'est la propriété qui compte le plus.

    L'instruction produit 260 exigences candidates. Si l'une entrait dans
    `requirements`, le dénominateur de couverture passerait de 41 à 301 et tous
    les chiffres publiés changeraient de sens en silence.

    ⚠ L'épreuve s'abstient si le dépôt voisin n'est pas là, et elle le DIT.
    """
    import yaml

    referentiel = (
        RACINE.parent
        / "neomundi-evidence-dossiers"
        / "referentials/eu-ai-act/2026-07-27/referential.yaml"
    )
    if not referentiel.is_file():
        pytest.skip(
            "le referentiel voisin n est pas la : la compatibilite est NON "
            "TESTEE ici, et elle le declare"
        )
    charge = yaml.safe_load(referentiel.read_text(encoding="utf-8"))
    # 🔴 41 -> 43 le 2026-12-06 : AIA-ART16-K et AIA-ART18 instruites,
    # deux a deux, avec checked_on -- pas un versement en bloc.
    assert len(charge["requirements"]) == 43, (
        "le referentiel porte un nombre d exigences different de 43 : "
        "l instruction a franchi la barriere"
    )
    identifiants = {str(r["id"]) for r in charge["requirements"]}
    assert not any(i.endswith(("-D01", "-D02", "-D03")) for i in identifiants), (
        "un identifiant d exigence CANDIDATE se trouve dans `requirements`"
    )
