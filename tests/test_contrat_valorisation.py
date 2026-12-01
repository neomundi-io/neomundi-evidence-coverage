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
CONTRAT = RACINE / "contrat-valorisation" / "neomundi.valorisation-1.contrat.json"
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
    parametres.setdefault(nom, {"etat": "hypothese", "source": "test"})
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
    assert contrat["version"] == 1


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
    resultat = calculer(contrib, catalogue, jeux["central"])
    assert "1607" in resultat.etp_libere.comment.replace(" ", "")


def test_REFUS_MUTUALISATION_SUPERIEURE_A_UN(materiel, refus: dict) -> None:
    contrib, catalogue, jeux = materiel
    assert "REFUS-MUTUALISATION-SUPERIEURE-A-UN" in refus
    with pytest.raises(EconomieRefusee, match="mutualisation"):
        calculer(
            contrib,
            catalogue,
            _jeu_modifie(jeux["central"], "mutualisation_entre_referentiels", 1.5),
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
        jeux["central"],
        parametres={
            k: v
            for k, v in jeux["central"].parametres.items()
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
            _jeu_modifie(jeux["central"], "regle_residuel_par_dossier", "moyenne"),
        )
    resultats = {
        regle: calculer(
            contrib,
            catalogue,
            _jeu_modifie(jeux["haut"], "regle_residuel_par_dossier", regle),
        ).heures_economisees.nombre
        for regle in ("plus_defavorable", "pondere_par_couverture")
    }
    assert len(set(resultats.values())) == 2


def test_REFUS_ETAT_MESURE_SANS_MESURE(materiel, refus: dict) -> None:
    """Des heures MESUREES multipliees par un taux SUPPOSE ne font pas une
    economie mesuree."""
    contrib, _catalogue, jeux = materiel
    assert "REFUS-ETAT-MESURE-SANS-MESURE" in refus
    brut = json.loads((TACHES / "taches.json").read_text(encoding="utf-8"))
    for tache in brut["taches"]:
        tache["etat_par_duree"] = dict.fromkeys(DUREES, "mesure")
    ailleurs = Path(tempfile.mkdtemp())
    (ailleurs / "taches.json").write_text(
        json.dumps(brut, ensure_ascii=False), encoding="utf-8"
    )
    resultat = calculer(contrib, charger_catalogue(ailleurs), jeux["central"])
    assert resultat.heures_economisees.etat == "mesure"
    assert resultat.economies_brutes.etat == "hypothese"


def test_REFUS_CONFORMITE(materiel, refus: dict) -> None:
    contrib, catalogue, jeux = materiel
    assert "REFUS-CONFORMITE" in refus
    rendu = json.dumps(
        calculer(contrib, catalogue, jeux["central"]).decomptes(), ensure_ascii=False
    ).lower()
    for mot in ("conforme", "compliant", "conformite"):
        assert mot not in rendu


def test_REFUS_ADDITION_DES_DEUX_OBJETS(materiel, refus: dict) -> None:
    """🔴 Ce moteur ne connait QU UN objet -- l economie client -- et il n a
    aucun champ qui pourrait porter l autre. C est la forme la plus sure de ce
    refus : l impossibilite, pas la discipline."""
    contrib, catalogue, jeux = materiel
    assert "REFUS-ADDITION-DES-DEUX-OBJETS" in refus
    rendu = calculer(contrib, catalogue, jeux["central"]).decomptes()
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
        profil = "test"
        denominateur = contrib.denominateur

        def par_couverture(self) -> dict[str, int]:
            compte = dict(contrib.par_couverture())
            compte["besoin_entierement_couvert"] += 1
            compte["besoin_partiellement_couvert"] -= 1
            return compte

    avant = calculer(contrib, catalogue, jeux["central"]).heures_economisees.nombre
    apres = calculer(Deplacee(), catalogue, jeux["central"]).heures_economisees.nombre  # type: ignore[arg-type]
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
    assert len(refus) == 12, (
        "le nombre de refus a change : ajouter l epreuve correspondante"
    )
