"""Les controles du moteur economique -- C05.

🔴 Chaque controle mesure une **propriete**, jamais une formule. Un garde-fou
qui exige une formule casse a la premiere reecriture legitime et finit desarme
-- trois des miens ont crie a tort ce jour-la pour cette raison exacte.

## Les cinq proprietes que ce module tient

1. **aucune heure ne derive d un pourcentage** -- la contre-preuve est qu un
   perimetre a effectif egal mais ventilation differente rend des heures
   differentes ;
2. **le prix absent rend `non_calculable`**, jamais zero ni l infini ;
3. **la base ETP vient du jeu**, et la faire varier ne bouge AUCUNE heure ;
4. **l etat le plus faible de la chaine remonte** jusqu au resultat ;
5. **aucune regle de methode n est implicite** -- et aucune n est du code mort.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, replace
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
    REGLES_PAR_DOSSIER,
    UNITES,
    Catalogue,
    EconomieRefusee,
    Jeu,
    calculer,
    charger_catalogue,
    charger_jeux,
)
from neomundi_coverage.registre_capacites import charger as charger_registre

RACINE = Path(__file__).resolve().parents[1]
CORPUS = RACINE / "corpus" / "eu-ai-act" / "2026-07-27"
V1 = RACINE / "correspondances" / "eu-ai-act" / "2026-07-27" / "v1"
TACHES = RACINE / "economie" / "taches" / "2026-12-01"
HYPOTHESES = RACINE / "economie" / "hypotheses" / "2026-12-01"


@pytest.fixture(scope="module")
def catalogue() -> Catalogue:
    return charger_catalogue(TACHES)


@pytest.fixture(scope="module")
def jeux() -> dict[str, Jeu]:
    return charger_jeux(HYPOTHESES)


@pytest.fixture(scope="module")
def contrib_annex_iii():
    registre = charger_registre()
    exigences = charger_exigences(CORPUS)
    rapprochement = charger_rapprochement(V1, CORPUS, registre)
    profil = exigences.profil("provider", "annex_iii_high_risk", date(2028, 1, 1))
    return contribution(perimetre(exigences, profil), rapprochement)


@pytest.fixture(scope="module")
def contrib_perimetre_vide():
    """Un profil dont AUCUNE exigence n est applicable.

    ⚠ C etait l importateur jusqu au 2026-12-01 : il ne portait AUCUNE
    exigence. Il en porte TROIS depuis, et il a donc cesse d etre un perimetre
    vide. Le vrai perimetre vide est maintenant un fournisseur haut risque
    AVANT la date d echeance -- un cas plus utile, parce qu il distingue
    « rien ne vous concerne » de « rien ne vous concerne ENCORE ».
    """
    registre = charger_registre()
    exigences = charger_exigences(CORPUS)
    rapprochement = charger_rapprochement(V1, CORPUS, registre)
    profil = exigences.profil(
        "provider", "annex_iii_high_risk", date(2026, 12, 1)
    )
    return contribution(perimetre(exigences, profil), rapprochement)


def _sans_facteurs(jeu: Jeu) -> Jeu:
    """Le meme jeu, facteurs de duree NEUTRALISES (1,0).

    🔴 Un controle qui porte sur l UNITE d une tache ou sur la REGLE de
    residuel ne doit pas etre perturbe par les facteurs de duree du scenario :
    sinon il ne teste plus ce que son nom dit.
    """
    sans = _jeu_modifie(jeu, "facteur_duree_de_reference", 1.0)
    return _jeu_modifie(sans, "facteur_residuel", 1.0)


def _sans_deduplication(jeu: Jeu) -> Jeu:
    """Le meme jeu, deduplication NEUTRALISEE.

    🔴 Un controle qui porte sur l etat du CATALOGUE ne doit pas etre perturbe
    par un parametre de deduplication : sinon il ne teste plus ce que son nom
    dit. ⚠ La deduplication est eprouvee pour elle-meme, dans ses propres
    controles.
    """
    return _jeu_modifie(jeu, "part_incrementale_sur_preuve_partagee", 1.0)


def _jeu_modifie(jeu: Jeu, nom: str, valeur: object) -> Jeu:
    parametres = {k: dict(v) for k, v in jeu.parametres.items()}
    parametres.setdefault(nom, {"etat": "estime", "source": "test"})
    parametres[nom]["valeur"] = valeur
    return replace(jeu, parametres=parametres)


@dataclass(frozen=True)
class _LigneFactice:
    """Une ligne de contribution factice -- ce dont le moteur a besoin."""

    exigence: str
    couverture_du_besoin: str


class _Ventilation:
    """Une contribution factice, pour eprouver le moteur sur un cas construit.

    ⚠ Elle n invente aucune donnee : elle sert a verifier une PROPRIETE du
    calcul sur un perimetre choisi, et aucun de ses chiffres ne sort du module
    de test.

    🔴 Elle porte desormais `lignes`, `rang_dans_son_groupe` et
    `exigences_partageant_une_preuve` : le moteur deduplique la preuve, et une
    ventilation factice qui n en saurait rien testerait un autre moteur que
    celui qui tourne.

    ⚠ Par defaut AUCUNE exigence ne partage de preuve -- la deduplication est
    donc NEUTRE, et ces cas eprouvent le calcul sans elle. Le partage s obtient
    avec `partagees=`.
    """

    def __init__(self, profil: str, partagees: int = 0, **compte: int) -> None:
        self.profil = profil
        self._compte = {
            "besoin_entierement_couvert": 0,
            "besoin_partiellement_couvert": 0,
            "besoin_non_couvert": 0,
            "besoin_hors_portee_technique": 0,
            **compte,
        }
        self.denominateur = sum(self._compte.values())
        self._partagees = partagees
        lignes: list[_LigneFactice] = []
        numero = 0
        for couverture, combien in self._compte.items():
            for _ in range(combien):
                numero += 1
                lignes.append(_LigneFactice(f"FAUX-{numero:03d}", couverture))
        self.lignes = tuple(lignes)

    def par_couverture(self) -> dict[str, int]:
        return dict(self._compte)

    def rang_dans_son_groupe(self, granularite: str = "") -> dict[str, int]:
        """Les `partagees` premieres exigences couvertes portent un rang > 0."""
        couvertes = [
            x.exigence
            for x in self.lignes
            if x.couverture_du_besoin
            in ("besoin_entierement_couvert", "besoin_partiellement_couvert")
        ]
        return {
            exigence: (1 if indice < self._partagees else 0)
            for indice, exigence in enumerate(couvertes)
        }

    def exigences_partageant_une_preuve(self, granularite: str = "") -> int:
        return min(self._partagees, len(self.lignes))


# --------------------------------------------------------------------------
# Propriete 1 -- aucune heure ne derive d un pourcentage de couverture
# --------------------------------------------------------------------------


def test_le_catalogue_charge_et_ses_VINGT_ET_UNE_durees_sont_des_estimations(
    catalogue: Catalogue,
) -> None:
    """🔴 Un etat PAR DUREE, et les 21 sont a `hypothese` a ce jour."""
    assert len(catalogue.taches) == 7
    assert catalogue.schema_version == 2
    assert catalogue.etat_le_plus_faible == "estime"
    # 🔴 Six clefs depuis le contrat v2 : `simule` et `declare` se sont
    # ajoutes. ⚠ Aucune duree ne les porte -- retiqueter un dire d expert en
    # valeur simulee ou en declaration de tiers fabriquerait une source.
    assert catalogue.par_etat() == {
        "simule": 0,
        "estime": 21,
        "declare": 0,
        "extrapole": 0,
        "mesure": 0,
        "valide": 0,
    }
    # Chaque tache declare les TROIS durees, meme a etat identique.
    for tache in catalogue.taches:
        assert set(tache.etats) == set(DUREES)


def test_a_EFFECTIF_EGAL_une_ventilation_differente_rend_des_heures_DIFFERENTES(
    catalogue: Catalogue, jeux: dict[str, Jeu], contrib_annex_iii
) -> None:
    """🔴 LA contre-preuve du « pourcentage converti en heures ».

    Si les heures derivaient d un taux de couverture, deux perimetres de meme
    EFFECTIF couvert rendraient les memes heures. Ici, deplacer une exigence de
    `partiellement` vers `entierement` -- a nombre total de couvertes identique
    -- doit faire BOUGER les heures, parce que le residuel n est pas le meme.
    """
    reel = contrib_annex_iii.par_couverture()
    deplacee = _Ventilation(
        "test / une-exigence-deplacee",
        besoin_entierement_couvert=reel["besoin_entierement_couvert"] + 1,
        besoin_partiellement_couvert=reel["besoin_partiellement_couvert"] - 1,
        besoin_non_couvert=reel["besoin_non_couvert"],
        besoin_hors_portee_technique=reel["besoin_hors_portee_technique"],
    )
    assert deplacee.denominateur == contrib_annex_iii.denominateur

    avant = calculer(contrib_annex_iii, catalogue, jeux["median"])
    apres = calculer(deplacee, catalogue, jeux["median"])  # type: ignore[arg-type]
    assert avant.heures_economisees.nombre is not None
    assert apres.heures_economisees.nombre is not None
    # Et dans le bon SENS : une couverture totale economise davantage.
    assert apres.heures_economisees.nombre > avant.heures_economisees.nombre


def test_un_perimetre_VIDE_ne_rend_AUCUNE_heure_economisee(
    catalogue: Catalogue, jeux: dict[str, Jeu], contrib_perimetre_vide
) -> None:
    """Zero exigence applicable -> zero heure, et pas une division par zero."""
    resultat = calculer(contrib_perimetre_vide, catalogue, jeux["median"])
    assert resultat.exigences_applicables == 0
    assert resultat.temps_sans_neomundi.nombre == 0
    assert resultat.heures_economisees.nombre == 0
    assert resultat.etp_libere.nombre == 0


def test_une_exigence_NON_COUVERTE_garde_son_temps_de_REFERENCE(
    catalogue: Catalogue, jeux: dict[str, Jeu]
) -> None:
    """Aucune economie sur ce que NeoMundi ne documente pas."""
    tout_non_couvert = _Ventilation("test / tout-non-couvert", besoin_non_couvert=10)
    resultat = calculer(tout_non_couvert, catalogue, jeux["median"])  # type: ignore[arg-type]
    assert resultat.heures_economisees.nombre == 0
    assert resultat.temps_residuel.nombre == resultat.temps_sans_neomundi.nombre
    assert resultat.temps_sans_neomundi.nombre not in (None, 0)


def test_une_tache_PAR_DOSSIER_n_est_pas_multipliee_par_le_nombre_d_exigences(
    catalogue: Catalogue, jeux: dict[str, Jeu], contrib_annex_iii
) -> None:
    """⚠ L erreur vaudrait un facteur VINGT sur trois taches sur sept."""
    resultat = calculer(
        contrib_annex_iii, catalogue, _sans_facteurs(jeux["prudent"])
    )
    assert jeux["prudent"].valeur("nombre_de_dossiers_par_an").nombre == 1
    par_tache = {d["tache"]: d for d in resultat.par_tache}
    consolidation = next(t for t in catalogue.taches if t.unite == "par_dossier")
    attendu = consolidation.reference_h * consolidation.frequence_par_an
    assert par_tache[consolidation.identifiant]["heures_de_reference"] == pytest.approx(
        attendu
    )
    # Vingt exigences applicables : si l unite etait mal honoree, la reference
    # serait vingt fois plus grande.
    # Porte de 26 a 29 le 2026-12-06 : art. 20 et 21-1/21-2 instruits.
    assert resultat.exigences_applicables == 29
    assert par_tache[consolidation.identifiant]["heures_de_reference"] < attendu * 20


def test_le_moteur_ne_consomme_AUCUN_taux_de_l_axe_1() -> None:
    """🔴 Propriete de DEPENDANCE : l axe 1 ne doit pas entrer dans une heure.

    L exhaustivite de l analyse (17/119 articles) n a aucun rapport avec le
    temps qu une tache prend. Les melanger ferait varier l economie quand on
    analyse un article de plus -- ce qui serait absurde.
    """
    source = (RACINE / "src" / "neomundi_coverage" / "economie.py").read_text(
        encoding="utf-8"
    )
    corps = "\n".join(
        x for x in source.splitlines() if not x.lstrip().startswith(("#", '"', "|"))
    )
    assert "exhaustivite" not in corps
    assert "Axe" not in corps
    assert ".taux" not in corps


# --------------------------------------------------------------------------
# Propriete 2 -- le prix absent rend `non_calculable`
# --------------------------------------------------------------------------


def test_sans_prix_les_economies_nettes_et_le_ROI_sont_NON_CALCULABLES(
    catalogue: Catalogue, jeux: dict[str, Jeu], contrib_annex_iii
) -> None:
    """🔴 Jamais zero, jamais l infini : absent."""
    for nom, jeu in jeux.items():
        resultat = calculer(contrib_annex_iii, catalogue, jeu)
        assert jeu.valeur("prix_neomundi_annuel_eur").nombre is None, nom
        assert resultat.prix_neomundi.nombre is None, nom
        assert resultat.economies_nettes.nombre is None, nom
        assert resultat.roi.nombre is None, nom
        assert resultat.decomptes()["9_roi"]["etat"] == "non_calculable", nom
        # Mais les sorties 1 a 7 RESTENT utilisables : le simulateur fonctionne
        # sans le prix.
        assert resultat.heures_economisees.nombre is not None, nom
        assert resultat.economies_brutes.nombre is not None, nom


def test_avec_un_prix_le_ROI_se_calcule_et_peut_etre_NEGATIF(
    catalogue: Catalogue, jeux: dict[str, Jeu], contrib_annex_iii
) -> None:
    """Un prix fourni doit pouvoir rendre un ROI DEFAVORABLE.

    ⚠ Un moteur qui ne sait rendre qu un ROI positif est un argumentaire, pas
    un calcul.
    """
    cher = _jeu_modifie(jeux["prudent"], "prix_neomundi_annuel_eur", 500_000.0)
    resultat = calculer(contrib_annex_iii, catalogue, cher)
    assert resultat.economies_nettes.nombre is not None
    assert resultat.economies_nettes.nombre < 0
    assert resultat.roi.nombre is not None
    assert resultat.roi.nombre < 0


def test_un_cout_incremental_NUL_ne_rend_pas_un_ROI_infini(
    catalogue: Catalogue, jeux: dict[str, Jeu], contrib_annex_iii
) -> None:
    gratuit = _jeu_modifie(jeux["prudent"], "prix_neomundi_annuel_eur", 0.0)
    gratuit = _jeu_modifie(gratuit, "cout_exploitation_annuel_eur", 0.0)
    resultat = calculer(contrib_annex_iii, catalogue, gratuit)
    assert resultat.roi.nombre is None
    assert "non defini" in resultat.roi.comment


def test_le_cout_d_integration_de_PREMIERE_ANNEE_n_est_pas_mele_a_l_annuel(
    catalogue: Catalogue, jeux: dict[str, Jeu], contrib_annex_iii
) -> None:
    """⚠ Melanger un cout unique a un calcul recurrent fausserait les deux."""
    resultat = calculer(
        contrib_annex_iii,
        catalogue,
        _jeu_modifie(jeux["prudent"], "prix_neomundi_annuel_eur", 10_000.0),
    )
    exploitation = jeux["prudent"].valeur("cout_exploitation_annuel_eur").nombre
    assert exploitation
    attendu = (resultat.economies_brutes.nombre or 0) - 10_000.0 - exploitation
    assert resultat.economies_nettes.nombre == pytest.approx(attendu)
    # Et l absence est DITE, pas tue.
    assert any("integration" in x for x in resultat.limites)


# --------------------------------------------------------------------------
# Propriete 3 -- la base ETP vient du jeu, et ne bouge aucune heure
# --------------------------------------------------------------------------


def test_changer_la_base_ETP_bouge_l_ETP_et_AUCUNE_heure(
    catalogue: Catalogue, jeux: dict[str, Jeu], contrib_annex_iii
) -> None:
    """🔴 1 607, 1 820, 2 080 : trois resultats pour les MEMES heures."""
    resultats = {
        base: calculer(
            contrib_annex_iii,
            catalogue,
            _jeu_modifie(jeux["median"], "base_etp_heures_par_an", base),
        )
        for base in (1607, 1820, 2080)
    }
    heures = {r.heures_economisees.nombre for r in resultats.values()}
    etp = {r.etp_libere.nombre for r in resultats.values()}
    assert len(heures) == 1, "une base ETP ne doit faire bouger AUCUNE heure"
    assert len(etp) == 3, "trois bases doivent rendre trois ETP distincts"
    # Et le resultat CITE la base employee, pour qu il ne se lise pas seul.
    assert "1607" in resultats[1607].etp_libere.comment.replace(" ", "")


def test_les_trois_jeux_portent_la_MEME_base_ETP(jeux: dict[str, Jeu]) -> None:
    """⚠ Faire varier la base entre scenarios serait trompeur."""
    bases = {j.valeur("base_etp_heures_par_an").nombre for j in jeux.values()}
    assert bases == {1607.0}


def test_le_moteur_ne_comble_AUCUN_parametre_absent(
    catalogue: Catalogue, jeux: dict[str, Jeu], contrib_annex_iii
) -> None:
    """Un defaut raisonnable finit par etre lu comme une mesure."""
    ampute = replace(
        jeux["median"],
        parametres={
            k: v
            for k, v in jeux["median"].parametres.items()
            if k != "taux_horaire_charge_eur"
        },
    )
    with pytest.raises(EconomieRefusee, match="ne porte pas le parametre"):
        calculer(contrib_annex_iii, catalogue, ampute)


# --------------------------------------------------------------------------
# Propriete 4 -- l etat le plus faible remonte
# --------------------------------------------------------------------------


def test_AUCUNE_sortie_ne_se_declare_MESUREE(
    catalogue: Catalogue, jeux: dict[str, Jeu], contrib_annex_iii
) -> None:
    """🔴 Vingt-et-une durees et vingt-quatre parametres, zero mesure."""
    for jeu in jeux.values():
        rendu = calculer(contrib_annex_iii, catalogue, jeu).decomptes()
        etats = {
            v["etat"] for v in rendu.values() if isinstance(v, dict) and "etat" in v
        }
        assert etats <= {"simule", "estime", "non_calculable"}, etats
        # 🔴 `simule` EST attendu : la deduplication de preuve est un
        # choix de MODELE, elle change la valeur de 53 %, et son etat
        # doit donc remonter. ⚠ Ce qui reste interdit, c est `mesure`.
        assert "mesure" not in etats


def test_un_seul_parametre_ESTIME_suffit_a_rendre_tout_le_resultat_ESTIME(
    catalogue: Catalogue, jeux: dict[str, Jeu], contrib_annex_iii
) -> None:
    """Le minimum de la chaine, pas le maximum ni une moyenne."""
    optimiste = jeux["median"]
    for nom in ("taux_horaire_charge_eur", "base_etp_heures_par_an"):
        parametres = {k: dict(v) for k, v in optimiste.parametres.items()}
        parametres[nom]["etat"] = "valide"
        optimiste = replace(optimiste, parametres=parametres)
    resultat = calculer(
        contrib_annex_iii, catalogue, _sans_deduplication(optimiste)
    )
    # Les DUREES restent des hypotheses : le resultat ne peut pas etre valide.
    assert catalogue.etat_le_plus_faible == "estime"
    assert resultat.heures_economisees.etat == "estime"
    assert resultat.economies_brutes.etat == "estime"


def test_les_etats_sont_ordonnes_du_plus_FAIBLE_au_plus_FORT() -> None:
    """⚠ L ordre n est pas decoratif : le moteur prend le minimum DESSUS."""
    assert ETATS.index("estime") < ETATS.index("extrapole")
    assert ETATS.index("extrapole") < ETATS.index("mesure")
    assert ETATS.index("mesure") < ETATS.index("valide")


# --------------------------------------------------------------------------
# Propriete 5 -- aucune regle implicite, et aucune regle morte
# --------------------------------------------------------------------------


def test_une_regle_par_dossier_INCONNUE_ou_ABSENTE_est_REFUSEE(
    catalogue: Catalogue, jeux: dict[str, Jeu], contrib_annex_iii
) -> None:
    for valeur in ("moyenne", "", None):
        with pytest.raises(EconomieRefusee, match="regle par dossier"):
            calculer(
                contrib_annex_iii,
                catalogue,
                _jeu_modifie(jeux["median"], "regle_residuel_par_dossier", valeur),
            )


def test_la_regle_PLUS_DEFAVORABLE_rend_ZERO_sur_les_taches_par_dossier(
    catalogue: Catalogue, jeux: dict[str, Jeu], contrib_annex_iii
) -> None:
    """🔴 Le defaut que ce module a PORTE, inscrit comme controle.

    Sous `plus_defavorable`, les trois taches par dossier rendent exactement
    zero des qu une seule exigence n est pas couverte -- donc sur tout perimetre
    reel. Ce controle existe pour que la regle ne redevienne jamais implicite :
    si quelqu un la remet en dur, il verra ici ce qu elle coute.
    """
    defavorable = calculer(
        contrib_annex_iii,
        catalogue,
        _jeu_modifie(
            _sans_facteurs(jeux["optimiste"]),
            "regle_residuel_par_dossier",
            "plus_defavorable",
        ),
    )
    par_dossier = [d for d in defavorable.par_tache if d["unite"] == "par_dossier"]
    assert len(par_dossier) == 3
    assert all(d["heures_evitees"] == 0 for d in par_dossier)
    assert sum(d["heures_de_reference"] for d in par_dossier) == 288.0


def test_les_deux_regles_rendent_des_resultats_DIFFERENTS(
    catalogue: Catalogue, jeux: dict[str, Jeu], contrib_annex_iii
) -> None:
    """Aucune des deux n est du code mort, et l ecart est MESURE."""
    resultats = {
        regle: calculer(
            contrib_annex_iii,
            catalogue,
            _jeu_modifie(
                _sans_facteurs(jeux["optimiste"]), "regle_residuel_par_dossier", regle
            ),
        ).heures_economisees.nombre
        for regle in REGLES_PAR_DOSSIER
    }
    # ⚠ Mesure sous deduplication ACTIVE (granularite
    # `par_intersection_de_preuve`, part 0,25) : les taches par dossier ne sont
    # pas touchees par la deduplication, mais les taches par exigence le sont,
    # et le total change donc des deux cotes.
    # Porte le 2026-12-06 (art. 20, 21-1, 21-2 instruits) : valeur mesuree,
    # pas devinee -- recalculee par le meme moteur sur le corpus a jour.
    assert resultats["plus_defavorable"] == 50.0
    assert resultats["pondere_par_couverture"] == 139.66
    assert set(REGLES_PAR_DOSSIER) == {"plus_defavorable", "pondere_par_couverture"}


def test_la_regle_appliquee_est_CITEE_dans_le_resultat(
    catalogue: Catalogue, jeux: dict[str, Jeu], contrib_annex_iii
) -> None:
    rendu = calculer(contrib_annex_iii, catalogue, jeux["median"]).decomptes()
    assert rendu["regle_residuel_par_dossier"] == "pondere_par_couverture"
    assert rendu["jeu_d_hypotheses"] == "median"


def test_les_trois_jeux_portent_la_MEME_regle_par_dossier(jeux: dict[str, Jeu]) -> None:
    """⚠ Faire varier une METHODE entre scenarios melangerait deux choses."""
    regles = {
        str(j.parametres["regle_residuel_par_dossier"]["valeur"]) for j in jeux.values()
    }
    assert len(regles) == 1


def test_la_ponderation_n_est_pas_une_MOYENNE_DES_SEULES_COUVERTES(
    catalogue: Catalogue, jeux: dict[str, Jeu]
) -> None:
    """🔴 Le denominateur est le perimetre APPLICABLE, pas les couvertes.

    Si la ponderation divisait par le nombre de couvertes, ajouter des exigences
    NON couvertes ne changerait rien -- et le dossier paraitrait aussi
    economique avec dix exigences non couvertes qu avec zero.
    """
    sans = _Ventilation("test / sans-non-couvertes", besoin_entierement_couvert=10)
    avec = _Ventilation(
        "test / avec-non-couvertes",
        besoin_entierement_couvert=10,
        besoin_non_couvert=10,
    )
    gains = []
    for ventilation in (sans, avec):
        resultat = calculer(ventilation, catalogue, jeux["median"])  # type: ignore[arg-type]
        gains.append(
            sum(
                d["heures_evitees"]
                for d in resultat.par_tache
                if d["unite"] == "par_dossier"
            )
        )
    assert gains[1] < gains[0]


# --------------------------------------------------------------------------
# Ce que le chargeur refuse
# --------------------------------------------------------------------------


def _catalogue_altere(tmp_path: Path, **patch: object) -> Path:
    brut = json.loads((TACHES / "taches.json").read_text(encoding="utf-8"))
    if "etat_par_duree" in patch:
        brut["taches"][0].pop("etat_par_duree", None)
    brut["taches"][0].update(patch)
    (tmp_path / "taches.json").write_text(
        json.dumps(brut, ensure_ascii=False), encoding="utf-8"
    )
    return tmp_path


def test_un_residuel_SUPERIEUR_a_la_reference_est_REFUSE(tmp_path: Path) -> None:
    """Il rendrait une economie NEGATIVE, lue comme un gain de signe oppose."""
    altere = _catalogue_altere(tmp_path, temps_residuel_couverture_partielle_h=99.0)
    with pytest.raises(EconomieRefusee, match="economie negative"):
        charger_catalogue(altere)


def test_un_residuel_PARTIEL_inferieur_au_TOTAL_est_REFUSE(tmp_path: Path) -> None:
    """Une couverture partielle ne peut pas economiser plus qu une totale."""
    altere = _catalogue_altere(
        tmp_path,
        temps_residuel_couverture_totale_h=2.0,
        temps_residuel_couverture_partielle_h=0.5,
    )
    with pytest.raises(EconomieRefusee, match="partielle ne peut pas"):
        charger_catalogue(altere)


def test_une_UNITE_hors_du_domaine_ferme_est_REFUSEE(tmp_path: Path) -> None:
    altere = _catalogue_altere(tmp_path, unite="par_article")
    with pytest.raises(EconomieRefusee, match="hors du domaine ferme"):
        charger_catalogue(altere)
    assert UNITES == ("par_exigence", "par_dossier")


def test_un_ETAT_de_duree_hors_du_domaine_ferme_est_REFUSE(tmp_path: Path) -> None:
    altere = _catalogue_altere(
        tmp_path,
        etat_par_duree={
            "reference": "chronometre",
            "residuel_total": "estime",
            "residuel_partiel": "estime",
        },
    )
    with pytest.raises(EconomieRefusee, match="hors du domaine ferme"):
        charger_catalogue(altere)


def test_une_cle_du_SCHEMA_1_restee_dans_un_fichier_schema_2_est_REFUSEE(
    tmp_path: Path,
) -> None:
    """🔴 Elle serait IGNOREE en silence -- elle declarerait un etat que
    personne ne lit, comme un drapeau accepte et non branche."""
    altere = _catalogue_altere(tmp_path, etat_des_durees="mesure")
    with pytest.raises(EconomieRefusee, match="IGNOREE en silence"):
        charger_catalogue(altere)


def test_une_DUREE_manquante_dans_etat_par_duree_est_REFUSEE(
    tmp_path: Path,
) -> None:
    altere = _catalogue_altere(
        tmp_path, etat_par_duree={"reference": "mesure"}
    )
    with pytest.raises(EconomieRefusee, match="ne porte pas"):
        charger_catalogue(altere)


def test_une_DUREE_INCONNUE_dans_etat_par_duree_est_REFUSEE(
    tmp_path: Path,
) -> None:
    altere = _catalogue_altere(
        tmp_path,
        etat_par_duree={
            "reference": "mesure",
            "residuel_total": "mesure",
            "residuel_partiel": "mesure",
            "residuel_inexistant": "valide",
        },
    )
    with pytest.raises(EconomieRefusee, match="hors du domaine ferme"):
        charger_catalogue(altere)


def test_une_MUTUALISATION_au_dela_de_1_est_REFUSEE(
    catalogue: Catalogue, jeux: dict[str, Jeu], contrib_annex_iii
) -> None:
    """🔴 Elle ferait compter DEUX FOIS la meme tache entre deux produits."""
    for valeur in (1.5, 2.0, 0.0, -1.0):
        with pytest.raises(EconomieRefusee, match="mutualisation"):
            calculer(
                contrib_annex_iii,
                catalogue,
                _jeu_modifie(
                    jeux["median"], "mutualisation_entre_referentiels", valeur
                ),
            )


def test_un_nombre_de_dossiers_NUL_est_REFUSE(
    catalogue: Catalogue, jeux: dict[str, Jeu], contrib_annex_iii
) -> None:
    with pytest.raises(EconomieRefusee, match="dossiers"):
        calculer(
            contrib_annex_iii,
            catalogue,
            _jeu_modifie(jeux["median"], "nombre_de_dossiers_par_an", 0),
        )


def test_une_tache_en_DOUBLE_est_REFUSEE(tmp_path: Path) -> None:
    brut = json.loads((TACHES / "taches.json").read_text(encoding="utf-8"))
    brut["taches"].append(dict(brut["taches"][0]))
    (tmp_path / "taches.json").write_text(
        json.dumps(brut, ensure_ascii=False), encoding="utf-8"
    )
    with pytest.raises(EconomieRefusee, match="en double"):
        charger_catalogue(tmp_path)


# --------------------------------------------------------------------------
# Le vocabulaire : aucune sortie ne parle de conformite
# --------------------------------------------------------------------------


def test_le_moteur_economique_ne_porte_AUCUN_niveau_de_la_couche_3(
    catalogue: Catalogue, jeux: dict[str, Jeu], contrib_annex_iii
) -> None:
    """🔴 Une economie n est pas une conformite, et pas davantage une mesure."""
    from neomundi_coverage.contrat_l3 import charger as charger_contrat

    rendu = json.dumps(
        calculer(contrib_annex_iii, catalogue, jeux["median"]).decomptes(),
        ensure_ascii=False,
    )
    for niveau in charger_contrat().niveaux:
        assert niveau not in rendu
    for mot in ("conforme", "compliant", "conformite"):
        assert mot not in rendu.lower()


def test_la_couverture_est_VENTILEE_et_jamais_SOMMEE(
    catalogue: Catalogue, jeux: dict[str, Jeu], contrib_annex_iii
) -> None:
    rendu = calculer(contrib_annex_iii, catalogue, jeux["median"]).decomptes()
    ventilation = rendu["2_couverture_ventilee"]
    assert set(ventilation) == {
        "entierement_couvertes",
        "partiellement_couvertes",
        "non_couvertes",
        "hors_portee_technique",
    }
    # Aucune cle ne porte un total des deux contributives.
    assert not any("couvertes_total" in k for k in ventilation)
    assert ventilation["entierement_couvertes"] == 0
    # Porte de 12 a 13 le 2026-12-06 : art. 21-1 contribue.
    assert ventilation["partiellement_couvertes"] == 13


# --------------------------------------------------------------------------
# Le calibrage des taches par dossier
# --------------------------------------------------------------------------


def test_une_tache_PAR_DOSSIER_sans_calibrage_declare_est_REFUSEE(
    tmp_path: Path,
) -> None:
    """🔴 Sans le dire, une duree s applique a un perimetre vingt fois plus petit."""
    brut = json.loads((TACHES / "taches.json").read_text(encoding="utf-8"))
    for tache in brut["taches"]:
        if tache["unite"] == "par_dossier":
            tache.pop("calibre_pour_un_perimetre_de_exigences", None)
    (tmp_path / "taches.json").write_text(
        json.dumps(brut, ensure_ascii=False), encoding="utf-8"
    )
    with pytest.raises(EconomieRefusee, match="sans calibrage declare"):
        charger_catalogue(tmp_path)


def test_les_trois_taches_PAR_DOSSIER_declarent_leur_calibrage(
    catalogue: Catalogue,
) -> None:
    par_dossier = [t for t in catalogue.taches if t.unite == "par_dossier"]
    assert len(par_dossier) == 3
    assert {t.calibrage_exigences for t in par_dossier} == {20}
    # Et les taches PAR EXIGENCE n en portent aucun : elles n en ont pas besoin.
    assert all(
        t.calibrage_exigences is None
        for t in catalogue.taches
        if t.unite == "par_exigence"
    )


def test_un_perimetre_LOIN_du_calibrage_declenche_une_ALERTE(
    catalogue: Catalogue, jeux: dict[str, Jeu]
) -> None:
    """🔴 Le defaut mesure : 288 h identiques pour UNE exigence et pour VINGT.

    Un fournisseur de modele a usage general porte UNE exigence, et les durees
    par dossier ont ete estimees pour VINGT. Sans alerte, il sortait 212,5 h
    economisees -- presque autant qu un fournisseur haut risque avec vingt
    exigences, et dans le sens qui FLATTE NeoMundi.
    """
    une_seule = _Ventilation("test / une-exigence", besoin_partiellement_couvert=1)
    resultat = calculer(une_seule, catalogue, jeux["optimiste"])  # type: ignore[arg-type]
    assert len(resultat.alertes) == 3
    assert all("facteur 20.0" in x for x in resultat.alertes)
    assert all("ne doit pas etre presente" in x for x in resultat.alertes)
    # L alerte voyage dans l artefact rendu.
    assert len(resultat.decomptes()["alertes"]) == 3


def test_un_perimetre_DANS_le_calibrage_ne_declenche_AUCUNE_alerte(
    catalogue: Catalogue, jeux: dict[str, Jeu], contrib_annex_iii
) -> None:
    """⚠ Une alerte qui crie toujours finit desarmee -- j en ai desarme trois."""
    resultat = calculer(contrib_annex_iii, catalogue, jeux["optimiste"])
    # Porte de 26 a 29 le 2026-12-06 : art. 20 et 21-1/21-2 instruits.
    assert resultat.exigences_applicables == 29
    assert resultat.alertes == ()


def test_le_moteur_ne_MET_A_L_ECHELLE_aucune_duree(
    catalogue: Catalogue, jeux: dict[str, Jeu]
) -> None:
    """🔴 L alerte SIGNALE, elle ne CORRIGE pas.

    Mettre la duree a l echelle du perimetre inventerait une loi d echelle --
    une seconde hypothese cachee derriere la premiere. La reference par dossier
    doit donc rester IDENTIQUE quel que soit le perimetre.
    """
    references = []
    for effectif in (1, 5, 20):
        ventilation = _Ventilation(
            f"test / {effectif}", besoin_partiellement_couvert=effectif
        )
        resultat = calculer(ventilation, catalogue, jeux["median"])  # type: ignore[arg-type]
        references.append(
            sum(
                d["heures_de_reference"]
                for d in resultat.par_tache
                if d["unite"] == "par_dossier"
            )
        )
    assert len(set(references)) == 1, (
        "une duree par dossier mise a l echelle ne serait plus une duree par "
        "dossier -- et la loi d echelle serait inventee"
    )


# --------------------------------------------------------------------------
# La VENTILATION par etat -- ce que le simulateur doit distinguer
# --------------------------------------------------------------------------


def _catalogue_mixte(tmp_path: Path, *mesurees: str) -> Path:
    """Un catalogue dont certaines taches portent des durees MESUREES.

    ⚠ Il n invente aucune mesure : il construit le cas que C06 produira --
    une partie du catalogue mesuree, le reste encore suppose -- pour verifier
    que le moteur sait le DIRE.
    """
    brut = json.loads((TACHES / "taches.json").read_text(encoding="utf-8"))
    for tache in brut["taches"]:
        if tache["id"] in mesurees:
            tache["etat_par_duree"] = dict.fromkeys(DUREES, "mesure")
    (tmp_path / "taches.json").write_text(
        json.dumps(brut, ensure_ascii=False), encoding="utf-8"
    )
    return tmp_path


def test_un_catalogue_MIXTE_ventile_les_heures_et_la_somme_EGALE_le_total(
    tmp_path: Path, jeux: dict[str, Jeu], contrib_annex_iii
) -> None:
    """🔴 LE contrôle du simulateur : « X mesurees, Y hypothetiques ».

    Sans ventilation, un catalogue a moitie mesure rendrait `hypothese` pour
    tout -- vrai, et inutilisable : un lecteur ne saurait pas quelle part de
    l economie repose sur une mesure.
    """
    catalogue = charger_catalogue(
        _catalogue_mixte(
            tmp_path,
            "TACHE-STRUCTURATION",
            "TACHE-VERIFICATION",
            "TACHE-PRESENTATION",
        )
    )
    assert catalogue.par_etat() == {
        "simule": 0,
        "estime": 12,
        "declare": 0,
        "extrapole": 0,
        "mesure": 9,
        "valide": 0,
    }

    resultat = calculer(
        contrib_annex_iii, catalogue, _sans_deduplication(jeux["median"])
    )
    ventilation = resultat.heures_evitees_par_etat
    assert set(ventilation) == {"estime", "mesure"}
    assert ventilation["mesure"] > 0
    assert ventilation["estime"] > 0
    # 🔴 La somme de la ventilation EGALE le total. C est la seule somme
    # legitime ici : elle se verifie, elle ne s annonce pas.
    assert sum(ventilation.values()) == pytest.approx(
        resultat.heures_economisees.nombre, abs=0.05
    )
    # ⚠ Et l etat de TETE reste le plus FAIBLE, pas une moyenne ni le meilleur.
    assert resultat.heures_economisees.etat == "estime"


def test_la_ventilation_voyage_dans_le_RENDU_a_cote_du_total(
    tmp_path: Path, jeux: dict[str, Jeu], contrib_annex_iii
) -> None:
    """Un total sans sa ventilation ne dit pas ce qu il est."""
    catalogue = charger_catalogue(_catalogue_mixte(tmp_path, "TACHE-COLLECTE"))
    rendu = calculer(contrib_annex_iii, catalogue, jeux["median"]).decomptes()
    assert "5_heures_economisees_PAR_ETAT" in rendu
    assert "3_temps_sans_neomundi_PAR_ETAT" in rendu
    assert "4_temps_residuel_PAR_ETAT" in rendu
    assert rendu["durees_du_catalogue_par_etat"] == {"estime": 18, "mesure": 3}


def test_une_duree_MESUREE_seule_ne_rend_pas_la_SOUSTRACTION_mesuree(
    tmp_path: Path, jeux: dict[str, Jeu], contrib_annex_iii
) -> None:
    """🔴 Une soustraction n est pas plus solide que son terme le plus faible.

    Si la reference est chronometree mais que le residuel reste suppose,
    l economie de cette tache n est PAS mesurée — et l inverse non plus.
    """
    brut = json.loads((TACHES / "taches.json").read_text(encoding="utf-8"))
    for tache in brut["taches"]:
        if tache["id"] == "TACHE-COLLECTE":
            tache["etat_par_duree"] = {
                "reference": "mesure",
                "residuel_total": "estime",
                "residuel_partiel": "estime",
            }
    (tmp_path / "taches.json").write_text(
        json.dumps(brut, ensure_ascii=False), encoding="utf-8"
    )
    catalogue = charger_catalogue(tmp_path)
    resultat = calculer(
        contrib_annex_iii, catalogue, _sans_deduplication(jeux["median"])
    )
    collecte = next(
        d for d in resultat.par_tache if d["tache"] == "TACHE-COLLECTE"
    )
    assert collecte["etat_par_duree"]["reference"] == "mesure"
    assert collecte["etat"] == "estime", (
        "une reference mesuree et un residuel suppose ne font pas une "
        "economie mesuree"
    )
    # 🟢 Mais le temps de REFERENCE, lui, est bien mesuré pour cette tâche :
    # la ventilation de l axe 3 le montre, et c est un gain réel.
    assert resultat.temps_sans_neomundi_par_etat.get("mesure", 0) > 0


def test_un_catalogue_ENTIEREMENT_mesure_rend_une_annonce_MESUREE(
    tmp_path: Path, jeux: dict[str, Jeu], contrib_annex_iii
) -> None:
    """Le jour où C06 aura tout mesuré, l'annonce doit changer d'elle-même.

    ⚠ Ce contrôle existe pour prouver que `mesure` est ATTEIGNABLE. Un état
    que le moteur ne peut jamais produire serait du vocabulaire décoratif —
    le défaut exact de la règle qui ne se déclenchait jamais.
    """
    brut = json.loads((TACHES / "taches.json").read_text(encoding="utf-8"))
    for tache in brut["taches"]:
        tache["etat_par_duree"] = dict.fromkeys(DUREES, "mesure")
    (tmp_path / "taches.json").write_text(
        json.dumps(brut, ensure_ascii=False), encoding="utf-8"
    )
    catalogue = charger_catalogue(tmp_path)
    assert catalogue.etat_le_plus_faible == "mesure"
    # 🔴 Deduplication NEUTRALISEE : elle est a l etat `simule`, et ce controle
    # porte sur l atteignabilite de `mesure` par le catalogue -- pas sur elle.
    resultat = calculer(
        contrib_annex_iii, catalogue, _sans_deduplication(jeux["median"])
    )
    assert set(resultat.heures_evitees_par_etat) == {"mesure"}
    # ⚠ L annonce reste bornee par les PARAMETRES, qui sont des hypotheses :
    # des heures mesurees multipliees par un taux suppose ne font pas une
    # economie mesuree.
    assert resultat.heures_economisees.etat == "mesure"
    assert resultat.economies_brutes.etat == "estime", (
        "des heures mesurees x un taux horaire suppose ne donnent pas une "
        "economie brute mesuree"
    )


def test_le_schema_1_charge_encore_et_duplique_son_etat_unique(
    tmp_path: Path,
) -> None:
    """⚠ L artefact anterieur reste lisible : un schema versionne se conserve."""
    brut = json.loads((TACHES / "taches.json").read_text(encoding="utf-8"))
    brut["schema_version"] = 1
    for tache in brut["taches"]:
        tache.pop("etat_par_duree")
        tache["etat_des_durees"] = "estime"
    (tmp_path / "taches.json").write_text(
        json.dumps(brut, ensure_ascii=False), encoding="utf-8"
    )
    catalogue = charger_catalogue(tmp_path)
    assert catalogue.schema_version == 1
    assert catalogue.par_etat()["estime"] == 21


def test_un_SCHEMA_inconnu_est_REFUSE(tmp_path: Path) -> None:
    brut = json.loads((TACHES / "taches.json").read_text(encoding="utf-8"))
    brut["schema_version"] = 3
    (tmp_path / "taches.json").write_text(
        json.dumps(brut, ensure_ascii=False), encoding="utf-8"
    )
    with pytest.raises(EconomieRefusee, match="schema_version"):
        charger_catalogue(tmp_path)


def test_un_parametre_NEUTRE_n_affaiblit_pas_l_etat_mais_un_parametre_ACTIF_oui(
    tmp_path: Path, jeux: dict[str, Jeu], contrib_annex_iii
) -> None:
    """🔴 Un parametre n affaiblit un resultat que s il en CHANGE la valeur.

    La mutualisation vaut 1,0 : element neutre. L inclure dans la chaine
    rendrait `mesure` INATTEIGNABLE sur les heures -- il aurait fallu
    « mesurer » une mutualisation. ⚠ Mais des qu elle s ecarte de 1,0, elle
    change le nombre, donc son etat compte.
    """
    brut = json.loads((TACHES / "taches.json").read_text(encoding="utf-8"))
    for tache in brut["taches"]:
        tache["etat_par_duree"] = dict.fromkeys(DUREES, "mesure")
    (tmp_path / "taches.json").write_text(
        json.dumps(brut, ensure_ascii=False), encoding="utf-8"
    )
    catalogue = charger_catalogue(tmp_path)

    neutre = calculer(
        contrib_annex_iii, catalogue, _sans_deduplication(jeux["median"])
    )
    assert jeux["median"].valeur("mutualisation_entre_referentiels").nombre == 1.0
    assert neutre.heures_economisees.etat == "mesure"

    actif = calculer(
        contrib_annex_iii,
        catalogue,
        _jeu_modifie(
            _sans_deduplication(jeux["median"]),
            "mutualisation_entre_referentiels",
            0.8,
        ),
    )
    assert actif.heures_economisees.etat == "estime", (
        "une mutualisation de 0,8 CHANGE le nombre : son etat doit compter"
    )
    assert actif.heures_economisees.nombre is not None
    assert neutre.heures_economisees.nombre is not None
    assert actif.heures_economisees.nombre < neutre.heures_economisees.nombre
