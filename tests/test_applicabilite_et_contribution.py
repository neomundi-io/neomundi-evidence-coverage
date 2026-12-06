"""C03 et C04 : l applicabilite par profil, et l axe 2 VENTILE.

🔴 Deux constats que ces cas verrouillent, et qui comptent commercialement :

1. **Pour un fournisseur de systeme a haut risque de l annexe III, ZERO
   exigence n est applicable aujourd hui.** Les regles haut risque de
   l annexe III ne s appliquent qu a partir du 2027-12-02. Un simulateur qui
   afficherait des exigences applicables a ce profil aujourd hui serait faux.
2. **AUCUNE exigence n a son besoin de preuve entierement couvert.** Zero sur
   trente. C est le resultat, et il est coherent avec le constat de la couche 3.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pytest

from neomundi_coverage.applicabilite import (
    STATUTS as STATUTS_D_APPLICABILITE,
)
from neomundi_coverage.applicabilite import (
    STATUTS_AU_DENOMINATEUR,
    ApplicabiliteRefusee,
    charger,
    perimetre,
)
from neomundi_coverage.contribution import ContributionRefusee, contribution
from neomundi_coverage.correspondances import (
    COUVERTURES,
    COUVERTURES_CONTRIBUTIVES,
    CorrespondancesRefusees,
)
from neomundi_coverage.correspondances import STATUTS as STATUTS_DE_CORRESPONDANCE
from neomundi_coverage.correspondances import charger as charger_rapprochement
from neomundi_coverage.registre_capacites import charger as charger_registre

RACINE = Path(__file__).resolve().parents[1]
CORPUS = RACINE / "corpus" / "eu-ai-act" / "2026-07-27"
V0 = RACINE / "correspondances" / "eu-ai-act" / "2026-07-27" / "v0"
V1 = RACINE / "correspondances" / "eu-ai-act" / "2026-07-27" / "v1"


@pytest.fixture(scope="module")
def exigences():
    return charger(CORPUS)


@pytest.fixture(scope="module")
def registre():
    return charger_registre()


@pytest.fixture(scope="module")
def rapprochement(registre):
    return charger_rapprochement(V1, CORPUS, registre)


# --------------------------------------------------------------------------
# C03 — l extraction et l applicabilite
# --------------------------------------------------------------------------


def test_les_trente_exigences_sont_extraites_avec_leur_vocabulaire(exigences) -> None:
    # 🔴 41 -> 51 le 2026-12-06 : les 10 derniers articles candidats instruits.
    assert len(exigences.lignes) == 51
    assert exigences.roles == (
        "provider", "deployer", "gpai_provider", "gpai_systemic_provider",
        "importer", "distributor",
    )
    assert len(exigences.categories) == 6
    assert exigences.provenance["status_du_referentiel"] == "proposed"


def test_chaque_exigence_porte_un_besoin_de_preuve(exigences) -> None:
    """🔴 Aucune couverture ne s evalue contre un besoin non enonce."""
    for ligne in exigences.lignes:
        assert str(ligne["besoin_de_preuve"]).strip(), ligne["exigence"]


def test_les_exigences_d_annexe_sont_rattachees_a_leur_article(exigences) -> None:
    """⚠ Les DIX exigences d annexe sont rattachees a leur article.

    | date | compte | cause |
    |---|---|---|
    | avant le 2026-12-01 | 2 | deux points d annexe instruits |
    | 2026-12-01 | 8 | l annexe IV passe a 10 points instruits, dont 8 portent le champ `annex` |
    | 2026-12-03 | **10** | lot 4 du C01 -- `AIA-ANNEXIV-3` et `-4` portaient leur localisateur en PROSE (`paragraph: "annexe IV §3"`), normalise en `annex` / `point` |

    🔴 Et l epreuve ne compte plus seulement : elle exige l EGALITE entre les
    exigences QUI VIVENT dans l annexe IV et celles qui PORTENT le champ. Un
    simple compte se satisfaisait de huit sur dix, et c est exactement ce qui
    a laisse deux localisateurs en prose invisibles a la collation.
    """
    annexes = [x for x in exigences.lignes if x["annexe"]]
    assert len(annexes) == 10
    # 🔴 Et toutes sont rattachees a l article qui les appelle -- l annexe IV
    # est appelee par l article 11(1).
    assert {x["article"] for x in annexes} == {"11"}
    assert {x["annexe"] for x in annexes} == {"IV"}

    # 🔴 L INVARIANT qui vaut mieux qu un compte : aucune exigence d annexe IV
    # ne reste sans le champ. L identifiant `AIA-ANNEXIV-*` dit ou elle vit ;
    # le champ `annexe` dit ce que la machine en lit. Les deux doivent coincider.
    vivent_dans_l_annexe = {
        x["exigence"] for x in exigences.lignes
        if str(x["exigence"]).startswith("AIA-ANNEXIV")
    }
    portent_le_champ = {x["exigence"] for x in annexes}
    assert vivent_dans_l_annexe == portent_le_champ, (
        "exigence(s) d annexe IV sans le champ `annexe` : "
        f"{sorted(vivent_dans_l_annexe - portent_le_champ)}"
    )
    # ⚠ Et chacune porte son POINT : une annexe sans point ne localise rien.
    assert all(x["point"] for x in annexes)


def test_un_profil_hors_du_vocabulaire_ferme_est_refuse(exigences) -> None:
    with pytest.raises(ApplicabiliteRefusee, match="role 'juriste' hors"):
        exigences.profil("juriste", "gpai", date(2026, 12, 1))
    with pytest.raises(ApplicabiliteRefusee, match="categorie 'annexe_3' hors"):
        exigences.profil("provider", "annexe_3", date(2026, 12, 1))


def test_AUJOURD_HUI_un_fournisseur_annexe_III_n_a_AUCUNE_exigence_applicable(
    exigences,
) -> None:
    """🔴 LE constat qui doit survivre a toute presentation commerciale.

    Les regles haut risque de l annexe III ne s appliquent qu a partir du
    2027-12-02. Au 2026-12-01, les vingt exigences du perimetre sont
    `pas_encore_applicable` -- comptees, nommees, et HORS du denominateur.

    ⚠ Elles ne sont pas « non applicables » : elles le deviendront. Confondre
    les deux ferait disparaitre une echeance.
    """
    profil = exigences.profil("provider", "annex_iii_high_risk", date(2026, 12, 1))
    resultat = perimetre(exigences, profil)
    decomptes = resultat.decomptes()
    assert decomptes["denominateur_axe_2"] == 0
    # 🔴 26 -> 35 le 2026-12-06 : les 9 nouvelles exigences
    # (roles:[provider], annex_iii_high_risk depuis 2027-12-02) ne sont
    # pas encore applicables au 2026-12-01, comme les 26 precedentes.
    assert decomptes["par_statut"]["pas_encore_applicable"] == 35
    assert decomptes["par_statut"]["applicable"] == 0


def test_l_annexe_I_echoit_HUIT_MOIS_apres_l_annexe_III(exigences) -> None:
    """🔴 Emprunter une date d une categorie a l autre avancerait de huit mois."""
    au_debut_2028 = date(2028, 1, 1)
    annexe_iii = perimetre(
        exigences, exigences.profil("provider", "annex_iii_high_risk", au_debut_2028)
    )
    annexe_i = perimetre(
        exigences, exigences.profil("provider", "annex_i_high_risk", au_debut_2028)
    )
    # 🔴 26 -> 35 le 2026-12-06 : les 9 nouvelles exigences
    # provider/annex_iii_high_risk sont applicables au 2028-01-01.
    assert annexe_iii.denominateur_axe_2 == 35
    assert annexe_i.denominateur_axe_2 == 0, (
        "l annexe I ne s applique qu au 2028-08-02 : un applicable ici "
        "signifierait qu une date a ete empruntee a l annexe III"
    )
    plus_tard = perimetre(
        exigences, exigences.profil("provider", "annex_i_high_risk", date(2028, 9, 1))
    )
    # Porte de 19 a 25 le 2026-12-01 avec les six points d annexe IV.
    # Porte de 25 a 32 le 2026-12-06 : les nouvelles exigences
    # provider/annex_i_high_risk sont aussi applicables au 2028-08-02.
    assert plus_tard.denominateur_axe_2 == 32


def test_l_applicabilite_INDETERMINEE_sort_a_cote_et_jamais_dedans(exigences) -> None:
    """🔴 `AIA-ART53-1A` declare `gpai_systemic` SANS date.

    La fondre dans les non-applicables ferait monter le taux de contribution ;
    la fondre dans les applicables le ferait baisser. Les deux seraient faux,
    en sens opposes.
    """
    profil = exigences.profil("gpai_provider", "gpai_systemic", date(2026, 12, 1))
    resultat = perimetre(exigences, profil)
    assert len(resultat.indeterminees) == 1
    assert resultat.indeterminees[0].exigence == "AIA-ART53-1A"
    assert resultat.denominateur_axe_2 == 0
    assert "applicabilite_indeterminee" not in STATUTS_AU_DENOMINATEUR


def test_chaque_exigence_recoit_UN_statut_et_une_RAISON(exigences) -> None:
    """Un statut sans raison ne peut pas etre conteste, donc pas etre cru."""
    profil = exigences.profil("deployer", "annex_iii_high_risk", date(2028, 1, 1))
    resultat = perimetre(exigences, profil)
    assert len(resultat.lignes) == len(exigences.lignes)
    # 🔴 41 -> 51 le 2026-12-06 : les 10 derniers articles candidats.
    assert sum(resultat.decomptes()["par_statut"].values()) == 51
    for ligne in resultat.lignes:
        assert ligne.statut in STATUTS_D_APPLICABILITE
        assert ligne.raison.strip(), ligne.exigence


def test_le_role_est_examine_AVANT_la_categorie(exigences) -> None:
    """⚠ Inverser donnerait une raison vraie mais non pertinente.

    Un importateur n a aucune exigence dans ce referentiel. La raison doit
    etre `hors_role` -- dire `hors_categorie` ferait croire qu un changement de
    categorie le rendrait concerne.
    """
    profil = exigences.profil("importer", "annex_iii_high_risk", date(2028, 1, 1))
    resultat = perimetre(exigences, profil)
    # ⚠ Porte de 41 a 38 : l importateur porte desormais TROIS exigences
    # applicables, la ou il en portait zero. Un role declare au vocabulaire
    # et jamais employe promettait ce qu il ne tenait pas.
    # 🔴 38 -> 48 le 2026-12-06 : les 10 nouvelles exigences sont
    # roles:[provider] -- hors_role pour un importateur, comme les 38
    # precedentes.
    assert resultat.decomptes()["par_statut"]["hors_role"] == 48
    assert resultat.decomptes()["par_statut"]["hors_categorie"] == 0


# --------------------------------------------------------------------------
# C04 — les correspondances candidates
# --------------------------------------------------------------------------


def test_AUCUNE_exigence_n_a_son_besoin_ENTIEREMENT_couvert(rapprochement) -> None:
    """🔴 Zero sur trente, et c est le resultat -- pas une modestie."""
    compte = rapprochement.decomptes()["par_couverture"]
    assert compte["besoin_entierement_couvert"] == 0
    # Porte de 14 a 15 : UNE seule des onze nouvelles exigences contribue.
    # Porte de 15 a 18 / 14 a 17 / 11 a 16 le 2026-12-06 avec les 10
    # derniers articles candidats : deux contribuent (partiellement_couvert),
    # huit n ont aucune capacite ou sont hors de portee technique.
    assert compte["besoin_partiellement_couvert"] == 18
    assert compte["besoin_non_couvert"] == 17
    assert compte["besoin_hors_portee_technique"] == 16
    assert sum(compte.values()) == 51


def test_aucune_ligne_ne_se_pretend_validee_juridiquement(rapprochement) -> None:
    """🔴 Le domaine ne porte AUCUNE valeur de validation juridique."""
    assert STATUTS_DE_CORRESPONDANCE == ("candidate",)
    assert all(x.statut == "candidate" for x in rapprochement.lignes)
    # ⚠ Ce cas a d abord ete ecrit a l envers, pour la TROISIEME fois de ce
    # chantier : il cherchait la chaine « juridiquement validee » et accusait le
    # fichier, alors qu elle n y apparait que NIEE -- « aucune n est
    # juridiquement validee ». Exiger l absence d un mot plutot que la propriete
    # est le garde-fou qui crie a tort, et un garde-fou qui crie a tort finit
    # desarme.
    #
    # La propriete reelle : le domaine de `statut` ne porte aucune valeur de
    # validation, et aucune ligne n en porte. Les deux assertions ci-dessus la
    # tiennent. Ce qui suit verifie que chaque mention du mot est NIEE.
    brut = json.loads((V1 / "correspondances.json").read_text(encoding="utf-8"))
    texte = json.dumps(brut, ensure_ascii=False).lower()
    negations = ("aucune", "jamais", "pas ", "n est", "sans", "refuse")
    for mot in ("juridiquement valid", "valide par un juriste"):
        depart = 0
        while (position := texte.find(mot, depart)) != -1:
            voisinage = texte[max(0, position - 110) : position + 40]
            assert any(n in voisinage for n in negations), (
                f"le fichier emploie {mot!r} sans le nier : {voisinage!r}"
            )
            depart = position + 1


def test_les_deux_domaines_de_couverture_sont_DISJOINTS() -> None:
    """🔴 LA propriete qui empeche de lire un potentiel comme une couverture.

    Les cinq niveaux de la couche 3 sont LUS du contrat ; les quatre
    couvertures de potentiel sont declarees ici. Aucun mot ne doit passer d un
    domaine a l autre.
    """
    from neomundi_coverage.contrat_l3 import charger as charger_contrat

    niveaux = set(charger_contrat().niveaux)
    assert niveaux.isdisjoint(set(COUVERTURES))
    # Et lexicalement inconfondables : tous nos libelles sont prefixes.
    assert all(c.startswith("besoin_") for c in COUVERTURES)
    assert not any(n.startswith("besoin_") for n in niveaux)


def test_chaque_couverture_nomme_CE_QUI_MANQUE(rapprochement) -> None:
    """🔴 Y compris les couvertures totales -- il y en a zero, mais la regle tient.

    Une couverture dont on ne dit pas ce qui reste a la charge du client se lit
    comme une couverture totale.
    """
    for ligne in rapprochement.lignes:
        assert ligne.ce_qui_manque.strip(), ligne.exigence


def test_une_couverture_etablie_cite_des_capacites_et_l_inverse(
    rapprochement,
) -> None:
    for ligne in rapprochement.lignes:
        if ligne.couverture_du_besoin in COUVERTURES_CONTRIBUTIVES:
            assert ligne.capacites_candidates, ligne.exigence
        else:
            assert not ligne.capacites_candidates, ligne.exigence


def test_l_article_72_2_cite_la_collecte_mais_PAS_l_analyse(rapprochement) -> None:
    """🔴 L exemple qui resume tout le dispositif.

    Trois verbes -- collecter, documenter, ANALYSER. La capacite d analyser
    figure au registre canonique SANS TEMOIN, donc le chargeur interdit de la
    citer. La part manquante n est pas une omission : c est une capacite
    inexistante, et le dispositif rend impossible de faire comme si elle
    existait.
    """
    ligne = rapprochement.ligne("AIA-ART72-2")
    assert ligne.couverture_du_besoin == "besoin_partiellement_couvert"
    assert "CAP-ANALYSER-LES-DONNEES-DE-SURVEILLANCE" not in ligne.capacites_candidates
    assert "ANALYSE" in ligne.ce_qui_manque.upper()


def test_l_article_15_3_refuse_toute_couverture_d_exactitude(rapprochement) -> None:
    """🔴 Les signaux ne sont PAS des metriques d exactitude."""
    ligne = rapprochement.ligne("AIA-ART15-3")
    assert ligne.couverture_du_besoin == "besoin_non_couvert"
    assert not ligne.capacites_candidates


def test_l_article_14_refuse_de_faire_passer_un_AVIS_pour_une_surveillance(
    rapprochement,
) -> None:
    """🔴 `review_recommendation: required` est un avis, pas un controle humain."""
    ligne = rapprochement.ligne("AIA-ART14")
    assert ligne.couverture_du_besoin == "besoin_non_couvert"
    joint = (ligne.ce_qui_manque + " " + " ".join(ligne.limites)).lower()
    assert "recommandation" in joint or "avis" in joint


def test_une_capacite_SANS_TEMOIN_est_refusee(tmp_path: Path, registre) -> None:
    """🔴 La porte qui relie le registre canonique et le rapprochement."""
    racine = tmp_path / "v1"
    racine.mkdir()
    brut = json.loads((V1 / "correspondances.json").read_text(encoding="utf-8"))
    sans_temoin = sorted(registre.sans_temoin)[0]
    for entree in brut["correspondances"]:
        if entree["capacites_candidates"]:
            entree["capacites_candidates"].append(sans_temoin)
            break
    (racine / "correspondances.json").write_text(
        json.dumps(brut, ensure_ascii=False), encoding="utf-8"
    )
    with pytest.raises(CorrespondancesRefusees, match="SANS TEMOIN"):
        charger_rapprochement(racine, CORPUS, registre)


def _v1_modifie(tmp_path: Path, mutation) -> Path:
    racine = tmp_path / "v1"
    racine.mkdir()
    brut = json.loads((V1 / "correspondances.json").read_text(encoding="utf-8"))
    mutation(brut)
    (racine / "correspondances.json").write_text(
        json.dumps(brut, ensure_ascii=False), encoding="utf-8"
    )
    return racine


def test_un_niveau_de_la_couche_3_est_refuse_sous_N_IMPORTE_QUELLE_cle(
    tmp_path: Path, registre
) -> None:
    from neomundi_coverage.contrat_l3 import charger as charger_contrat

    niveau = charger_contrat().niveaux[1]

    def mutation(brut: dict) -> None:
        brut["correspondances"][0]["note_interne"] = f"a priori {niveau}"

    with pytest.raises(CorrespondancesRefusees, match="couche 3"):
        charger_rapprochement(_v1_modifie(tmp_path, mutation), CORPUS, registre)


def test_un_statut_de_validation_juridique_est_refuse(
    tmp_path: Path, registre
) -> None:
    """🔴 Le vocabulaire n offre pas le mot, et le chargeur refuse qu on l ajoute."""

    def mutation(brut: dict) -> None:
        brut["correspondances"][0]["statut"] = "validee_juridiquement"

    with pytest.raises(CorrespondancesRefusees, match="valide juridiquement"):
        charger_rapprochement(_v1_modifie(tmp_path, mutation), CORPUS, registre)


def test_une_couverture_sans_part_manquante_est_refusee(
    tmp_path: Path, registre
) -> None:
    def mutation(brut: dict) -> None:
        brut["correspondances"][0]["ce_qui_manque"] = "   "

    with pytest.raises(CorrespondancesRefusees, match="ce qui manque"):
        charger_rapprochement(_v1_modifie(tmp_path, mutation), CORPUS, registre)


def test_une_couverture_etablie_SANS_capacite_est_refusee(
    tmp_path: Path, registre
) -> None:
    def mutation(brut: dict) -> None:
        for entree in brut["correspondances"]:
            if entree["couverture_du_besoin"] in COUVERTURES_CONTRIBUTIVES:
                entree["capacites_candidates"] = []
                return

    with pytest.raises(CorrespondancesRefusees, match="sans appui"):
        charger_rapprochement(_v1_modifie(tmp_path, mutation), CORPUS, registre)


def test_une_NON_couverture_AVEC_des_capacites_est_refusee(
    tmp_path: Path, registre
) -> None:
    """Un appui sans conclusion laisse croire a une couverture."""

    def mutation(brut: dict) -> None:
        for entree in brut["correspondances"]:
            if entree["couverture_du_besoin"] == "besoin_non_couvert":
                entree["capacites_candidates"] = ["CAP-MES-SIGNAL-STABILITE"]
                return

    with pytest.raises(CorrespondancesRefusees, match="appui sans conclusion"):
        charger_rapprochement(_v1_modifie(tmp_path, mutation), CORPUS, registre)


def test_le_squelette_v0_charge_toujours_et_ne_porte_aucune_couverture(
    registre,
) -> None:
    """⚠ Un artefact versionne se conserve ; le chargeur aiguille sur le schema."""
    v0 = charger_rapprochement(V0, CORPUS, registre)
    assert v0.schema_version == 1
    assert all(x.couverture_du_besoin is None for x in v0.lignes)


# --------------------------------------------------------------------------
# L axe 2, ventile
# --------------------------------------------------------------------------


def test_l_axe_2_est_VENTILE_et_jamais_somme(exigences, rapprochement) -> None:
    """🔴 « Sans addition abusive » est une regle du plan directeur.

    Additionner entierement et partiellement donnerait un taux flatteur : une
    couverture partielle peut ne porter que sur un tiers de l objet d un
    article -- c est le cas de l article 15, dont deux proprietes sur trois
    sont hors de portee.
    """
    profil = exigences.profil("provider", "annex_iii_high_risk", date(2028, 1, 1))
    resultat = contribution(perimetre(exigences, profil), rapprochement)
    decomptes = resultat.decomptes()
    # 🔴 26 -> 35 le 2026-12-06 : consolidation des 10 articles
    # candidats instruits en parallele -- 15 partiellement_couvertes (+2),
    # 11 non_couvertes (+8), 9 hors_portee_technique (+4), sur ce profil
    # (provider/annex_iii_high_risk, applicable au 2028-01-01).
    assert decomptes["denominateur_exigences_applicables"] == 35
    assert decomptes["entierement_couvertes"] == 0
    assert decomptes["partiellement_couvertes"] == 15
    assert decomptes["non_couvertes"] == 11
    assert decomptes["hors_portee_technique"] == 9
    # 🔴 Aucune cle ne porte une somme des deux contributives.
    assert "contributives" not in decomptes
    assert "couvertes" not in decomptes


def test_la_somme_des_couvertures_est_le_denominateur(exigences, rapprochement) -> None:
    for role, categorie, jour in [
        ("provider", "annex_iii_high_risk", date(2028, 1, 1)),
        ("provider", "annex_i_high_risk", date(2028, 9, 1)),
        ("deployer", "annex_iii_high_risk", date(2028, 1, 1)),
        ("gpai_systemic_provider", "gpai_systemic", date(2026, 12, 1)),
    ]:
        profil = exigences.profil(role, categorie, jour)
        resultat = contribution(perimetre(exigences, profil), rapprochement)
        assert sum(resultat.par_couverture().values()) == resultat.denominateur


def test_ce_qui_reste_a_la_charge_du_client_couvre_TOUTES_les_applicables(
    exigences, rapprochement
) -> None:
    """🔴 La sortie la plus utile au client, et elle n omet aucune ligne."""
    profil = exigences.profil("provider", "annex_iii_high_risk", date(2028, 1, 1))
    resultat = contribution(perimetre(exigences, profil), rapprochement)
    reste = resultat.ce_qui_reste_a_la_charge_du_client()
    assert len(reste) == resultat.denominateur
    assert all(texte.strip() for _, texte in reste)


def test_un_profil_SANS_exigence_applicable_rend_un_denominateur_nul(
    exigences, rapprochement
) -> None:
    """Et ce n est pas une erreur : c est l etat du reglement aujourd hui."""
    profil = exigences.profil("provider", "annex_iii_high_risk", date(2026, 12, 1))
    resultat = contribution(perimetre(exigences, profil), rapprochement)
    assert resultat.denominateur == 0
    assert resultat.decomptes()["partiellement_couvertes"] == 0


def test_un_rapprochement_SUPERSEDE_rend_l_axe_2_NON_CALCULABLE(
    exigences, registre
) -> None:
    """🔴 Il se declare non calculable, pas nul."""
    v0 = charger_rapprochement(V0, CORPUS, registre)
    profil = exigences.profil("provider", "annex_iii_high_risk", date(2028, 1, 1))
    with pytest.raises(ContributionRefusee, match="il ne s emploie pas"):
        contribution(perimetre(exigences, profil), v0)
