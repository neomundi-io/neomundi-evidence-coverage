"""Le corpus de conformite du contrat de valorisation.

🔴 Un contrat partage qui n est pas EPROUVE n est pas un contrat : c est une
intention. Ce module lit le contrat et verifie que **ce moteur-ci** honore
chacun de ses refus obligatoires.

⚠ Un second implementeur -- le Performance & Value Engine -- copiera ce contrat
et ce corpus octet pour octet. S il les fait passer, les deux moteurs partagent
leurs invariants **sans partager une ligne de code**. C est le but : la
mutualisation porte sur les invariants, jamais sur les donnees.

🔴 **Les refus sont LUS du contrat, jamais retapes ici.** Un refus ajoute au
contrat et oublie dans les tests laisserait le contrat mentir sur ce qui est
verifie -- et le test `test_TOUS_les_refus_du_contrat_sont_eprouves` le refuse.
"""

from __future__ import annotations

import hashlib
import json
import tempfile
from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest

from neomundi_coverage.applicabilite import charger as charger_exigences
from neomundi_coverage.applicabilite import perimetre
from neomundi_coverage.contribution import contribution
from neomundi_coverage.correspondances import charger as charger_rapprochement
from neomundi_coverage.economie import (
    DUREES,
    ETATS,
    EconomieRefusee,
    calculer,
    charger_catalogue,
    charger_jeux,
)
from neomundi_coverage.registre_capacites import charger as charger_registre

RACINE = Path(__file__).resolve().parents[1]
# 🔴 La v2 : six etats, et deux refus nouveaux. La v1 reste dans le depot
# comme version SUPERSEDEE -- un domaine ferme ne se modifie pas sans
# changer de version.
CONTRAT = RACINE / "contrat-valorisation" / "neomundi.valorisation-2.contrat.json"
CONTRAT_V1 = RACINE / "contrat-valorisation" / "neomundi.valorisation-1.contrat.json"
CORPUS = RACINE / "corpus" / "eu-ai-act" / "2026-07-27"
V1 = RACINE / "correspondances" / "eu-ai-act" / "2026-07-27" / "v1"
TACHES = RACINE / "economie" / "taches" / "2026-12-01"
HYPOTHESES = RACINE / "economie" / "hypotheses" / "2026-12-01"


