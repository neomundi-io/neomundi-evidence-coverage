"""`C01` — les épreuves du dossier de revue et du dispositif de décision.

🔴 Ce que ces épreuves gardent avant tout : **l'impossibilité de présenter une
proposition comme validée**. C'est la propriété dont tout le reste dépend — un
dossier de revue qui laisserait passer une validation implicite serait pire
qu'absent, parce qu'il porterait l'apparence d'une relecture juridique.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import shutil
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[1]
CORPUS = RACINE / "corpus" / "eu-ai-act" / "2026-07-27"
REFERENTIEL = (
    RACINE.parent
    / "neomundi-evidence-dossiers"
    / "referentials/eu-ai-act/2026-07-27/referential.yaml"
)


def _module(nom: str):
    chemin = RACINE / "scripts" / f"{nom}.py"
    specification = importlib.util.spec_from_file_location(nom, chemin)
    assert specification and specification.loader
    module = importlib.util.module_from_spec(specification)
    sys.modules[nom] = module
    specification.loader.exec_module(module)
    return module


@pytest.fixture(params=["1", "2", "3", "4", "5", "6", "7", "8"])
def dossier(request) -> dict:
    chemin = CORPUS / f"revue-lot-{request.param}.json"
    if not chemin.is_file():
        pytest.skip(f"le dossier du lot {request.param} n'a pas été produit")
    return json.loads(chemin.read_text(encoding="utf-8"))


# ======================================================================
# 🔴 L'impossibilité de présenter une proposition comme validée
# ======================================================================


def test_AUCUNE_fiche_ne_porte_de_decision(dossier) -> None:
    """🔴 LA PROPRIÉTÉ CENTRALE. La troisième colonne est VIDE par construction.

    ⚠ Un dossier produit par ce dépôt ne porte **aucune** décision. Le bloc
    existe, avec son vocabulaire fermé, et il est vide — jusqu'à ce qu'un
    relecteur le remplisse par le module dédié.
    """
    for fiche in dossier["fiches"]:
        decision = fiche["decision_juridique"]
        assert decision["decision"] is None, fiche["identifiant_stable"]
        assert decision["auteur"] is None
        assert decision["date"] is None
        assert decision["justification"] is None
        assert decision["referential_content_revision_visee"] is None
    assert dossier["decomptes"]["decisions_renseignees"] == 0


def test_AUCUNE_fiche_ne_porte_de_checked_on(dossier) -> None:
    """🔴 LA BARRIÈRE. `checked_on` appartient au référentiel, pas à la revue."""
    for fiche in dossier["fiches"]:
        assert fiche["review_status"] == "extracted", fiche["identifiant_stable"]
        assert fiche["checked_on"] is None, fiche["identifiant_stable"]


def test_le_vocabulaire_de_decision_n_offre_PAS_le_mot_valide(dossier) -> None:
    """🔴 Aucune valeur ne signifie « juridiquement validé » — pas même `accepter`.

    ⚠ Accepter une proposition dit qu'elle est **retenue pour la suite**, pas
    qu'elle est validée. Tant que la validation n'a pas eu lieu, le vocabulaire
    ne doit pas offrir le mot — c'est la même règle que `STATUTS_DE_RELECTURE`
    pour les candidats.
    """
    module = _module("dossier_de_revue")
    assert "valide" not in " ".join(module.DECISIONS)
    assert "validated" not in " ".join(module.DECISIONS)
    for fiche in dossier["fiches"]:
        assert fiche["decision_juridique"]["vocabulaire_ferme"] == list(
            module.DECISIONS
        )


def test_les_TROIS_colonnes_ne_se_melangent_pas(dossier) -> None:
    """🔴 Une analyse rendue dans la même colonne qu'une décision se lit comme
    une décision.

    L'épreuve vérifie que chaque fiche porte les trois blocs **séparés**, et
    que chacun déclare sa nature.
    """
    assert set(dossier["les_trois_colonnes"]) >= {
        "texte_source",
        "analyse_produite",
        "decision_juridique",
    }
    for fiche in dossier["fiches"]:
        assert "texte_source" in fiche
        assert "analyse_produite" in fiche
        assert "decision_juridique" in fiche
        # 🔴 Chaque colonne dit d'où elle vient.
        assert "Journal officiel" in fiche["texte_source"]["⚠"]
        assert "FORME" in fiche["analyse_produite"]["⚠"]
        assert "VIDE par construction" in fiche["decision_juridique"]["🔴"]


def test_une_proposition_se_DIT_proposee(dossier) -> None:
    """⚠ Le nom du champ porte l'avertissement, pas seulement la documentation."""
    for fiche in dossier["fiches"]:
        proposition = fiche["analyse_produite"]["proposition_d_interpretation"]
        assert "formulation_PROPOSEE" in proposition
        assert "PROPOSITION" in proposition["⚠"]
        assert proposition["chaine_d_argumentation"], fiche["identifiant_stable"]


