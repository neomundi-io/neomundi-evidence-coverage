"""Les contrôles de la simulation paramétrique — C05 en mode simulation.

🔴 Quatre propriétés dominent, et chacune répond à un point de la consigne :

| point de la consigne | propriété tenue ici |
|---|---|
| distinguer simulé / estimé / déclaré / mesuré | un domaine **fermé** de six états, ordonné |
| trois scénarios synthétiques | prudent / médian / optimiste, et ils **diffèrent** |
| empêcher le double comptage | la déduplication de preuve, **bornes atteignables** |
| ne jamais présenter un simulé comme expérimental | l'état `simule` **remonte** et la ventilation le dit |
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest

from neomundi_coverage.applicabilite import charger as charger_exigences
from neomundi_coverage.applicabilite import perimetre
from neomundi_coverage.contribution import (
    GRANULARITES_DE_PREUVE,
    GRANULARITES_DISJOINTES,
    ContributionRefusee,
    contribution,
)
from neomundi_coverage.correspondances import charger as charger_rapprochement
from neomundi_coverage.economie import (
    ETAT_SIMULE,
    ETATS,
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
CONTRAT_V2 = (
    RACINE / "contrat-valorisation" / "neomundi.valorisation-2.contrat.json"
)
GRILLE = (
    RACINE / "tests" / "grilles" / "grille-synthetique-pour-eprouver-l-import.csv"
)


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


def _modifie(jeu: Jeu, nom: str, valeur: object) -> Jeu:
    parametres = {k: dict(v) for k, v in jeu.parametres.items()}
    parametres.setdefault(nom, {"etat": "simule", "source": "test"})
    parametres[nom]["valeur"] = valeur
    return replace(jeu, parametres=parametres)


# --------------------------------------------------------------------------
# 1 · Les SIX états, et leur ordre
# --------------------------------------------------------------------------


def test_les_SIX_etats_sont_ordonnes_du_plus_FAIBLE_au_plus_FORT() -> None:
    """🔴 L'ordre n'est pas décoratif : le moteur prend le MINIMUM dessus."""
    assert ETATS == (
        "simule",
        "estime",
        "declare",
        "extrapole",
        "mesure",
        "valide",
    )
    assert ETATS[0] == ETAT_SIMULE
    # ⚠ `declare` est AU-DESSUS de `estime` : une déclaration attribuable est
    # contestable, un dire interne ne l'est qu'auprès de nous-mêmes.
    assert ETATS.index("estime") < ETATS.index("declare")
    assert ETATS.index("declare") < ETATS.index("mesure")


def test_le_domaine_du_moteur_est_celui_du_CONTRAT_V2() -> None:
    """🔴 Si les deux divergeaient, le moteur ne serait pas conforme à ce qu'il
    déclare implémenter — et personne ne le verrait."""
    contrat = json.loads(CONTRAT_V2.read_text(encoding="utf-8"))
    assert contrat["version"] == 2
    assert contrat["remplace"] == 1
    assert tuple(contrat["etats"]["domaine_ferme"]) == ETATS


def test_le_contrat_v2_dit_pourquoi_il_remplace_le_v1() -> None:
    """⚠ Un domaine fermé ne se modifie pas sans changer de version."""
    contrat = json.loads(CONTRAT_V2.read_text(encoding="utf-8"))
    pourquoi = contrat["pourquoi_une_version_2"]
    assert "domaine ferme" in pourquoi
    assert "SIMULEE" in pourquoi or "simule" in pourquoi.lower()
    # La table de migration ne fabrique aucune source.
    migration = contrat["etats"]["migration_depuis_la_v1"]
    # La valeur est suivie de sa RAISON : on verifie le niveau, pas la prose.
    assert migration["hypothese"].startswith("estime")
    assert "dire d expert interne" in migration["hypothese"]
    assert "fabriquer une source" in migration["remarque"]


def test_AUCUNE_duree_ni_parametre_ne_se_declare_DECLARE_a_ce_jour(
    materiel,
) -> None:
    """🔴 `declare` demande un TIERS NOMMÉ. Retiqueter un dire d'expert en
    déclaration de tiers fabriquerait une source."""
    _contrib, catalogue, jeux = materiel
    assert catalogue.par_etat()["declare"] == 0
    for jeu in jeux.values():
        etats = {v.get("etat") for v in jeu.parametres.values()}
        assert "declare" not in etats
        assert "mesure" not in etats
        assert "valide" not in etats


# --------------------------------------------------------------------------
# 2 · Les trois scénarios synthétiques
# --------------------------------------------------------------------------


def test_les_TROIS_scenarios_existent_et_DIFFERENT(materiel) -> None:
    """⚠ Trois scénarios qui rendraient le même nombre ne seraient pas trois
    scénarios."""
    contrib, catalogue, jeux = materiel
    assert set(jeux) == {"prudent", "median", "optimiste"}
    heures = {
        nom: calculer(contrib, catalogue, jeu).heures_economisees.nombre
        for nom, jeu in jeux.items()
    }
    assert len(set(heures.values())) == 3
    # 🔴 Et ils sont ORDONNÉS : prudent < médian < optimiste.
    assert heures["prudent"] < heures["median"] < heures["optimiste"]


def test_les_scenarios_font_varier_les_DUREES_et_pas_que_les_couts(
    materiel,
) -> None:
    """🔴 L'incertitude DOMINANTE porte sur les durées.

    ⚠ Avant, les trois jeux ne faisaient varier que le taux horaire, les coûts
    et le nombre de dossiers — et une simulation paramétrique qui ne fait pas
    varier l'inconnue principale ne simule rien.
    """
    _contrib, _catalogue, jeux = materiel
    references = {
        nom: jeu.valeur("facteur_duree_de_reference").nombre
        for nom, jeu in jeux.items()
    }
    residuels = {
        nom: jeu.valeur("facteur_residuel").nombre for nom, jeu in jeux.items()
    }
    assert len(set(references.values())) == 3
    assert len(set(residuels.values())) == 3
    # 🔴 Ils varient en sens OPPOSÉ : ce qui compte n'est pas l'échelle mais le
    # RATIO — de combien NeoMundi réduit le travail.
    assert references["prudent"] < 1.0 < references["optimiste"]
    assert residuels["prudent"] > 1.0 > residuels["optimiste"]


def test_un_facteur_de_duree_NUL_ou_NEGATIF_est_REFUSE(materiel) -> None:
    """Une durée négative se lirait comme un gain."""
    contrib, catalogue, jeux = materiel
    for nom in ("facteur_duree_de_reference", "facteur_residuel"):
        for valeur in (0, -0.5):
            with pytest.raises(EconomieRefusee, match="se lirait comme un gain"):
                calculer(
                    contrib, catalogue, _modifie(jeux["median"], nom, valeur)
                )


def test_ce_qui_ne_VARIE_PAS_entre_scenarios_est_declare() -> None:
    """⚠ Faire varier une MÉTHODE entre scénarios mélangerait l'incertitude sur
    les paramètres et le choix de méthode."""
    brut = json.loads((HYPOTHESES / "hypotheses.json").read_text(encoding="utf-8"))
    fixe = brut["ce_qui_ne_varie_PAS_entre_scenarios"]
    assert set(fixe) >= {
        "base_etp_heures_par_an",
        "regle_residuel_par_dossier",
        "granularite_de_preuve",
        "part_incrementale_sur_preuve_partagee",
    }
    # Et c'est vrai dans les données, pas seulement dans la prose.
    jeux = brut["jeux"]
    for parametre in (
        "base_etp_heures_par_an",
        "regle_residuel_par_dossier",
        "granularite_de_preuve",
        "part_incrementale_sur_preuve_partagee",
    ):
        valeurs = {str(j["parametres"][parametre]["valeur"]) for j in jeux}
        assert len(valeurs) == 1, f"{parametre} varie entre scénarios"


# --------------------------------------------------------------------------
# 3 · 🔴 Le double comptage de preuve
# --------------------------------------------------------------------------


def test_les_QUATRE_granularites_rendent_des_denominateurs_DIFFERENTS(
    materiel,
) -> None:
    """🔴 Mesure qui a invalidé mon premier modèle : `par_capacite_mobilisee`
    rend PLUS d'unités que `par_exigence` — c'est une décomposition plus fine,
    pas un partage."""
    contrib, _catalogue, _jeux = materiel
    d = contrib.denominateurs_par_granularite()
    assert set(d) == set(GRANULARITES_DE_PREUVE)
    # Porte de 26 a 29 le 2026-12-06 : art. 20 et 21-1/21-2 instruits.
    assert d["par_exigence"] == 29
    # Porte de 25 a 28 le 2026-12-06 : art. 20, 21-1, 21-2 instruits.
    assert d["par_signature_de_preuve"] == 28
    # Porte de 15 a 17 le 2026-12-06 : art. 20, 21-1, 21-2 instruits.
    assert d["par_intersection_de_preuve"] == 17
    # 🔴 Plus que `par_exigence` : compter par capacité AUGMENTERAIT la charge.
    # Porte de 38 a 40 le 2026-12-06 : art. 20 et 21-2 (sans capacite, chacun
    # sa propre unite) ; art. 21-1 reutilise CAP-EVIDENCE-ASSEMBLAGE-DE-
    # DOSSIER, deja mobilisee ailleurs -- pas d'unite supplementaire pour lui.
    assert d["par_capacite_mobilisee"] == 40
    assert d["par_capacite_mobilisee"] > d["par_exigence"]


def test_seules_les_granularites_DISJOINTES_peuvent_IMPUTER(materiel) -> None:
    """🔴 Une exigence présente dans plusieurs groupes n'a pas UN rang.

    Le facteur incrémental la compterait alors plusieurs fois — soit exactement
    le défaut qu'il doit corriger.
    """
    contrib, catalogue, jeux = materiel
    assert "par_capacite_mobilisee" not in GRANULARITES_DISJOINTES
    with pytest.raises(ContributionRefusee, match="DISJOINTE"):
        contrib.rang_dans_son_groupe("par_capacite_mobilisee")
    with pytest.raises(EconomieRefusee, match="DISJOINTES"):
        calculer(
            contrib,
            catalogue,
            _modifie(
                jeux["median"], "granularite_de_preuve", "par_capacite_mobilisee"
            ),
        )


def test_une_exigence_SANS_capacite_est_toujours_SA_PROPRE_unite(materiel) -> None:
    """⚠ Le défaut symétrique : dix exigences non couvertes demandent dix
    travaux distincts, et les fondre effacerait neuf dixièmes de la charge."""
    contrib, _catalogue, _jeux = materiel
    sans_preuve = [
        x
        for x in contrib.lignes
        if not x.capacites_candidates
    ]
    # Porte de 14 a 16 le 2026-12-06 : art. 20 (hors_portee_technique) et
    # art. 21-2 (non_couvert) n'ont ni l'un ni l'autre de capacite candidate.
    assert len(sans_preuve) == 16
    groupes = dict(contrib.groupes_de_preuve("par_intersection_de_preuve"))
    propres = [
        c for c in groupes if c.startswith("sans-preuve-partagee::")
    ]
    # Porte de 14 a 16 le 2026-12-06 : art. 20 et 21-2 instruits, tous deux
    # sans capacite candidate. Contribution.groupes_de_preuve() le declare
    # lui-meme : "Jamais une unite commune vide -- chacune est la sienne."
    assert len(propres) == 16
    assert all(len(groupes[c]) == 1 for c in propres)


def test_la_DEDUPLICATION_reduit_l_economie_et_ses_bornes_sont_ATTEIGNABLES(
    materiel,
) -> None:
    """🔴 Le défaut corrigé : `nombre or 1.0` traitait 0.0 comme FAUX.

    La borne la plus PRUDENTE (aucune économie pour une exigence qui cite une
    preuve existante) rendait exactement la plus GÉNÉREUSE — mesuré : part 0,0
    et part 1,0 donnaient toutes deux 196,15 h.
    """
    contrib, catalogue, jeux = materiel
    bornes = {
        part: calculer(
            contrib,
            catalogue,
            _modifie(
                _modifie(
                    _modifie(jeux["median"], "facteur_duree_de_reference", 1.0),
                    "facteur_residuel",
                    1.0,
                ),
                "part_incrementale_sur_preuve_partagee",
                part,
            ),
        ).heures_economisees.nombre
        for part in (0.0, 0.5, 1.0)
    }
    assert bornes[0.0] < bornes[0.5] < bornes[1.0], bornes
    # L'écart est MASSIF : un seul choix de modèle déplace le résultat.
    assert bornes[1.0] is not None
    assert bornes[0.0] is not None
    assert bornes[0.0] / bornes[1.0] < 0.5


def test_une_part_incrementale_HORS_de_zero_un_est_REFUSEE(materiel) -> None:
    """🔴 Au-delà de 1,0, une exigence qui CITE une preuve économiserait plus
    que celle qui l'a fait PRODUIRE."""
    contrib, catalogue, jeux = materiel
    for valeur in (1.5, -0.1):
        with pytest.raises(EconomieRefusee, match="hors de"):
            calculer(
                contrib,
                catalogue,
                _modifie(
                    jeux["median"],
                    "part_incrementale_sur_preuve_partagee",
                    valeur,
                ),
            )


