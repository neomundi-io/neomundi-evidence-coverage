"""`C01` — les épreuves de l'instruction des ANNEXES.

🔴 Ce que ces épreuves gardent : la conservation de la **hiérarchie** du JO,
l'exactitude des attributions, la fidélité aux octets, l'absence de doublon
injustifié, la reproductibilité, et le fait que la force normative d'un élément
de liste reste **héritée et déclarée** — jamais présentée comme sienne.

⚠ Elles ne gardent **aucune** substance réglementaire. Qu'un point d'annexe III
qualifie bien un système à haut risque, qu'un point d'annexe IV soit bien un
élément de documentation attendu — rien de cela n'est éprouvable sans un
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
INSTRUCTION = CORPUS / "instruction-annexes-couche-3.json"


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
        pytest.skip("l'instruction des annexes n'a pas encore été produite")
    return json.loads(INSTRUCTION.read_text(encoding="utf-8"))


# ======================================================================
# La barrière
# ======================================================================


def test_AUCUN_element_d_annexe_n_est_relu(document) -> None:
    """🔴 LA BARRIÈRE, et elle passe avant tout le reste."""
    for ligne in document["elements_candidats"]:
        assert ligne["review_status"] == "extracted", ligne["exigence_candidate_id"]
        assert ligne["checked_on"] is None, ligne["exigence_candidate_id"]
    assert "requirements" not in document


# ======================================================================
# Le constat qui justifie le module : la phrase ne suffit pas
# ======================================================================


def test_la_methode_par_PHRASE_est_structurellement_aveugle_aux_annexes() -> None:
    """🔴 LA MESURE QUI JUSTIFIE L'EXTENSION DU MOTEUR.

    L'extracteur d'articles exige `shall` **par phrase**. Confronté aux
    annexes, il voit presque rien :

    | annexe | caractères | `shall` | ce qu'elle porte |
    |---|---|---|---|
    | **III** | 7 350 | **1** | la classification des systèmes à haut risque |
    | **IV** | 5 773 | **1** | la documentation technique attendue |
    | I · II · VI · X | — | **0** | des listes entières |

    ⚠ L'annexe III détermine l'**applicabilité** de tout le régime haut risque
    et l'annexe IV est la **cible directe** des Evidence Packs. Une méthode qui
    les voit comme une phrase ne les voit pas.

    🔴 C'est pourquoi l'unité d'une annexe est le POINT, et cette épreuve garde
    la mesure : si un jour l'extracteur par phrase voyait soudain beaucoup plus,
    c'est que le texte ou la méthode aurait changé, et il faudrait le savoir.
    """
    dispositions = _module("analyser_dispositions")
    collation = _module("collationner_exigences")
    base = (CORPUS / "sources" / "base-32024R1689.xhtml").read_text(encoding="utf-8")
    annexes = collation._texte_des_annexes(base)

    vues_par_phrase = 0
    for numero in ("I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII", "XIII"):
        plat = dispositions._plat(annexes[numero])
        vues_par_phrase += len(
            [p for p in dispositions._phrases(plat) if re.search(r"\bshall\b", p)]
        )
    assert vues_par_phrase < 60, (
        f"la methode par phrase voit {vues_par_phrase} unites dans les treize "
        "annexes : si ce nombre a beaucoup monte, la mesure qui justifie "
        "l extension a change"
    )
    # ⚠ Et l annexe III comme l annexe IV ne portent qu UNE phrase normative.
    for numero in ("III", "IV"):
        plat = dispositions._plat(annexes[numero])
        assert len(re.findall(r"\bshall\b", plat)) <= 2, numero


def test_l_instruction_par_POINT_voit_beaucoup_plus(document) -> None:
    """🟢 189 éléments contre 44 phrases : le facteur est de quatre."""
    assert document["decomptes"]["elements_candidats"] > 150  # 199 au 2026-12-03
    assert (
        document["decomptes"]["points"] + document["decomptes"]["sous_points"]
        == document["decomptes"]["elements_candidats"]
    )


# ======================================================================
# La conservation des structures hiérarchiques
# ======================================================================


def test_chaque_element_porte_sa_HIERARCHIE_complete(document) -> None:
    """🔴 Annexe, point, sous-point — et l'identifiant les reflète.

    ⚠ Une hiérarchie perdue est irrécupérable : un élément de liste hors de son
    point ne dit plus de quoi il est un détail.
    """
    for ligne in document["elements_candidats"]:
        assert ligne["annexe"], ligne["exigence_candidate_id"]
        assert ligne["point"], ligne["exigence_candidate_id"]
        attendu = f"AIA-ANX{ligne['annexe']}-P{ligne['point']}"
        if ligne["sous_point"] is not None:
            attendu += ligne["sous_point"].upper()
        assert ligne["exigence_candidate_id"] == attendu


def test_un_SOUS_POINT_ne_vit_que_sous_un_point_numerote(document) -> None:
    """🔴 Sous un point en LETTRES, un `(a)` serait le point lui-même.

    Et sous un tiret, il n'y a pas de second niveau dans les treize annexes
    mesurées. Chercher un sous-point là découperait deux fois le même texte.
    """
    formes = {
        numero: valeur["forme_de_numerotation"]
        for numero, valeur in document["annexes"].items()
    }
    for ligne in document["elements_candidats"]:
        if ligne["sous_point"] is None:
            continue
        assert formes[ligne["annexe"]] == "point_numerote", (
            f"{ligne['exigence_candidate_id']} porte un sous-point sous une "
            f"annexe numerotee par {formes[ligne['annexe']]}"
        )


def test_les_formes_de_numerotation_sont_dans_le_domaine_FERME(document) -> None:
    """🔴 Trois formes, mesurées dans le JO, et aucune devinée.

    | forme | annexes | ce qui l'a imposée |
    |---|---|---|
    | `point_numerote` | 11 | `1.` `2.` `3.` |
    | `point_lettre` | 1 — **XIII** | `(a)` à `(g)`, **aucun** point englobant |
    | `tiret` | 1 — **II** | `—`, **aucune** numérotation |

    ⚠ L'annexe II portait **zéro** élément avant que le tiret soit reconnu, et
    l'annexe XIII **zéro** avant la lettre de premier niveau. Un zéro qui vient
    du lecteur se lit comme une annexe sans contenu.
    """
    module = _module("instruire_annexes")
    for numero, valeur in document["annexes"].items():
        assert valeur["forme_de_numerotation"] in module.FORMES_DE_NUMEROTATION, numero
    formes = document["decomptes"]["par_forme_de_numerotation"]
    assert formes.get("tiret") == 1, "l annexe II doit etre numerotee par tiret"
    assert formes.get("point_lettre") == 1, "l annexe XIII doit l etre par lettre"


def test_AUCUNE_annexe_ne_rend_zero_element(document) -> None:
    """🔴 ÉPREUVE DE NON-RÉGRESSION — le défaut du 2026-12-03.

    Les annexes **II** (878 car.) et **XIII** (1 588 car.) rendaient **zéro**
    élément : leurs formes de numérotation n'étaient pas reconnues. L'annexe
    XIII porte les **sept critères de désignation des modèles d'IA à usage
    général à risque systémique** — nombre de paramètres, volume de calcul
    d'entraînement — et ils étaient perdus.

    ⚠ C'est le défaut « absence d'extraction lue comme absence d'obligation »,
    pour la deuxième fois.
    """
    vides = [
        numero
        for numero, valeur in document["annexes"].items()
        if valeur["points"] + valeur["sous_points"] == 0
    ]
    assert not vides, f"annexe(s) rendant zero element : {vides}"


# ======================================================================
# La force normative — héritée, et déclarée
# ======================================================================


def test_la_force_normative_est_HERITEE_et_le_DIT(document) -> None:
    """🔴 Un élément de liste ne porte aucun verbe : sa force vient du chapeau.

    ⚠ Et l'héritage est une **lecture**, pas une mesure. Chaque élément cite
    son chapeau pour que le lecteur juge, et déclare qu'il ne porte pas
    d'obligation propre.
    """
    module = _module("instruire_annexes")
    for ligne in document["elements_candidats"]:
        heritee = ligne["force_normative_heritee"]
        assert heritee["du_chapeau_de_l_annexe"], ligne["exigence_candidate_id"]
        assert heritee["nature"] in module.NATURES_DE_CHAPEAU
        assert "LECTURE" in heritee["⚠"]
        # 🔴 Le chapeau cité est bien celui de SON annexe.
        assert (
            heritee["du_chapeau_de_l_annexe"]
            == document["annexes"][ligne["annexe"]]["chapeau"]
        )


def test_un_point_d_annexe_III_n_est_PAS_une_obligation(document) -> None:
    """🔴 LA DISTINCTION QUI COMPTE LE PLUS SÉMANTIQUEMENT.

    L'annexe IV dit « shall contain at least the following information » —
    **obligation**. L'annexe III dit « are the AI systems listed in any of the
    following areas » — **définition**.

    ⚠ Traiter un point d'annexe III comme une obligation ferait apparaître
    **trente-deux « exigences »** là où le texte **définit un périmètre**
    d'applicabilité. L'ambiguïté est conservée et nommée.
    """
    assert document["annexes"]["III"]["nature_du_chapeau"] == "definition"
    assert document["annexes"]["IV"]["nature_du_chapeau"] == "obligation"
    for ligne in document["elements_candidats"]:
        if ligne["annexe"] != "III":
            continue
        joint = " ".join(ligne["ambiguites_conservees"])
        assert "force_DEFINITIONNELLE_et_non_obligatoire" in joint, (
            ligne["exigence_candidate_id"]
        )


def test_un_chapeau_de_nature_AUTRE_laisse_ses_points_sans_force(document) -> None:
    """🔴 `autre` est un refus de deviner, pas un échec.

    Les chapeaux des annexes **VI**, **VII** et **X** sont des **titres nus**,
    sans aucun verbe : « Conformity assessment procedure based on internal
    control ». Leur contenu normatif vit dans leurs points.

    ⚠ Leur prêter une force serait l'inventer. Une correction dont le périmètre
    dépasse le défaut est une seconde erreur.
    """
    # | date | chapeaux `autre` | cause |
    # |---|---|---|
    # | 2026-12-03 (matin) | VI · VII · X | trois titres NUS |
    # | 2026-12-03 (soir) | + **XIV** | l annexe AJOUTEE est instruite, et son chapeau est aussi un titre nu |
    #
    # 🔴 Le chapeau de l annexe XIV est « Annex XIV The list of codes,
    # categories and corresponding types of AI systems for the purpose of the
    # notification procedure referred to in Article 30 » : un titre, sans
    # verbe normatif. Sa phrase normative vit dans son point 4 --
    # « Conformity assessment bodies shall use the lists of codes... ».
    #
    # ⚠ `autre` reste le classement JUSTE : lui preter une force depuis son
    # titre serait l inventer.
    sans_force = {
        numero
        for numero, valeur in document["annexes"].items()
        if valeur["nature_du_chapeau"] == "autre"
    }
    assert sans_force == {"VI", "VII", "X", "XIV"}, sans_force
    for numero in sans_force:
        assert document["annexes"][numero]["forme_qui_a_tranche"] is None
    for ligne in document["elements_candidats"]:
        if ligne["annexe"] not in sans_force:
            continue
        joint = " ".join(ligne["ambiguites_conservees"])
        assert "chapeau_de_nature_INDETERMINEE" in joint


# ======================================================================
# La fidélité aux sources, les doublons, la reproductibilité
# ======================================================================


def test_chaque_element_porte_le_localisateur_de_SON_annexe(document) -> None:
    for ligne in document["elements_candidats"]:
        attendu = f"http://data.europa.eu/eli/reg/2024/1689/oj#anx_{ligne['annexe']}"
        assert ligne["localisateur_officiel"] == attendu
        assert "artificialintelligenceact" not in ligne["localisateur_officiel"]


def test_l_empreinte_est_celle_du_TEXTE_porte(document) -> None:
    """🔴 Une empreinte qui ne vérifie pas sa chaîne ne prouve rien."""
    for ligne in document["elements_candidats"]:
        attendue = hashlib.sha256(ligne["texte"].encode("utf-8")).hexdigest()
        assert ligne["empreinte_du_texte"] == attendue, ligne["exigence_candidate_id"]


def test_un_SOUS_POINT_est_contenu_dans_le_texte_de_son_POINT(document) -> None:
    """🔴 LA HIÉRARCHIE VÉRIFIÉE PAR LE TEXTE, et non seulement par l'étiquette.

    ⚠ Un sous-point étiqueté `P1A` mais dont le texte n'est pas dans le point 1
    signalerait une segmentation décalée — et l'étiquette seule ne le verrait
    pas.
    """
    par_point = {
        (x["annexe"], x["point"]): x["texte"]
        for x in document["elements_candidats"]
        if x["sous_point"] is None
    }
    for ligne in document["elements_candidats"]:
        if ligne["sous_point"] is None:
            continue
        parent = par_point.get((ligne["annexe"], ligne["point"]))
        assert parent is not None, ligne["exigence_candidate_id"]
        assert ligne["texte"] in parent, (
            f"{ligne['exigence_candidate_id']} n est pas contenu dans son point"
        )


def test_les_identifiants_sont_UNIQUES(document) -> None:
    identifiants = [x["exigence_candidate_id"] for x in document["elements_candidats"]]
    doublons = [i for i, n in Counter(identifiants).items() if n > 1]
    assert not doublons, f"identifiant(s) en doublon : {doublons}"


def test_un_doublon_de_TEXTE_porte_des_identifiants_DISTINCTS(document) -> None:
    """🟢 Deux annexes peuvent porter le même élément, et c'est le texte.

    L'annexe VIII répète ses items dans ses sections, et l'annexe IV comme la
    VIII citent « A copy of the EU declaration of conformity ». 🔴 L'épreuve
    exige donc des identifiants distincts, et non l'absence de doublon.
    """
    par_empreinte: dict[str, list[str]] = {}
    for ligne in document["elements_candidats"]:
        par_empreinte.setdefault(ligne["empreinte_du_texte"], []).append(
            ligne["exigence_candidate_id"]
        )
    for identifiants in par_empreinte.values():
        assert len(set(identifiants)) == len(identifiants)


def test_les_decomptes_CONSERVENT_les_effectifs(document) -> None:
    lignes = document["elements_candidats"]
    decomptes = document["decomptes"]
    assert decomptes["elements_candidats"] == len(lignes)
    assert decomptes["annexes_instruites"] == len(document["annexes"])
    assert sum(decomptes["par_nature_de_preuve"].values()) == len(lignes)
    assert sum(decomptes["par_nature_de_chapeau"].values()) == len(document["annexes"])
    assert sum(decomptes["par_forme_de_numerotation"].values()) == len(
        document["annexes"]
    )


def test_les_annexes_AJOUTEES_sont_NOMMEES_et_hors_portee(document) -> None:
    """🔴 Une lacune nommée vaut mieux qu'un dénominateur amputé.

    L'annexe **XIV** est ajoutée par 2026/1744 : son texte vit dans une
    citation de l'acte modificatif. Elle est donc hors portée de cette
    extraction — et elle est **nommée**, comme l'ont été les six articles
    insérés avant d'être instruits.
    """
    # 🔴 L EPREUVE S EST INVERSEE, et c est la reconciliation d un invariant
    # que j avais MOI-MEME rompu. Le jalon du matin annoncait « exhaustivite
    # mecanique 128 / 128 — 100 % » en EXCLUANT l annexe XIV du denominateur.
    #
    # ⚠ Un denominateur qui exclut ce qui manque rend TOUJOURS 100 %. Et c est
    # exactement le defaut que `analyser_dispositions` nommait pour les six
    # articles inseres : « les omettre les ferait disparaitre du denominateur,
    # et un denominateur ampute surevalue tout taux au-dessus ». Je l ai commis
    # en l ayant ecrit.
    #
    # 🟢 L annexe XIV est desormais LUE dans l acte modificatif, bornee au
    # guillemet fermant de son item -- meme borne que les six articles
    # inseres -- et le rapprochement porte sur les QUATORZE annexes annoncees.
    provenance = document["provenance"]
    assert provenance["annexes_de_l_acte_de_base"] == 13
    assert provenance["annexes_annoncees_par_l_inventaire"] == 14
    assert provenance["annexes_AJOUTEES_desormais_instruites"] == ["XIV"]
    assert "COMBLEE" in provenance["comment_les_ajoutees_sont_lues"]
    # 🔴 ET L INVARIANT LUI-MEME : toutes les annexes annoncees sont instruites.
    assert document["decomptes"]["annexes_instruites"] == document["decomptes"][
        "annexes_annoncees"
    ] == 14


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
    module = _module("instruire_annexes")
    with pytest.raises(module.AnnexesRefusees, match="empreinte"):
        module.instruire(bac)


# ======================================================================
# La non-régression des articles, et la compatibilité
# ======================================================================


def test_les_794_exigences_d_ARTICLES_ne_sont_PAS_touchees() -> None:
    """🔴 LA NON-RÉGRESSION, et elle porte sur un autre artefact.

    L'instruction des annexes écrit son propre fichier. Si elle touchait celui
    des articles, les 794 exigences et les 877 clauses du lot précédent
    changeraient en silence.
    """
    articles = CORPUS / "instruction-couche-3.json"
    if not articles.is_file():
        pytest.skip("l'instruction des articles n'est pas la : NON TESTE ici")
    charge = json.loads(articles.read_text(encoding="utf-8"))
    assert charge["decomptes"]["articles_instruits"] == 115
    assert charge["decomptes"]["exigences_candidates"] == 794
    assert charge["decomptes"]["clauses_normatives"] == 877


def test_le_REFERENTIEL_n_est_pas_touche_par_l_instruction_des_annexes() -> None:
    """🔴 LA COMPATIBILITÉ avec les consommateurs.

    189 éléments d'annexe s'ajoutent aux 794 d'articles. Si l'un entrait dans
    `requirements`, le dénominateur de couverture passerait de 41 à près de
    mille et tous les chiffres publiés changeraient de sens en silence.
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
    # 🔴 41 -> 43 le 2026-12-06 : AIA-ART16-K et AIA-ART18 instruites.
    assert len(charge["requirements"]) == 43
    identifiants = {str(r["id"]) for r in charge["requirements"]}
    assert not any(i.startswith("AIA-ANX") for i in identifiants), (
        "un identifiant d element d annexe se trouve dans `requirements`"
    )