# ======================================================================
# La fidélité aux sources
# ======================================================================


def test_le_texte_source_est_FIDELE_a_l_instruction(dossier) -> None:
    """🔴 Le dossier ne reformule RIEN : il recopie et vérifie l'empreinte."""
    source = CORPUS / dossier["provenance"]["instruction_source"]
    instruction = json.loads(source.read_text(encoding="utf-8"))
    # 🔴 LA COMPARAISON PASSE PAR LE NORMALISEUR, et non par un nom de champ.
    # Une exigence d article porte `phrase` la ou un element d annexe porte
    # `texte` : comparer au champ `texte` echouait sur les lots d articles.
    module = _module("dossier_de_revue")
    genre = "annexes" if "annexes" in source.name else "articles"
    clef = "elements_candidats" if genre == "annexes" else "exigences_candidates"
    par_identifiant = {x["exigence_candidate_id"]: x for x in instruction[clef]}
    for fiche in dossier["fiches"]:
        origine = module.normaliser(par_identifiant[fiche["identifiant_stable"]], genre)
        texte = fiche["texte_source"]
        assert texte["texte_reglementaire_exact"] == origine["texte"]
        assert texte["reference_officielle_eli"] == par_identifiant[
            fiche["identifiant_stable"]
        ]["localisateur_officiel"]
        attendue = hashlib.sha256(
            texte["texte_reglementaire_exact"].encode("utf-8")
        ).hexdigest()
        assert texte["empreinte_sha256"] == attendue, fiche["identifiant_stable"]


def test_la_provenance_remonte_aux_OCTETS_officiels(dossier) -> None:
    source = CORPUS / dossier["provenance"]["instruction_source"]
    assert (
        hashlib.sha256(source.read_bytes()).hexdigest()
        == dossier["provenance"]["empreinte_de_l_instruction"]
    )
    for declaree in dossier["provenance"]["octets_officiels"]:
        chemin = CORPUS / "sources" / declaree["fichier"]
        assert hashlib.sha256(chemin.read_bytes()).hexdigest() == declaree["sha256"]


def test_la_hierarchie_est_PORTEE_par_chaque_fiche(dossier) -> None:
    # 🔴 DEUX formes de hierarchie, et chacune doit etre COMPLETE dans la sienne.
    #
    # ⚠ Ma premiere version exigeait `annexe` et `point` : elle echouait sur les
    # lots d articles, dont la position est `article` + rang de disposition.
    # Exiger la forme d un genre sur l autre genre ne mesure pas la hierarchie :
    # cela mesure le genre.
    for fiche in dossier["fiches"]:
        position = fiche["texte_source"]["position_hierarchique"]
        if "annexe" in position:
            assert position["annexe"], fiche["identifiant_stable"]
            assert position["point"], fiche["identifiant_stable"]
        else:
            assert position["article"], fiche["identifiant_stable"]
            assert position["rang_de_la_disposition"], fiche["identifiant_stable"]


# ======================================================================
# La classification de difficulté — une CLASSE, jamais une durée
# ======================================================================