def test_le_resultat_DECLARE_sa_granularite_et_sa_part(materiel) -> None:
    """⚠ Un chiffre dont la méthode d'imputation n'est pas dite n'est pas
    rejouable — et l'écart entre deux méthodes atteint 70 %."""
    contrib, catalogue, jeux = materiel
    rendu = calculer(contrib, catalogue, jeux["median"]).decomptes()
    assert rendu["granularite_de_preuve"] == "par_intersection_de_preuve"
    assert rendu["part_incrementale_sur_preuve_partagee"] == 0.25
    # Porte de 11 a 12 le 2026-12-06 : art. 21-2 partage la raison de l'art. 19.
    assert rendu["exigences_partageant_une_preuve"] == 12


# --------------------------------------------------------------------------
# 4 · 🔴 Un simulé ne se présente JAMAIS comme expérimental
# --------------------------------------------------------------------------


def test_l_etat_SIMULE_remonte_jusqu_a_la_tete_ET_dans_la_ventilation(
    materiel,
) -> None:
    """🔴 Sans quoi la tête dirait `simule` et le détail dirait autre chose —
    et le détail est plus crédible."""
    contrib, catalogue, jeux = materiel
    resultat = calculer(contrib, catalogue, jeux["median"])
    assert resultat.heures_economisees.etat == "simule"
    assert resultat.heures_evitees_par_etat.get("simule", 0) > 0
    # La somme de la ventilation égale toujours le total.
    assert sum(resultat.heures_evitees_par_etat.values()) == pytest.approx(
        resultat.heures_economisees.nombre, abs=0.05
    )
    # 🔴 Et rien ne se déclare mesuré.
    assert "mesure" not in resultat.heures_evitees_par_etat


