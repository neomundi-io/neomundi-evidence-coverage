"""Les controles de la charge utile du simulateur.

🔴 La propriete centrale : **aucun total ne circule sans sa ventilation**, et
aucune affirmation de conformite ne peut sortir.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pytest

from neomundi_coverage.applicabilite import charger as charger_exigences
from neomundi_coverage.applicabilite import perimetre
from neomundi_coverage.contribution import contribution
from neomundi_coverage.correspondances import charger as charger_rapprochement
from neomundi_coverage.economie import calculer, charger_catalogue, charger_jeux
from neomundi_coverage.registre_capacites import charger as charger_registre
from neomundi_coverage.simulateur import (
    CHAMPS_DE_DENEGATION,
    MOTS_INTERDITS,
    ChargeUtile,
    ChargeUtileRefusee,
    charge_utile,
)

RACINE = Path(__file__).resolve().parents[1]
CORPUS = RACINE / "corpus" / "eu-ai-act" / "2026-07-27"
V1 = RACINE / "correspondances" / "eu-ai-act" / "2026-07-27" / "v1"


def _pour(role: str, categorie: str, jour: date) -> ChargeUtile:
    registre = charger_registre()
    exigences = charger_exigences(CORPUS)
    rapprochement = charger_rapprochement(V1, CORPUS, registre)
    contrib = contribution(
        perimetre(exigences, exigences.profil(role, categorie, jour)),
        rapprochement,
    )
    catalogue = charger_catalogue(RACINE / "economie" / "taches" / "2026-12-01")
    jeux = charger_jeux(RACINE / "economie" / "hypotheses" / "2026-12-01")
    return charge_utile(calculer(contrib, catalogue, jeux["median"]), contrib)


@pytest.fixture(scope="module")
def payload() -> dict:
    return _pour("provider", "annex_iii_high_risk", date(2028, 1, 1)).contenu


def test_la_charge_utile_s_assemble_et_porte_sa_provenance(payload: dict) -> None:
    assert payload["schema_version"] == 1
    provenance = payload["provenance"]
    assert provenance["corpus"] == "eu-ai-act"
    assert provenance["jeu_d_hypotheses"] == "median"
    # 🔴 La regle de methode voyage avec le chiffre : sans elle, il n est pas
    # rejouable.
    assert provenance["regle_residuel_par_dossier"] == "pondere_par_couverture"


def test_AUCUN_total_ne_circule_sans_sa_VENTILATION(payload: dict) -> None:
    """🔴 LA propriete du simulateur."""
    economies = payload["economies"]
    assert "heures_evitees" in economies
    assert "par_etat" in economies
    assert "etat_de_tete" in economies
    somme = sum(economies["par_etat"].values())
    assert somme == pytest.approx(economies["heures_evitees"]["valeur"], abs=0.05)
    # Et le temps, des deux cotes, porte aussi sa ventilation.
    assert payload["temps"]["par_etat_sans_neomundi"]
    assert payload["temps"]["par_etat_residuel"]


def test_la_PART_MESUREE_est_rendue_et_vaut_ZERO_aujourd_hui(payload: dict) -> None:
    """🔴 « Combien de votre chiffre repose sur une mesure ? » -- zero.

    ⚠ Ce champ existe pour que la question n ait pas besoin d etre posee. Le
    jour ou C06 mesurera, il montera de lui-meme.
    """
    assert payload["economies"]["part_mesuree"] == 0.0
    # 🔴 `simule` et non `estime` : la deduplication de preuve est un choix de
    # MODELE, elle reduit l economie de 53 %, et son etat remonte jusqu a la
    # tete. ⚠ C est exactement ce que le refus
    # `REFUS-SIMULE-PRESENTE-COMME-EXPERIMENTAL` exige de rendre visible.
    assert payload["economies"]["etat_de_tete"] == "simule"


def test_les_QUATRE_couvertures_ne_sont_jamais_SOMMEES(payload: dict) -> None:
    couverture = payload["couverture"]
    assert couverture["entierement_couvertes"] == 0
    # 🔴 12 -> 15 le 2026-12-06 : les 10 derniers articles candidats, dont 2
    # contribuent (partially_documented : AIA-ART16-K, AIA-ART21-1).
    assert couverture["partiellement_couvertes"] == 15
    # 🔴 Aucun champ ne porte un « taux de couverture ».
    assert not any("taux" in k for k in couverture)
    assert not any("pourcentage" in k for k in couverture)
    # 🟢 Mais ce qui RESTE a la charge du client est dit, lui.
    # 🔴 14 -> 20 le 2026-12-06 : les 10 derniers articles candidats, dont 8
    # restent integralement a la charge du client (non_couvert ou hors
    # portee technique).
    assert couverture["ce_qui_reste_a_la_charge_du_client"] == 20


def test_les_sorties_NON_CALCULABLES_sont_listees_AVEC_leur_raison(
    payload: dict,
) -> None:
    sorties = {x["sortie"] for x in payload["non_calculable"]}
    assert sorties == {
        "prix_neomundi",
        "economies_nettes",
        "retour_sur_investissement",
    }
    assert all(x["pourquoi"] for x in payload["non_calculable"])


def test_un_perimetre_VIDE_dit_que_le_texte_ne_s_applique_PAS_ENCORE() -> None:
    """🔴 Ce n est pas un resultat defavorable, c est une autre information.

    Annoncer « zero euro d economie » a un fournisseur dont les obligations
    arrivent en 2027 serait faux de SENS, pas seulement de chiffre.
    """
    payload = _pour("provider", "annex_iii_high_risk", date(2026, 12, 1)).contenu
    assert payload["profil"]["exigences_applicables"] == 0
    assert "perimetre_vide" in payload
    assert "ne s applique" in payload["perimetre_vide"]
    assert payload["economies"]["heures_evitees"]["valeur"] == 0


def test_un_chiffre_hors_calibrage_ne_circule_PAS_sans_son_alerte() -> None:
    """⚠ Il surevalue, et dans le sens qui flatte NeoMundi."""
    payload = _pour("gpai_provider", "gpai", date(2026, 12, 1)).contenu
    assert payload["alertes"]
    assert "avertissement_de_calibrage" in payload["economies"]
    assert "surevalue" in payload["economies"]["avertissement_de_calibrage"]


def test_la_charge_utile_n_AFFIRME_aucune_conformite(payload: dict) -> None:
    """🔴 Et elle le DIT explicitement, ce qui est l inverse de l affirmer."""
    denegations = " ".join(payload["ce_qu_elle_ne_montre_PAS"])
    assert "AUCUNE conformite" in denegations
    assert "juridiquement validee" in denegations
    # Une affirmation de conformite est REFUSEE a la construction.
    with pytest.raises(ChargeUtileRefusee, match="AFFIRME"):
        ChargeUtile(contenu={"resultat": "le systeme est conforme"})


def test_le_garde_fou_n_accuse_PAS_une_DENEGATION(payload: dict) -> None:
    """🔴 Le defaut que ce controle ferme -- la quatrieme fois dans ce chantier.

    Le garde-fou cherchait le MOT « conformite » et le trouvait dans ma propre
    phrase « AUCUNE conformite reglementaire ». Supprimer la phrase aurait rendu
    la charge utile PIRE : elle aurait cesse de dire qu elle n etablit aucune
    conformite. La propriete est « aucune AFFIRMATION », et une denegation n en
    est pas une.
    """
    texte = json.dumps(payload, ensure_ascii=False).lower()
    # Le mot EST present -- dans une denegation -- et la charge utile se
    # construit quand meme.
    assert "conformite" in texte
    assert "ce_qu_elle_ne_montre_PAS" in CHAMPS_DE_DENEGATION
    # Mais place dans un champ d AFFIRMATION, il est refuse.
    with pytest.raises(ChargeUtileRefusee):
        ChargeUtile(contenu={"profil": {"libelle": "conformite etablie"}})


def test_un_niveau_de_la_COUCHE_3_est_refuse_MEME_dans_une_denegation(
    payload: dict,
) -> None:
    """⚠ Ce sont des identifiants techniques : aucune raison legitime de les
    ecrire ici, meme pour les nier."""
    from neomundi_coverage.contrat_l3 import charger as charger_contrat

    niveaux = charger_contrat().niveaux
    texte = json.dumps(payload, ensure_ascii=False)
    for niveau in niveaux:
        assert niveau not in texte
    with pytest.raises(ChargeUtileRefusee, match="couche"):
        ChargeUtile(contenu={"limites": [f"ce n est pas {niveaux[0]}"]})


def test_les_cinq_mots_interdits_sont_tous_eprouves() -> None:
    """Un mot declare interdit et jamais eprouve n est pas interdit."""
    for mot in MOTS_INTERDITS:
        with pytest.raises(ChargeUtileRefusee):
            ChargeUtile(contenu={"profil": {"libelle": f"xx {mot} xx"}})


def test_le_module_ne_construit_AUCUNE_interface() -> None:
    """🔴 Pas de serveur, pas de route, pas de gabarit.

    ⚠ Construire l interface maintenant figerait une presentation sur des
    chiffres dont aucun n est mesure -- et une presentation est bien plus
    difficile a corriger qu un calcul.
    """
    source = (RACINE / "src" / "neomundi_coverage" / "simulateur.py").read_text(
        encoding="utf-8"
    )
    corps = "\n".join(
        x for x in source.splitlines() if not x.lstrip().startswith(("#", '"', "|"))
    )
    for piste in (
        "fastapi",
        "flask",
        "starlette",
        "uvicorn",
        "jinja",
        "@app.",
        "render_template",
        "requests",
    ):
        assert piste not in corps.lower(), f"{piste} introduit une interface"