def test_la_difficulte_est_une_CLASSE_et_jamais_une_duree(dossier) -> None:
    """🔴 Classer n'est pas chiffrer.

    ⚠ Inventer une durée ou un coût de validation juridique serait exactement
    ce que ce chantier refuse. L'épreuve vérifie qu'aucun champ de durée ou de
    coût n'apparaît dans le dossier.
    """
    module = _module("dossier_de_revue")

    # 🔴 L EPREUVE PORTE SUR LES CLEFS, et non sur la serialisation entiere.
    #
    # ⚠ Ma premiere version cherchait « duree » dans tout le JSON. Elle
    # echouait sur la RESERVE qui nomme le defaut qu elle garde : « une CLASSE,
    # pas une duree. Aucun cout ni delai de validation juridique n est avance
    # ici. » C est exactement le piege paye sur la garde `date.today()` --
    # **une garde qui refuse qu on NOMME le defaut qu elle garde est une
    # mauvaise garde**.
    #
    # 🟢 Un champ de duree se reconnait a son NOM, pas a sa mention.
    def _clefs(objet) -> set[str]:
        trouvees: set[str] = set()
        if isinstance(objet, dict):
            for clef, valeur in objet.items():
                trouvees.add(str(clef))
                trouvees |= _clefs(valeur)
        elif isinstance(objet, list):
            for valeur in objet:
                trouvees |= _clefs(valeur)
        return trouvees

    interdits = ("duree", "heures", "cout", "tarif", "jours", "minutes", "prix")
    fautives = sorted(
        c for c in _clefs(dossier) if any(mot in c.lower() for mot in interdits)
    )
    assert not fautives, (
        f"clef(s) de duree ou de cout dans le dossier : {fautives}. 🔴 Aucune "
        "duree ni aucun cout de validation juridique ne doit y figurer."
    )
    for fiche in dossier["fiches"]:
        difficulte = fiche["analyse_produite"]["difficulte_de_revue"]
        assert difficulte["classe"] in module.DIFFICULTES
        assert difficulte["criteres_releves"], fiche["identifiant_stable"]
        assert "duree" in difficulte["⚠"]


def test_le_plus_difficile_l_emporte(dossier) -> None:
    """🔴 Un élément à la fois ambigu et complexe est `ambigu`.

    ⚠ Prendre le moins difficile flatterait le volume soumis au juriste.
    """
    for fiche in dossier["fiches"]:
        difficulte = fiche["analyse_produite"]["difficulte_de_revue"]
        if difficulte["classe"] != "ambigu":
            joint = " ".join(fiche["analyse_produite"]["ambiguites_residuelles"])
            assert "chapeau_de_nature_INDETERMINEE" not in joint
            assert "portee_CONDITIONNELLE_non_resolue" not in joint


def test_les_decomptes_CONSERVENT_les_effectifs(dossier) -> None:
    fiches = dossier["fiches"]
    decomptes = dossier["decomptes"]
    assert decomptes["elements_du_lot"] == len(fiches)
    assert sum(decomptes["par_difficulte"].values()) == len(fiches)
    assert decomptes["acteur_propose"] + decomptes["acteur_indetermine"] == len(fiches)
    assert decomptes["questions_posees"] == sum(
        len(f["questions_au_relecteur"]) for f in fiches
    )


def test_chaque_fiche_pose_au_moins_une_QUESTION_ou_est_simple(dossier) -> None:
    """⚠ Une fiche sans question laisse le relecteur deviner ce qu'on attend."""
    # 🔴 UNE FICHE PEUT N AVOIR AUCUNE QUESTION PROPRE, et ce n est pas un
    # defaut : sa seule question etait celle du chapeau, et le GROUPE la porte
    # desormais. L epreuve exige donc qu une fiche non simple soit couverte par
    # une question PROPRE **ou** par un groupe.
    #
    # ⚠ Ma premiere version exigeait une question propre a chaque fiche non
    # simple. Elle echouait apres la mutualisation -- c est-a-dire qu elle
    # refusait exactement ce que la mutualisation produit.
    gouvernes = {
        identifiant
        for groupe in dossier["groupes_de_chapeau"]
        if groupe["question_MUTUALISEE"]
        for identifiant in groupe["identifiants_gouvernes"]
    }
    for fiche in dossier["fiches"]:
        if fiche["analyse_produite"]["difficulte_de_revue"]["classe"] == "simple":
            continue
        assert (
            fiche["questions_au_relecteur"]
            or fiche["identifiant_stable"] in gouvernes
        ), fiche["identifiant_stable"]