def test_un_parametre_de_MODELE_neutre_n_affaiblit_PAS_l_etat(materiel) -> None:
    """🟢 Règle de l'élément neutre : un paramètre n'affaiblit un résultat que
    s'il en CHANGE la valeur.

    ⚠ Sans elle, `mesure` serait inatteignable : il aurait fallu « mesurer »
    une granularité d'imputation.
    """
    contrib, catalogue, jeux = materiel
    neutre = _modifie(
        _modifie(
            _modifie(jeux["median"], "facteur_duree_de_reference", 1.0),
            "facteur_residuel",
            1.0,
        ),
        "part_incrementale_sur_preuve_partagee",
        1.0,
    )
    resultat = calculer(contrib, catalogue, neutre)
    assert resultat.heures_economisees.etat == "estime"
    assert "simule" not in resultat.heures_evitees_par_etat


# --------------------------------------------------------------------------
# 5 · Le calculateur : il ne fait PAS autorité, et on le vérifie
# --------------------------------------------------------------------------


def test_le_calculateur_CONCORDE_avec_le_moteur_sur_TOUS_les_couples() -> None:
    """🔴 Deux implémentations de la même formule divergent, toujours.

    ⚠ Si Node est absent, le contrôle est SAUTÉ — jamais réputé passé. Un
    contrôle qui passe parce qu'il n'a pas pu s'exécuter est pire qu'absent.
    """
    if shutil.which("node") is None:
        pytest.skip(
            "Node absent : la concordance JS/Python n'a PAS pu être vérifiée, "
            "et une absence de vérification n'est pas un accord."
        )
    acheve = subprocess.run(
        [sys.executable, str(RACINE / "scripts" / "verifier_calculateur.py")],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=RACINE,
        check=False,
    )
    assert acheve.returncode == 0, acheve.stdout + acheve.stderr
    assert "CONCORDANCE" in acheve.stdout
    assert "24 couples" in acheve.stdout