@pytest.fixture(scope="module")
def contrat() -> dict:
    return json.loads(CONTRAT.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def refus(contrat: dict) -> dict[str, dict]:
    return {str(r["id"]): r for r in contrat["refus_obligatoires"]}


@pytest.fixture(scope="module")
def materiel():
    registre = charger_registre()
    exigences = charger_exigences(CORPUS)
    rapprochement = charger_rapprochement(V1, CORPUS, registre)
    profil = exigences.profil("provider", "annex_iii_high_risk", date(2028, 1, 1))
    return (
        contribution(perimetre(exigences, profil), rapprochement),
        charger_catalogue(TACHES),
        charger_jeux(HYPOTHESES),
    )


def _jeu_modifie(jeu, nom: str, valeur: object):
    parametres = {k: dict(v) for k, v in jeu.parametres.items()}
    parametres.setdefault(nom, {"etat": "estime", "source": "test"})
    parametres[nom]["valeur"] = valeur
    return replace(jeu, parametres=parametres)


# --------------------------------------------------------------------------
# Le contrat lui-meme
# --------------------------------------------------------------------------


def test_le_contrat_se_charge_et_declare_son_empreinte_stable(contrat: dict) -> None:
    """⚠ L empreinte est imprimee pour qu un second implementeur la cite."""
    empreinte = hashlib.sha256(CONTRAT.read_bytes()).hexdigest()
    assert len(empreinte) == 64
    assert contrat["contrat"] == "neomundi.valorisation"
    assert contrat["version"] == 2


def test_le_domaine_des_ETATS_du_contrat_est_CELUI_du_moteur(contrat: dict) -> None:
    """🔴 Si les deux divergeaient, le moteur ne serait pas conforme a ce qu il
    declare implementer -- et personne ne le verrait."""
    assert tuple(contrat["etats"]["domaine_ferme"]) == ETATS


def test_le_contrat_ne_declare_AUCUNE_donnee(contrat: dict) -> None:
    """🔴 Ni duree, ni taux, ni prix. Un contrat qui porterait une duree ferait
    porter a un moteur les choix de l autre."""
    texte = json.dumps(contrat, ensure_ascii=False)
    for interdit in (
        "temps_de_reference_h",
        "taux_horaire_charge_eur",
        "prix_neomundi",
        "frequence_par_an",
    ):
        assert interdit not in texte, (
            f"le contrat porte {interdit!r} : ce serait une DONNEE, et les "
            "donnees ne se mutualisent pas"
        )


def test_le_contrat_SEPARE_les_deux_objets_sans_les_additionner(contrat: dict) -> None:
    """🔴 La forme du calcul est la meme ; les objets ne le sont pas."""
    objets = contrat["les_deux_objets"]
    assert objets["economie_client"]["qui_paie_la_reference"] == "le client"
    assert objets["productivite_interne"]["qui_paie_la_reference"] == "NeoMundi"
    assert objets["economie_client"]["denominateur"] != (
        objets["productivite_interne"]["denominateur"]
    )
    assert any("additionner" in x for x in objets["ce_qui_NE_l_est_PAS"])


def test_le_catalogue_des_TACHES_est_declare_MUTUALISABLE(contrat: dict) -> None:
    """🟢 Les sept taches sont independantes du referentiel : c est ce qui rend
    la mutualisation reelle, et c est aussi ce qui cree le risque de double
    comptage que `REFUS-MUTUALISATION-SUPERIEURE-A-UN` ferme."""
    mutualisable = " ".join(contrat["les_deux_objets"]["ce_qui_est_MUTUALISABLE"])
    assert "TACHES" in mutualisable


# --------------------------------------------------------------------------
# 🔴 Chaque refus obligatoire, eprouve sur CE moteur
# --------------------------------------------------------------------------


def test_REFUS_PRIX_ABSENT(materiel, refus: dict) -> None:
    contrib, catalogue, jeux = materiel
    assert "REFUS-PRIX-ABSENT" in refus
    for jeu in jeux.values():
        resultat = calculer(contrib, catalogue, jeu)
        assert resultat.economies_nettes.nombre is None
        assert resultat.roi.nombre is None


def test_REFUS_COUT_NUL(materiel, refus: dict) -> None:
    contrib, catalogue, jeux = materiel
    assert "REFUS-COUT-NUL" in refus
    gratuit = _jeu_modifie(jeux["prudent"], "prix_neomundi_annuel_eur", 0.0)
    gratuit = _jeu_modifie(gratuit, "cout_exploitation_annuel_eur", 0.0)
    assert calculer(contrib, catalogue, gratuit).roi.nombre is None


def test_REFUS_ROI_TOUJOURS_POSITIF(materiel, refus: dict) -> None:
    contrib, catalogue, jeux = materiel
    assert "REFUS-ROI-TOUJOURS-POSITIF" in refus
    cher = _jeu_modifie(jeux["prudent"], "prix_neomundi_annuel_eur", 500_000.0)
    roi = calculer(contrib, catalogue, cher).roi.nombre
    assert roi is not None
    assert roi < 0


def test_REFUS_ETP_UNIVERSEL(materiel, refus: dict) -> None:
    contrib, catalogue, jeux = materiel
    assert "REFUS-ETP-UNIVERSEL" in refus
    bases = {j.valeur("base_etp_heures_par_an").nombre for j in jeux.values()}
    assert len(bases) == 1, "la base ETP doit etre identique entre scenarios"
    resultat = calculer(contrib, catalogue, jeux["median"])
    assert "1607" in resultat.etp_libere.comment.replace(" ", "")


def test_REFUS_MUTUALISATION_SUPERIEURE_A_UN(materiel, refus: dict) -> None:
    contrib, catalogue, jeux = materiel
    assert "REFUS-MUTUALISATION-SUPERIEURE-A-UN" in refus
    with pytest.raises(EconomieRefusee, match="mutualisation"):
        calculer(
            contrib,
            catalogue,
            _jeu_modifie(jeux["median"], "mutualisation_entre_referentiels", 1.5),
        )


def test_REFUS_RESIDUEL_SUPERIEUR_A_LA_REFERENCE(
    tmp_path: Path, refus: dict
) -> None:
    assert "REFUS-RESIDUEL-SUPERIEUR-A-LA-REFERENCE" in refus
    brut = json.loads((TACHES / "taches.json").read_text(encoding="utf-8"))
    brut["taches"][0]["temps_residuel_couverture_partielle_h"] = 99.0
    (tmp_path / "taches.json").write_text(
        json.dumps(brut, ensure_ascii=False), encoding="utf-8"
    )
    with pytest.raises(EconomieRefusee, match="economie negative"):
        charger_catalogue(tmp_path)


def test_REFUS_PARAMETRE_COMBLE(materiel, refus: dict) -> None:
    contrib, catalogue, jeux = materiel
    assert "REFUS-PARAMETRE-COMBLE" in refus
    ampute = replace(
        jeux["median"],
        parametres={
            k: v
            for k, v in jeux["median"].parametres.items()
            if k != "taux_horaire_charge_eur"
        },
    )
    with pytest.raises(EconomieRefusee, match="ne porte pas le parametre"):
        calculer(contrib, catalogue, ampute)


def test_REFUS_FORFAIT_SANS_CALIBRAGE(tmp_path: Path, refus: dict) -> None:
    assert "REFUS-FORFAIT-SANS-CALIBRAGE" in refus
    brut = json.loads((TACHES / "taches.json").read_text(encoding="utf-8"))
    for tache in brut["taches"]:
        if tache["unite"] == "par_dossier":
            tache.pop("calibre_pour_un_perimetre_de_exigences", None)
    (tmp_path / "taches.json").write_text(
        json.dumps(brut, ensure_ascii=False), encoding="utf-8"
    )
    with pytest.raises(EconomieRefusee, match="sans calibrage declare"):
        charger_catalogue(tmp_path)


def test_REFUS_REGLE_IMPLICITE(materiel, refus: dict) -> None:
    """Et chaque valeur du domaine doit etre ATTEIGNABLE -- les deux regles
    rendent des resultats differents, donc aucune n est du code mort."""
    contrib, catalogue, jeux = materiel
    assert "REFUS-REGLE-IMPLICITE" in refus
    with pytest.raises(EconomieRefusee, match="regle par dossier"):
        calculer(
            contrib,
            catalogue,
            _jeu_modifie(jeux["median"], "regle_residuel_par_dossier", "moyenne"),
        )
    resultats = {
        regle: calculer(
            contrib,
            catalogue,
            _jeu_modifie(jeux["optimiste"], "regle_residuel_par_dossier", regle),
        ).heures_economisees.nombre
        for regle in ("plus_defavorable", "pondere_par_couverture")
    }
    assert len(set(resultats.values())) == 2


def test_REFUS_ETAT_SURCLASSE(materiel, refus: dict) -> None:
    """Des heures MESUREES multipliees par un taux SUPPOSE ne font pas une
    economie mesuree."""
    contrib, _catalogue, jeux = materiel
    assert "REFUS-ETAT-SURCLASSE" in refus
    brut = json.loads((TACHES / "taches.json").read_text(encoding="utf-8"))
    for tache in brut["taches"]:
        tache["etat_par_duree"] = dict.fromkeys(DUREES, "mesure")
    ailleurs = Path(tempfile.mkdtemp())
    (ailleurs / "taches.json").write_text(
        json.dumps(brut, ensure_ascii=False), encoding="utf-8"
    )
    # 🔴 Deduplication NEUTRALISEE : elle est a l etat `simule`, et ce refus
    # porte sur la PROPAGATION depuis le catalogue -- pas sur elle.
    sans_dedup = _jeu_modifie(
        jeux["median"], "part_incrementale_sur_preuve_partagee", 1.0
    )
    resultat = calculer(contrib, charger_catalogue(ailleurs), sans_dedup)
    assert resultat.heures_economisees.etat == "mesure"
    assert resultat.economies_brutes.etat == "estime"


def test_REFUS_CONFORMITE(materiel, refus: dict) -> None:
    contrib, catalogue, jeux = materiel
    assert "REFUS-CONFORMITE" in refus
    rendu = json.dumps(
        calculer(contrib, catalogue, jeux["median"]).decomptes(), ensure_ascii=False
    ).lower()
    for mot in ("conforme", "compliant", "conformite"):
        assert mot not in rendu


def test_REFUS_ADDITION_DES_DEUX_OBJETS(materiel, refus: dict) -> None:
    """🔴 Ce moteur ne connait QU UN objet -- l economie client -- et il n a
    aucun champ qui pourrait porter l autre. C est la forme la plus sure de ce
    refus : l impossibilite, pas la discipline."""
    contrib, catalogue, jeux = materiel
    assert "REFUS-ADDITION-DES-DEUX-OBJETS" in refus
    rendu = calculer(contrib, catalogue, jeux["median"]).decomptes()
    for interdit in ("productivite", "livrables", "agents", "interne"):
        assert not any(interdit in str(k).lower() for k in rendu)


def test_la_CONTRE_PREUVE_exigee_par_le_contrat_est_bien_faite(
    materiel, contrat: dict
) -> None:
    """🔴 « A effectif couvert EGAL, une ventilation differente doit rendre des
    heures DIFFERENTES. » Le contrat l exige ; voici l epreuve."""
    contrib, catalogue, jeux = materiel
    assert "EGAL" in contrat["forme_du_calcul"]["contre_preuve_exigee"]

    class Deplacee:
        """⚠ Elle porte `lignes`, `rang_dans_son_groupe` et
        `exigences_partageant_une_preuve` : le moteur deduplique la preuve, et
        une contribution factice qui n en saurait rien testerait un autre
        moteur que celui qui tourne.

        🔴 Aucune exigence ne partage de preuve ici : la deduplication est
        NEUTRE, et la contre-preuve porte bien sur la ventilation seule.
        """

        profil = "test"
        denominateur = contrib.denominateur
        lignes = ()

        def par_couverture(self) -> dict[str, int]:
            compte = dict(contrib.par_couverture())
            compte["besoin_entierement_couvert"] += 1
            compte["besoin_partiellement_couvert"] -= 1
            return compte

        def rang_dans_son_groupe(self, granularite: str = "") -> dict[str, int]:
            return {}

        def exigences_partageant_une_preuve(self, granularite: str = "") -> int:
            return 0

    avant = calculer(contrib, catalogue, jeux["median"]).heures_economisees.nombre
    apres = calculer(Deplacee(), catalogue, jeux["median"]).heures_economisees.nombre  # type: ignore[arg-type]
    assert avant is not None
    assert apres is not None
    assert apres > avant


# --------------------------------------------------------------------------
# 🔴 Le controle qui garde les controles
# --------------------------------------------------------------------------


def test_TOUS_les_refus_du_contrat_sont_eprouves(refus: dict) -> None:
    """🔴 Un refus ajoute au contrat et oublie dans les tests laisserait le
    contrat MENTIR sur ce qui est verifie.

    ⚠ Le controle lit les noms de fonctions de CE module : chaque
    `REFUS-…` doit avoir son `test_REFUS_…`.
    """
    source = Path(__file__).read_text(encoding="utf-8")
    manquants = [
        identifiant
        for identifiant in refus
        if f"def test_{identifiant.replace('-', '_')}(" not in source
    ]
    assert not manquants, (
        f"refus declares au contrat et non eprouves : {manquants}. Un contrat "
        "qui declare un refus que rien ne verifie est une intention."
    )
    assert len(refus) == 14, (
        "le nombre de refus a change : ajouter l epreuve correspondante"
    )


def test_REFUS_SIMULE_PRESENTE_COMME_EXPERIMENTAL(materiel, refus: dict) -> None:
    """🔴 Le refus propre a la mise en simulation parametrique.

    Un chiffre sorti d un modele a l air d une mesure quand rien ne le
    distingue -- et il a l air d autant plus solide que le modele est soigne.
    ⚠ Le danger n est pas le modele : c est la PRESENTATION du modele.

    Trois proprietes sont verifiees ensemble :

    1. l etat `simule` **remonte** jusqu a la tete quand un parametre simule
       change la valeur ;
    2. la **ventilation** attribue les heures a `simule`, pas a un etat plus
       fort ;
    3. la **part mesuree** de la charge utile reste a zero.
    """
    contrib, catalogue, jeux = materiel
    assert "REFUS-SIMULE-PRESENTE-COMME-EXPERIMENTAL" in refus

    resultat = calculer(contrib, catalogue, jeux["median"])
    # 1. La tete porte `simule` : la deduplication est un choix de MODELE.
    assert resultat.heures_economisees.etat == "simule"
    # 2. La ventilation l attribue aussi -- sans quoi la tete dirait `simule` et
    #    le detail dirait autre chose, et le detail est plus credible.
    assert "simule" in resultat.heures_evitees_par_etat
    assert resultat.heures_evitees_par_etat["simule"] > 0
    # 3. Et rien ne se declare mesure.
    assert "mesure" not in resultat.heures_evitees_par_etat

    # 🟢 L element neutre : sans deduplication active, plus rien n est `simule`.
    neutre = calculer(
        contrib,
        catalogue,
        _jeu_modifie(jeux["median"], "part_incrementale_sur_preuve_partagee", 1.0),
    )
    assert neutre.heures_economisees.etat == "estime"
    assert "simule" not in neutre.heures_evitees_par_etat


def test_REFUS_DOUBLE_COMPTAGE_DE_PREUVE(materiel, refus: dict) -> None:
    """🔴 Mesure : `CAP-MES-ABSENCE-PAR-SIGNAL` sert SEPT exigences.

    Son gain etait compte sept fois. La correction est un facteur incremental
    DECLARE, et ses deux bornes doivent etre atteignables -- sans quoi le
    mecanisme serait du vocabulaire decoratif.

    ⚠ Et mon premier modele etait faux : compter par capacite mobilisee rendait
    38 unites contre 26, une decomposition PLUS FINE qui aurait augmente la
    charge au lieu de dedupliquer l economie.
    """
    contrib, catalogue, jeux = materiel
    assert "REFUS-DOUBLE-COMPTAGE-DE-PREUVE" in refus

    # 🔴 La granularite retenue trouve du partage reel.
    # 🔴 11 -> 14 le 2026-12-06 : AIA-ART16-K et AIA-ART21-1 rejoignent le
    # groupe de preuve deja partage (CAP-EVIDENCE-ASSEMBLAGE-DE-DOSSIER,
    # meme mecanisme que l art.13).
    assert contrib.exigences_partageant_une_preuve("par_intersection_de_preuve") == 14
    # ⚠ Et l egalite EXACTE des ensembles n en trouve presque aucun.
    # 🔴 1 -> 3 le 2026-12-06 : AIA-ART13/16-K/21-1 partagent la MEME
    # signature exacte ({CAP-EVIDENCE-ASSEMBLAGE-DE-DOSSIER} seule).
    assert contrib.exigences_partageant_une_preuve("par_signature_de_preuve") == 3

    # Les deux bornes sont ATTEIGNABLES, et elles diffèrent.
    hautes = calculer(
        contrib,
        catalogue,
        _jeu_modifie(jeux["median"], "part_incrementale_sur_preuve_partagee", 1.0),
    ).heures_economisees.nombre
    basses = calculer(
        contrib,
        catalogue,
        _jeu_modifie(jeux["median"], "part_incrementale_sur_preuve_partagee", 0.0),
    ).heures_economisees.nombre
    assert hautes is not None
    assert basses is not None
    assert basses < hautes, (
        "dedupliquer doit REDUIRE l economie annoncee : le gain d une preuve "
        "partagee ne se compte qu une fois"
    )
    # 🔴 Le defaut corrige : `nombre or 1.0` traitait 0.0 comme FAUX, et la
    # borne la plus PRUDENTE rendait exactement la plus GENEREUSE.
    assert basses != hautes

    # Une part hors de [0, 1] est refusee.
    for hors_bornes in (1.5, -0.1):
        with pytest.raises(EconomieRefusee, match="hors de"):
            calculer(
                contrib,
                catalogue,
                _jeu_modifie(
                    jeux["median"],
                    "part_incrementale_sur_preuve_partagee",
                    hors_bornes,
                ),
            )

    # Une granularite NON DISJOINTE est refusee pour imputer.
    with pytest.raises(EconomieRefusee, match="DISJOINTES"):
        calculer(
            contrib,
            catalogue,
            _jeu_modifie(
                jeux["median"], "granularite_de_preuve", "par_capacite_mobilisee"
            ),
        )


def test_AUCUN_refus_de_la_v1_ne_se_perd_sans_trace() -> None:
    """🔴 Un refus retiré est une promesse retirée, et elle se déclare.

    La v2 portait une table de migration pour les ÉTATS et aucune pour les
    refus — et `REFUS-ETAT-MESURE-SANS-MESURE` avait disparu par son nom. Il
    avait été GÉNÉRALISÉ en `REFUS-ETAT-SURCLASSE`, pas abandonné, mais rien
    dans l'artefact ne le disait.

    ⚠ Un refus pouvait donc s'évaporer entre deux versions sans laisser de
    trace : exactement le genre d'absence qui ressemble à un succès.
    """
    v1 = json.loads(
        (RACINE / "contrat-valorisation" / "neomundi.valorisation-1.contrat.json")
        .read_text(encoding="utf-8")
    )
    v2 = json.loads(
        (RACINE / "contrat-valorisation" / "neomundi.valorisation-2.contrat.json")
        .read_text(encoding="utf-8")
    )
    actifs = {r["id"] for r in v2["refus_obligatoires"]}
    migration = v2["migration_des_refus_depuis_la_v1"]
    table = migration["table"]

    perdus = [
        r["id"]
        for r in v1["refus_obligatoires"]
        if r["id"] not in actifs and r["id"] not in table
    ]
    assert not perdus, f"refus v1 perdus sans trace : {perdus}"

    # 🔴 Un refus « généralisé » doit pointer vers un refus RÉELLEMENT actif —
    # sinon la table serait une trace qui ne mène nulle part.
    for ancien, bloc in table.items():
        assert bloc["devient"] in actifs, f"{ancien} pointe vers un refus absent"
        assert bloc["nature"] == "generalise"
        assert len(bloc["pourquoi"]) > 80, f"{ancien} : la raison est trop courte"

    assert "REFUS-ETAT-MESURE-SANS-MESURE" in table
    assert table["REFUS-ETAT-MESURE-SANS-MESURE"]["devient"] == "REFUS-ETAT-SURCLASSE"
    # ⚠ Et la table dit POURQUOI elle existe, pas seulement ce qu'elle contient.
    assert "ressemble a un succes" in migration["pourquoi"]
    assert "une promesse retiree" in migration["regle"]


def test_les_refus_AJOUTES_en_v2_sont_declares_comme_tels() -> None:
    """⚠ Trois refus naissent en v2 ; chacun dit ce qu'il garde."""
    v2 = json.loads(
        (RACINE / "contrat-valorisation" / "neomundi.valorisation-2.contrat.json")
        .read_text(encoding="utf-8")
    )
    v1 = json.loads(
        (RACINE / "contrat-valorisation" / "neomundi.valorisation-1.contrat.json")
        .read_text(encoding="utf-8")
    )
    anciens = {r["id"] for r in v1["refus_obligatoires"]}
    nouveaux = {
        r["id"] for r in v2["refus_obligatoires"] if r["id"] not in anciens
    }
    declares = v2["migration_des_refus_depuis_la_v1"]["ajoutes_en_v2"]
    assert nouveaux == set(declares), (nouveaux, set(declares))
    assert len(nouveaux) == 3
    # 🔴 Le refus central de ce lot.
    assert "presentation du modele" in declares[
        "REFUS-SIMULE-PRESENTE-COMME-EXPERIMENTAL"
    ]