# ======================================================================
# Les refus du dossier
# ======================================================================


def test_un_lot_inconnu_est_REFUSE() -> None:
    module = _module("dossier_de_revue")
    with pytest.raises(module.RevueRefusee, match="inconnu"):
        module.batir(CORPUS, "99")


def test_un_lot_qui_ne_retient_RIEN_est_refuse(tmp_path) -> None:
    """🔴 Un dossier vide se lirait comme un lot traité."""
    module = _module("dossier_de_revue")
    bac = tmp_path / "corpus"
    shutil.copytree(CORPUS, bac)
    source = bac / "instruction-annexes-couche-3.json"
    charge = json.loads(source.read_text(encoding="utf-8"))
    charge["elements_candidats"] = [
        x for x in charge["elements_candidats"] if x["annexe"] != "IV"
    ]
    source.write_text(
        json.dumps(charge, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    with pytest.raises(module.RevueRefusee, match="AUCUN element"):
        module.batir(bac, "1")


# ======================================================================
# Le dispositif de décision
# ======================================================================


@pytest.fixture
def copie(tmp_path) -> Path:
    chemin = CORPUS / "revue-lot-1.json"
    if not chemin.is_file():
        pytest.skip("le dossier du lot 1 n'a pas été produit")
    cible = tmp_path / "revue-lot-1.json"
    shutil.copy(chemin, cible)
    return cible


def _referentiel_ou_abstention() -> Path:
    if not REFERENTIEL.is_file():
        pytest.skip(
            "le referentiel voisin n est pas la : le dispositif de decision "
            "est NON TESTE ici, et il le declare"
        )
    return REFERENTIEL


def _revision() -> str:
    import yaml

    return str(
        yaml.safe_load(_referentiel_ou_abstention().read_text(encoding="utf-8"))[
            "referential_content_revision"
        ]
    )


def test_une_decision_NOMINALE_s_enregistre_avec_sa_tracabilite(copie) -> None:
    """🟢 Décision, justification, auteur, date, révision visée — les cinq."""
    module = _module("enregistrer_decision")
    fiche = module.enregistrer(
        copie,
        "AIA-ANXIV-P1",
        "accepter",
        "Relecteur d essai",
        "2026-12-04",
        "Element attendu de la documentation imposee par le chapeau.",
        _revision(),
        _referentiel_ou_abstention(),
    )
    decision = fiche["decision_juridique"]
    assert decision["decision"] == "accepter"
    assert decision["auteur"] == "Relecteur d essai"
    assert decision["date"] == "2026-12-04"
    assert decision["justification"]
    assert decision["referential_content_revision_visee"] == _revision()
    # 🔴 LA BARRIÈRE TIENT APRÈS L'ÉCRITURE.
    assert fiche["checked_on"] is None
    assert fiche["review_status"] == "extracted"
    relu = json.loads(copie.read_text(encoding="utf-8"))
    assert relu["decomptes"]["decisions_renseignees"] == 1


def test_une_decision_de_revue_n_ecrit_JAMAIS_checked_on(copie) -> None:
    """🔴 L'ÉPREUVE QUI COMPTE LE PLUS.

    Les cinq décisions du vocabulaire sont exercées, et **aucune** ne renseigne
    `checked_on`. ⚠ Accepter une proposition n'est pas la valider.
    """
    module = _module("enregistrer_decision")
    referentiel, revision = _referentiel_ou_abstention(), _revision()
    charge = json.loads(copie.read_text(encoding="utf-8"))
    identifiants = [f["identifiant_stable"] for f in charge["fiches"]]
    for rang, decision in enumerate(module.DECISIONS):
        fiche = module.enregistrer(
            copie,
            identifiants[rang],
            decision,
            "Relecteur",
            "2026-12-04",
            "justification d essai",
            revision,
            referentiel,
            interpretation_corrigee="texte de remplacement",
        )
        assert fiche["checked_on"] is None, decision
        assert fiche["review_status"] == "extracted", decision


def test_une_REVISION_divergente_est_refusee(copie) -> None:
    """🔴 Une décision prise sur un texte dit quelque chose de CE texte.

    ⚠ Ce dépôt a payé le défaut inverse : une révision qui ne bougeait pas
    quand le contenu bougeait. Une décision visant une autre révision serait la
    même faute, avec une signature humaine dessus.
    """
    module = _module("enregistrer_decision")
    with pytest.raises(module.DecisionRefusee, match="revision visee"):
        module.enregistrer(
            copie,
            "AIA-ANXIV-P1",
            "accepter",
            "Relecteur",
            "2026-12-04",
            "x",
            "1970-01-01",
            _referentiel_ou_abstention(),
        )


def test_une_decision_DEJA_prise_n_est_pas_reecrite_en_silence(copie) -> None:
    """🔴 On ne réécrit pas une décision humaine en silence."""
    module = _module("enregistrer_decision")
    referentiel, revision = _referentiel_ou_abstention(), _revision()
    module.enregistrer(
        copie, "AIA-ANXIV-P1", "accepter", "Premier", "2026-12-04", "x", revision,
        referentiel,
    )
    with pytest.raises(module.DecisionDejaPrise, match="DEJA"):
        module.enregistrer(
            copie, "AIA-ANXIV-P1", "refuser", "Second", "2026-12-05", "y", revision,
            referentiel,
        )


def test_chaque_decision_exige_ce_qu_elle_doit_exiger(copie) -> None:
    """🔴 `corriger` sans texte de remplacement laisse la fiche pire qu'avant."""
    module = _module("enregistrer_decision")
    referentiel, revision = _referentiel_ou_abstention(), _revision()
    with pytest.raises(module.DecisionRefusee, match="interpretation_corrigee"):
        module.enregistrer(
            copie, "AIA-ANXIV-P1", "corriger", "R", "2026-12-04", "x", revision,
            referentiel,
        )
    with pytest.raises(module.DecisionRefusee, match="justification"):
        module.enregistrer(
            copie, "AIA-ANXIV-P1", "refuser", "R", "2026-12-04", "   ", revision,
            referentiel,
        )


def test_une_date_non_ISO_et_un_auteur_vide_sont_refuses(copie) -> None:
    """⚠ La date d'une décision se DÉCLARE : elle n'est jamais lue sur l'horloge."""
    module = _module("enregistrer_decision")
    referentiel, revision = _referentiel_ou_abstention(), _revision()
    with pytest.raises(module.DecisionRefusee, match="date"):
        module.enregistrer(
            copie, "AIA-ANXIV-P1", "accepter", "R", "04/12/2026", "x", revision,
            referentiel,
        )
    with pytest.raises(module.DecisionRefusee, match="auteur"):
        module.enregistrer(
            copie, "AIA-ANXIV-P1", "accepter", "  ", "2026-12-04", "x", revision,
            referentiel,
        )


def test_une_decision_hors_VOCABULAIRE_est_refusee(copie) -> None:
    module = _module("enregistrer_decision")
    with pytest.raises(module.DecisionRefusee, match="hors du vocabulaire ferme"):
        module.enregistrer(
            copie, "AIA-ANXIV-P1", "valider", "R", "2026-12-04", "x",
            _revision(), _referentiel_ou_abstention(),
        )


# ======================================================================
# La compatibilité avec les consommateurs
# ======================================================================


def test_le_REFERENTIEL_n_est_pas_touche_par_la_revue() -> None:
    """🔴 Le dossier de revue ne fait entrer AUCUNE exigence au référentiel."""
    import yaml

    if not REFERENTIEL.is_file():
        pytest.skip("le referentiel voisin n est pas la : NON TESTE ici")
    charge = yaml.safe_load(REFERENTIEL.read_text(encoding="utf-8"))
    # 🔴 41 -> 43 le 2026-12-06 : AIA-ART16-K et AIA-ART18 instruites.
    assert len(charge["requirements"]) == 43
    identifiants = {str(r["id"]) for r in charge["requirements"]}
    assert not any(i.startswith("AIA-ANX") for i in identifiants)


def test_les_instructions_ne_sont_PAS_touchees_par_la_revue() -> None:
    """🔴 NON-RÉGRESSION — 115 / 794 / 877 et 14 / 199."""
    articles = json.loads(
        (CORPUS / "instruction-couche-3.json").read_text(encoding="utf-8")
    )["decomptes"]
    annexes = json.loads(
        (CORPUS / "instruction-annexes-couche-3.json").read_text(encoding="utf-8")
    )["decomptes"]
    assert articles["articles_instruits"] == 115
    assert articles["exigences_candidates"] == 794
    assert articles["clauses_normatives"] == 877
    assert annexes["annexes_instruites"] == 14
    assert annexes["elements_candidats"] == 199


# ======================================================================
# 🔴 L'INVARIANT DE COUVERTURE — le plan de revue ne laisse rien dehors
# ======================================================================


def test_les_lots_COUVRENT_tous_les_elements_instruits() -> None:
    """🔴 L'ÉPREUVE QUI A FAIT NAÎTRE LE LOT 8.

    Mesure du 2026-12-03 : les **sept** premiers lots laissaient **328
    éléments hors de tout lot** — `institution_union` (146),
    `organisme_notifie` (57), `autorite_nationale` (47), `plusieurs_classes`
    (45), `etat_membre` (33). Les lots 6 et 7 ne prennent que `operateur` et
    `indetermine`.

    ⚠ **Un plan de revue qui laisse des éléments hors lot est un dénominateur
    amputé**, et c'est le défaut que ce dépôt nomme depuis les six articles
    insérés : *« les omettre les ferait disparaître du dénominateur, et un
    dénominateur amputé surévalue tout taux au-dessus »*.

    🔴 L'invariant l'interdit désormais, et il est vérifié dans les **deux**
    sens : aucun élément hors lot, et aucune fiche sans élément d'origine.
    """
    module = _module("dossier_de_revue")
    articles = json.loads(
        (CORPUS / "instruction-couche-3.json").read_text(encoding="utf-8")
    )["exigences_candidates"]
    annexes = json.loads(
        (CORPUS / "instruction-annexes-couche-3.json").read_text(encoding="utf-8")
    )["elements_candidats"]
    tous = {x["exigence_candidate_id"] for x in articles} | {
        x["exigence_candidate_id"] for x in annexes
    }

    dans_un_lot: set[str] = set()
    manquants: list[str] = []
    for lot in sorted(module.LOTS):
        chemin = CORPUS / f"revue-lot-{lot}.json"
        if not chemin.is_file():
            manquants.append(lot)
            continue
        charge = json.loads(chemin.read_text(encoding="utf-8"))
        dans_un_lot |= {f["identifiant_stable"] for f in charge["fiches"]}

    if manquants:
        pytest.skip(
            f"lot(s) {manquants} non bati(s) : la couverture est NON TESTEE "
            "ici, et elle le declare"
        )

    hors = sorted(tous - dans_un_lot)
    assert not hors, (
        f"{len(hors)} element(s) instruit(s) hors de TOUT lot de revue : "
        f"{hors[:8]}. 🔴 Un plan de revue qui laisse des elements dehors est "
        "un denominateur ampute."
    )
    # 🔴 Et dans l AUTRE sens : aucune fiche ne porte un identifiant qui
    # n existe pas dans les instructions.
    inventes = sorted(dans_un_lot - tous)
    assert not inventes, (
        f"fiche(s) sans element d origine : {inventes[:8]}. Une fiche inventee "
        "serait pire qu un element manquant."
    )


def test_les_lots_d_ARTICLES_ne_se_recouvrent_pas() -> None:
    """🔴 Un élément dans deux lots serait relu deux fois, et compté deux fois.

    ⚠ Les lots 6, 7 et 8 partitionnent les 794 exigences d'articles par classe
    d'acteur. Un recouvrement signalerait qu'une classe apparaît dans deux
    filtres.
    """
    module = _module("dossier_de_revue")
    vus: dict[str, str] = {}
    doublons: list[tuple[str, str, str]] = []
    for lot in sorted(module.LOTS):
        chemin = CORPUS / f"revue-lot-{lot}.json"
        if not chemin.is_file():
            pytest.skip(f"lot {lot} non bati : NON TESTE ici")
        charge = json.loads(chemin.read_text(encoding="utf-8"))
        for fiche in charge["fiches"]:
            identifiant = fiche["identifiant_stable"]
            if identifiant in vus:
                doublons.append((identifiant, vus[identifiant], lot))
            vus[identifiant] = lot
    assert not doublons, f"element(s) dans deux lots : {doublons[:6]}"


def test_une_question_MUTUALISEE_retire_son_genre_et_RIEN_de_plus(dossier) -> None:
    """🔴 Mutualiser une question propre serait perdre une difficulté.

    Le groupe de chapeau hisse la question de genre `nature_du_chapeau`. Les
    conditions, les exceptions et les renvois restent sur la fiche.

    ⚠ Et ma première version de la mutualisation ne retirait **rien** : elle
    rapprochait les 48 premiers caractères de deux formulations de la même
    question de fond. J'annonçais pourtant une mutualisation. Un rapprochement
    par le TEXTE de deux formulations est fragile par nature — la mutualisation
    se fait par **genre**, exactement.
    """
    module = _module("dossier_de_revue")
    gouvernes = {
        identifiant
        for groupe in dossier["groupes_de_chapeau"]
        if groupe["question_MUTUALISEE"]
        for identifiant in groupe["identifiants_gouvernes"]
    }
    for fiche in dossier["fiches"]:
        genres = {q["genre"] for q in fiche["questions_au_relecteur"]}
        assert genres <= set(module.GENRES_DE_QUESTION), genres
        if fiche["identifiant_stable"] in gouvernes:
            assert module.GENRE_MUTUALISE_PAR_LE_CHAPEAU not in genres, (
                f"{fiche['identifiant_stable']} est gouverne par un groupe et "
                "garde pourtant la question de chapeau"
            )
    # 🔴 Le decompte de retraits se boucle avec le nombre d elements gouvernes.
    assert dossier["decomptes"][
        "questions_retirees_des_fiches_par_mutualisation"
    ] == len(gouvernes)


def test_une_decision_de_CHAPEAU_est_vide_elle_aussi(dossier) -> None:
    """🔴 Un groupe porte une décision, et elle est vide par construction.

    ⚠ Une décision de chapeau ne DÉCIDE PAS les points : elle fixe la question
    commune. Chaque point garde ses questions propres.
    """
    module = _module("dossier_de_revue")
    for groupe in dossier["groupes_de_chapeau"]:
        decision = groupe["decision_de_chapeau"]
        assert decision["decision"] is None, groupe["annexe"]
        assert decision["auteur"] is None and decision["date"] is None
        assert decision["vocabulaire_ferme"] == list(module.DECISIONS)
        assert "ne DECIDE PAS les points" in decision["🔴"]
        assert groupe["elements_gouvernes"] == len(groupe["identifiants_gouvernes"])
    assert dossier["decomptes"]["decisions_de_chapeau_renseignees"] == 0