def test_le_calculateur_est_AUTONOME_et_ne_stocke_RIEN() -> None:
    """🔴 Aucun appel réseau, aucun stockage — il est privé par construction."""
    page = (RACINE / "simulateur" / "prive" / "calculateur.html").read_text(
        encoding="utf-8"
    )
    for interdit in (
        "http://",
        "https://",
        "fetch(",
        "XMLHttpRequest",
        "localStorage",
        "sessionStorage",
        "import(",
    ):
        assert interdit not in page, f"le calculateur porte {interdit!r}"
    assert page.count("<script") == 1
    assert "ne fait pas autorit" in page


def test_le_calculateur_rend_TOUTES_les_hypotheses_modifiables() -> None:
    """La consigne : « permettant de modifier toutes les hypothèses »."""
    page = (RACINE / "simulateur" / "prive" / "calculateur.html").read_text(
        encoding="utf-8"
    )
    brut = json.loads((HYPOTHESES / "hypotheses.json").read_text(encoding="utf-8"))
    for parametre in brut["jeux"][0]["parametres"]:
        assert parametre in page, f"{parametre} n'est pas modifiable"
    # Les 21 durées aussi.
    assert "residuel_partiel" in page
    assert 'data-tache="' in page
    # 🔴 Et une valeur modifiée devient `simule`.
    assert 'etat: "simule"' in page


# --------------------------------------------------------------------------
# 6 · L'import des données réelles, éprouvé AVANT qu'elles existent
# --------------------------------------------------------------------------

#: 🔴 `E6` : l'import exige désormais une **campagne déclarée**. Une grille
#: arrivait avec un `--source` en texte libre, et rien ne disait sur quel
#: périmètre, dans quelles conditions, par des participants de quelle
#: compétence. Des durées sans ces quatre choses ne sont pas un résultat
#: expérimental — ce sont des nombres.
CAMPAGNE_SYNTH = (
    RACINE
    / "experimentation"
    / "campagnes"
    / "2026-12-02"
    / "CAMP-SYNTH-2026-12-02.json"
)


def _campagne_synthetique():
    """La campagne d'épreuve, chargée avec son empreinte."""
    from neomundi_coverage.campagne import charger

    return charger(CAMPAGNE_SYNTH)


def test_l_import_d_une_grille_fonctionne_et_la_grille_est_SYNTHETIQUE() -> None:
    """🔴 Éprouver un chemin d'import APRÈS avoir reçu les données, c'est
    découvrir ses défauts quand la donnée est rare et chère."""
    assert GRILLE.is_file()
    entete = GRILLE.read_text(encoding="utf-8").splitlines()[0]
    assert "SYNTHETIQUE" in entete
    assert "AUCUNE MESURE REELLE" in entete

    sys.path.insert(0, str(RACINE / "scripts"))
    from importer_grille_c06 import importer

    document = importer(
        GRILLE,
        "grille SYNTHETIQUE -- aucune mesure reelle",
        _campagne_synthetique(),
    )
    decomptes = document["decomptes"]
    assert decomptes["lignes_retenues"] == 8
    assert decomptes["lignes_ecartees"] == 2
    assert decomptes["couples_tache_bras"] == 4

    etats = {m["etat"] for m in document["mesures"]}
    # 🔴 `E6` a CORRIGÉ cette assertion, et c'est le défaut le plus grave que
    # le lot a trouvé. Elle disait `{"mesure", "declare"}` : trois séances
    # **inventées** suffisaient à produire un état qui garantit « chronométré,
    # avec protocole et au moins trois répétitions ».
    #
    # ⚠ Le décompte de séances mesure l'**étendue** ; il ne dit rien de la
    # **provenance** des nombres. La campagne déclare donc sa `nature`, et la
    # nature **plafonne** l'état : `simule` pour une synthétique.
    assert etats == {"simule"}, etats
    assert all(m["composante"] == "humain_actif" for m in document["mesures"])

    # 🔴 Et le plafonnement est VISIBLE : un plafond qu'on ne voit pas se lit
    # comme une faiblesse des données, alors que c'est une propriété de la
    # campagne.
    plafonnes = document["couples_plafonnes_par_la_nature"]
    # 🔴 QUATRE, et non deux. `declare` est lui aussi AU-DESSUS de `simule`
    # dans le domaine ordonné : les couples à une seule séance, qui auraient
    # sorti `declare`, sont donc rabaissés eux aussi.
    #
    # ⚠ J'avais d'abord écrit `2`, en ne pensant qu'aux couples qui visaient
    # `mesure`. Le plafond ne s'applique pas à l'état le plus fort : il
    # s'applique à TOUS.
    assert len(plafonnes) == 4, plafonnes
    assert {p["etat_selon_l_etendue"] for p in plafonnes} == {"mesure", "declare"}
    assert all(p["etat_retenu"] == "simule" for p in plafonnes)
    assert all("SYNTHETIQUE" in p["raison"] for p in plafonnes)


def test_l_import_ECARTE_avec_sa_raison_et_ne_comble_RIEN() -> None:
    """🔴 Une case vide est une information : elle ne vaut jamais zéro."""
    sys.path.insert(0, str(RACINE / "scripts"))
    from importer_grille_c06 import importer

    document = importer(GRILLE, "synthetique", _campagne_synthetique())
    raisons = " ".join(x["raison"] for x in document["lignes_ecartees"])
    assert "equivalence_tenue" in raisons
    assert "est vide" in raisons
    assert "ne mesure PAS un gain" in raisons


def test_l_import_ne_touche_JAMAIS_au_catalogue() -> None:
    """🔴 Basculer une durée du catalogue de `estime` à `mesure` est une
    OPÉRATION HUMAINE : c'est une affirmation sur la réalité."""
    source = (RACINE / "scripts" / "importer_grille_c06.py").read_text(
        encoding="utf-8"
    )
    corps = "\n".join(
        x for x in source.splitlines() if not x.lstrip().startswith(("#", '"', "|"))
    )
    # Il LIT le catalogue, il ne l'écrit pas.
    assert "charger_catalogue" in corps
    assert "taches.json" not in corps.replace("TACHES = ", "")
    document = json.dumps(
        __import__("importer_grille_c06").importer(
            GRILLE, "s", _campagne_synthetique()
        ),
        ensure_ascii=False,
    )
    assert "OPERATION HUMAINE" in document


def test_l_import_REFUSE_un_nom_de_personne(tmp_path: Path) -> None:
    """⚠ La grille peut circuler ; une identité non."""
    sys.path.insert(0, str(RACINE / "scripts"))
    from importer_grille_c06 import ImportRefuse, importer

    lignes = GRILLE.read_text(encoding="utf-8").splitlines()
    lignes[4] = lignes[4].replace("role-conf-1", "Jean Dupont")
    cible = tmp_path / "grille.csv"
    cible.write_text("\n".join(lignes), encoding="utf-8")
    with pytest.raises(ImportRefuse, match="identite"):
        importer(cible, "test", _campagne_synthetique())


def test_l_import_REFUSE_une_colonne_INCONNUE(tmp_path: Path) -> None:
    """⚠ Une colonne ajoutée à la main porte souvent du contenu."""
    sys.path.insert(0, str(RACINE / "scripts"))
    from importer_grille_c06 import ImportRefuse, importer

    lignes = GRILLE.read_text(encoding="utf-8").splitlines()
    indice = next(i for i, x in enumerate(lignes) if x.startswith("date,"))
    lignes[indice] += ",texte_du_cas"
    cible = tmp_path / "grille.csv"
    cible.write_text("\n".join(lignes), encoding="utf-8")
    with pytest.raises(ImportRefuse, match="domaine est ferme"):
        importer(cible, "test", _campagne_synthetique())


def test_l_import_REFUSE_un_ecoule_INFERIEUR_a_l_actif(tmp_path: Path) -> None:
    """🔴 Le temps ÉCOULÉ majore le temps ACTIF par définition : l'écart est
    l'attente."""
    sys.path.insert(0, str(RACINE / "scripts"))
    from importer_grille_c06 import ImportRefuse, importer

    lignes = GRILLE.read_text(encoding="utf-8").splitlines()
    lignes[4] = lignes[4].replace(",185,240,", ",185,100,")
    cible = tmp_path / "grille.csv"
    cible.write_text("\n".join(lignes), encoding="utf-8")
    with pytest.raises(ImportRefuse, match="l ecart est l attente"):
        importer(cible, "test", _campagne_synthetique())


# --------------------------------------------------------------------------
# 7 · 🔴 Les trois artefacts couvrent EXACTEMENT les mêmes profils
# --------------------------------------------------------------------------


def test_la_liste_des_profils_n_est_PAS_triplee() -> None:
    """🔴 Elle l'était, et elle avait DÉJÀ divergé.

    `distributor` figurait dans les deux pages rendues et manquait à l'artefact
    archivé — or c'est l'un des deux rôles où NeoMundi ne documente AUCUNE
    exigence. ⚠ Le profil le moins flatteur était celui sans contrepartie
    archivée : le défaut jouait dans le sens qui nous arrange.
    """
    for nom in ("simuler_economie", "rendre_simulateur", "rendre_calculateur"):
        source = (RACINE / "scripts" / f"{nom}.py").read_text(encoding="utf-8")
        assert "from neomundi_coverage.profils import" in source, nom
        assert "PROFILS: tuple[tuple[str, str, date]" not in source, (
            f"{nom} redéclare une liste locale de profils"
        )


def test_les_TROIS_artefacts_couvrent_le_MEME_ensemble_de_profils() -> None:
    """⚠ Le contrôle qui aurait attrapé la divergence le jour où elle est née."""
    import re

    from neomundi_coverage.profils import PROFILS, cle, libelle

    attendus_cle = {cle(*p) for p in PROFILS}
    attendus_libelle = {libelle(*p) for p in PROFILS}
    assert len(PROFILS) == 8

    resultats = json.loads(
        (RACINE / "economie" / "resultats" / "2026-12-01" / "resultats.json").read_text(
            encoding="utf-8"
        )
    )
    assert {r["profil"] for r in resultats["resultats"]} == attendus_libelle
    assert len(resultats["resultats"]) == len(PROFILS) * 3

    calculateur = (RACINE / "simulateur" / "prive" / "calculateur.html").read_text(
        encoding="utf-8"
    )
    charge = json.loads(
        re.search(r"const D = (\{.*?\});\n", calculateur, re.DOTALL).group(1)
    )
    assert {p["cle"] for p in charge["profils"]} == attendus_cle

    page = (RACINE / "simulateur" / "prive" / "index.html").read_text(
        encoding="utf-8"
    )
    for profil in PROFILS:
        assert profil[0] in page, f"{profil[0]} absent de la page de lecture"
    assert "distributor" in page


def test_un_decompte_de_profils_n_est_JAMAIS_ecrit_en_dur() -> None:
    """🔴 « sept profils » est redevenu faux au premier profil ajouté.

    ⚠ Un décompte dans la prose est un FAIT dans la prose, et il ne se met pas
    à jour tout seul.
    """
    source = (RACINE / "scripts" / "simuler_economie.py").read_text(encoding="utf-8")
    for en_dur in ("sept profils", "huit profils", "7 profils x", "8 profils x"):
        assert en_dur not in source, f"décompte écrit en dur : {en_dur!r}"
    assert "{len(PROFILS)} profils" in source


def test_un_role_INCONNU_du_referentiel_est_REFUSE() -> None:
    """🔴 Un périmètre vide rendrait zéro, et zéro se lit comme un RÉSULTAT."""
    from neomundi_coverage.profils import ProfilRefuse
    from neomundi_coverage.profils import verifier as verifier_profils

    exigences = charger_exigences(CORPUS)
    verifier_profils(exigences.roles, exigences.categories)  # passe
    with pytest.raises(ProfilRefuse, match="zero se lit comme un"):
        verifier_profils({"provider"}, exigences.categories)
    with pytest.raises(ProfilRefuse, match="categorie"):
        verifier_profils(exigences.roles, {"gpai"})


def test_un_profil_SANS_couverture_rend_zero_dans_les_TROIS_scenarios() -> None:
    """🟢 Propriété importante : aucun scénario ne FABRIQUE une économie là où
    il n'y a pas de couverture.

    Mesuré sur `importer` : 0 exigence couverte, 2 non couvertes, 1 hors portée
    technique — résiduel égal à la référence, donc gain nul, prudent comme
    optimiste. ⚠ Si l'optimiste rendait un gain ici, il agirait sur
    l'annonce et non sur le gain.
    """
    resultats = json.loads(
        (RACINE / "economie" / "resultats" / "2026-12-01" / "resultats.json").read_text(
            encoding="utf-8"
        )
    )
    for role in ("importer", "distributor"):
        lignes = [r for r in resultats["resultats"] if r["role"] == role]
        assert len(lignes) == 3, role
        assert all(
            r["2_couverture_ventilee"]["entierement_couvertes"] == 0 for r in lignes
        )
        assert all(r["5_heures_economisees_h"]["valeur"] == 0.0 for r in lignes), (
            f"{role} annonce une economie sans couverture"
        )
        # 🔴 Et le temps de référence, lui, n'est PAS nul : le travail existe,
        # c'est NeoMundi qui ne l'allège pas.
        references = [r["3_temps_sans_neomundi_h"]["valeur"] for r in lignes]
        assert all(x > 0 for x in references), role
        # ⚠ Le zéro n'est pas une branche morte : les trois scénarios font bien
        # VARIER le temps de référence — et le gain reste zéro quand même.
        assert len(set(references)) == 3, references
        residuels = [r["4_temps_residuel_h"]["valeur"] for r in lignes]
        assert residuels == references, (
            f"{role} : le résiduel devrait égaler la référence sans couverture"
        )


# --------------------------------------------------------------------------
# 8 · 🔴 La page de lecture ne montre JAMAIS un scénario sans sa fourchette
# --------------------------------------------------------------------------


def test_la_page_de_lecture_montre_les_TROIS_scenarios() -> None:
    """🔴 Défaut de PRÉSENTATION, pas de modèle.

    La page annonçait **93,03 h** et ne nommait jamais `prudent` ni
    `optimiste` : zéro occurrence des deux, alors que l'étendue honnête va de
    **14,75 h à 233,43 h** — un facteur 16. ⚠ Un seul nombre se lit comme bien
    plus solide qu'il n'est, et c'est exactement ce que
    `REFUS-SIMULE-PRESENTE-COMME-EXPERIMENTAL` garde.
    """
    page = (RACINE / "simulateur" / "prive" / "index.html").read_text(
        encoding="utf-8"
    )
    from neomundi_coverage.profils import PROFILS

    for scenario in ("prudent", "median", "optimiste"):
        assert page.count(scenario) >= len(PROFILS), (
            f"{scenario} n'apparaît pas sur les {len(PROFILS)} fiches"
        )
    assert page.count("trois scénarios") == len(PROFILS)
    # Les deux bornes du profil de référence sont bien écrites.
    assert "14,75" in page
    assert "233,43" in page
    # 🔴 Et la page dit POURQUOI l'écart est l'information.
    assert page.count("l’apparence d’une mesure") == len(PROFILS)
    assert "l’écart entre les scénarios est l’information" in page


def test_le_nom_du_scenario_affiche_n_est_PAS_un_repli_ecrit_en_dur() -> None:
    """⚠ Mon premier jet écrivait « médian » en repli : un `--jeu prudent`
    aurait rendu une page annonçant le mauvais scénario.

    Contre-épreuve faite — avec `--jeu prudent`, les 8 fiches disent bien
    `prudent` et aucune ne dit `median`.
    """
    source = (RACINE / "scripts" / "rendre_simulateur.py").read_text(
        encoding="utf-8"
    )
    assert 'payload.get("jeu_affiche"' not in source
    assert 'contenu["jeu_affiche"] = arguments.jeu' in source


def test_un_profil_a_economie_NULLE_le_dit_sans_ambiguite() -> None:
    """🟢 Trois profils rendent zéro dans les trois scénarios, et la page dit
    que ce n'est PAS un défaut du modèle.

    ⚠ Un « 0,0 h » nu se lirait comme une panne. Ici il se lit comme ce qu'il
    est : sans couverture, il n'y a rien à économiser.
    """
    page = (RACINE / "simulateur" / "prive" / "index.html").read_text(
        encoding="utf-8"
    )
    assert page.count("zéro dans les trois") == 3
    assert "aucun scénario ne doit en fabriquer" in page
