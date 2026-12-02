"""`E6` — le dispositif expérimental, éprouvé avant qu'un humain y entre.

## 🔴 Les cinq démonstrations que la mission exige

1. une campagne **synthétique** traverse le dispositif **complet** sans acquérir
   le statut de mesure réelle ;
2. une future campagne **humaine recevable** s'intègre **sans modification
   architecturale** ;
3. une campagne **incomplète ou incohérente** est refusée, ou explicitement
   dégradée ;
4. les résultats restent **reproductibles et traçables** ;
5. les invariants `E1` à `E5` sont **préservés**.

## ⚠ Pourquoi la campagne de terrain vit dans un répertoire TEMPORAIRE

La démonstration 2 exige une campagne `nature: terrain`. 🔴 L'écrire dans le
dépôt créerait exactement la fausse mesure que tout ce lot existe pour empêcher :
un artefact versionné déclarant `terrain` sur des durées **inventées**.

Elle est donc bâtie en `tmp_path`, détruite à la fin du test, et le dépôt ne
porte **aucun** artefact de terrain. Le test prouve que le **chemin** fonctionne ;
il ne laisse derrière lui aucune affirmation sur la réalité.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from typing import Any

import pytest

from neomundi_coverage.campagne import (
    CRITERES_DE_QUALITE,
    FACTEURS_DE_BIAIS,
    NATURES,
    ORDRES_DES_BRAS,
    PARTICIPANTS_MINIMUM,
    PLAFOND_PAR_NATURE,
    Campagne,
    CampagneRefusee,
    Participant,
    charger,
    depuis_declaration,
)
from neomundi_coverage.economie import ETATS
from neomundi_coverage.restitution import (
    NIVEAUX_DE_QUALIFICATION,
    NIVEAUX_HORS_PORTEE,
    RestitutionRefusee,
    assembler,
    niveau_de_qualification,
)

RACINE = Path(__file__).resolve().parents[1]
SYNTH = (
    RACINE
    / "experimentation"
    / "campagnes"
    / "2026-12-02"
    / "CAMP-SYNTH-2026-12-02.json"
)
GRILLE = RACINE / "tests" / "grilles" / "grille-synthetique-pour-eprouver-l-import.csv"
PROTOCOLE = RACINE / "experimentation" / "PROTOCOLE_COMPARATIF.md"
CONTRAT = RACINE / "contrat-restitution" / "neomundi.restitution-1.contrat.json"
DIAGNOSTICS = RACINE / "diagnostic" / "resultats" / "2026-12-02" / "diagnostics.json"
RESTITUTIONS = RACINE / "restitution" / "2026-12-02" / "restitutions.json"


def _script(nom: str) -> Any:
    """Charger un script du dépôt comme module, sans l'installer."""
    specification = importlib.util.spec_from_file_location(
        nom, RACINE / "scripts" / f"{nom}.py"
    )
    assert specification and specification.loader
    module = importlib.util.module_from_spec(specification)
    sys.modules[nom] = module
    specification.loader.exec_module(module)
    return module


def _participant(suffixe: str = "1", **remplacements: Any) -> Participant:
    base: dict[str, Any] = {
        "identifiant": f"role-test-{suffixe}",
        "profil": "consultant_conformite",
        "competence": "confirme",
        "connaissait_deja_neomundi": False,
        "connaissait_deja_le_referentiel": False,
    }
    base.update(remplacements)
    return Participant(**base)


def _campagne(**remplacements: Any) -> Campagne:
    """Une campagne de TERRAIN **recevable** — tous les biais déclarés."""
    base: dict[str, Any] = {
        "identifiant": "CAMP-TEST",
        "nature": "terrain",
        "referentiel": "eu-ai-act/2026-07-27",
        "taches": ("TACHE-COLLECTE", "TACHE-STRUCTURATION"),
        "exigences": ("AIA-ART72-1", "AIA-ANNEXIV-9", "AIA-ART11"),
        "participants": (_participant("1"), _participant("2", profil="juriste")),
        "ordre_des_bras": "contrebalance",
        "criteres_de_qualite": CRITERES_DE_QUALITE,
        "ouverte_le": "2026-12-01",
        "clos_le": "2026-12-02",
        "latence_entre_bras_h": 24.0,
        "biais_declares": dict.fromkeys(FACTEURS_DE_BIAIS, "maitrise, pour l epreuve"),
        "exclusions": ("le temps d installation",),
    }
    base.update(remplacements)
    return Campagne(**base)


# ================================================== 1. le contrat de la campagne
def test_les_domaines_de_la_campagne_sont_FERMES() -> None:
    """⚠ Quatre domaines fermés, et un hors-domaine est refusé — pas corrigé."""
    with pytest.raises(CampagneRefusee, match="nature"):
        _campagne(nature="pilote")
    with pytest.raises(CampagneRefusee, match="ordre_des_bras"):
        _campagne(ordre_des_bras="au_hasard")
    with pytest.raises(CampagneRefusee, match="critere"):
        _campagne(criteres_de_qualite=("joli_livrable",))
    with pytest.raises(CampagneRefusee, match="biais"):
        _campagne(biais_declares={"la_lune": "pleine"})
    with pytest.raises(CampagneRefusee, match="profil"):
        _participant(profil="stagiaire")
    with pytest.raises(CampagneRefusee, match="competence"):
        _participant(competence="expert_mondial")
    assert set(NATURES) == {"synthetique", "terrain"}
    assert "contrebalance" in ORDRES_DES_BRAS


def test_un_participant_ne_porte_JAMAIS_une_identite() -> None:
    """🔴 Une grille et une campagne peuvent circuler ; une identité non."""
    with pytest.raises(CampagneRefusee, match=r"espace|identite"):
        _participant(identifiant="Jean Dupont")
    with pytest.raises(CampagneRefusee, match=r"caracteres|role"):
        _participant(identifiant="x" * 40)


def test_les_booleens_de_biais_n_ont_AUCUN_defaut() -> None:
    """🔴 Un défaut à `false` déclarerait **à la place** du participant.

    ⚠ Et il irait dans le sens qui **flatte** la mesure : « ne connaissait pas
    NeoMundi » rend le gain plus crédible. C'est exactement le genre de défaut
    qu'on ne remarque jamais, parce qu'il va dans le sens qu'on espère.
    """
    declaration = json.loads(SYNTH.read_text(encoding="utf-8"))
    sans = json.loads(json.dumps(declaration))
    del sans["participants"][0]["connaissait_deja_neomundi"]
    with pytest.raises(CampagneRefusee, match="connaissait_deja_neomundi"):
        depuis_declaration(sans)


def test_une_declaration_INCOMPLETE_est_refusee_en_NOMMANT_ce_qui_manque() -> None:
    """🔴 Chacune des sept clefs est une **condition**, pas un ornement."""
    declaration = json.loads(SYNTH.read_text(encoding="utf-8"))
    for clef in (
        "nature",
        "referentiel",
        "taches",
        "participants",
        "ordre_des_bras",
        "criteres_de_qualite",
        "ouverte_le",
    ):
        amputee = json.loads(json.dumps(declaration))
        del amputee[clef]
        with pytest.raises(CampagneRefusee, match=clef):
            depuis_declaration(amputee)


def test_une_clef_INCONNUE_est_refusee_et_non_ignoree() -> None:
    """⚠ Une clef ignorée fait croire qu'elle agit.

    🔴 C'est exactement le défaut qu'avaient `ordre_des_bras`,
    `elements_attendus` et `elements_produits` dans la grille d'import : exigés
    par le domaine fermé, puis jamais relus.
    """
    declaration = json.loads(SYNTH.read_text(encoding="utf-8"))
    declaration["taux_de_reussite_espere"] = 0.9
    with pytest.raises(CampagneRefusee, match="taux_de_reussite_espere"):
        depuis_declaration(declaration)


def test_une_campagne_qui_se_ferme_AVANT_de_s_ouvrir_est_refusee() -> None:
    """⚠ Elle signale une saisie, pas une expérience."""
    with pytest.raises(CampagneRefusee, match="avant de s ouvrir"):
        _campagne(ouverte_le="2026-12-02", clos_le="2026-12-01")


# ===================================== 2. la recevabilité, DÉRIVÉE et graduée
def test_une_campagne_COMPLETE_est_recevable() -> None:
    """🟢 Le cas de référence : sans lui, les refus ne démontrent rien."""
    verdict, raisons = _campagne().recevabilite()
    assert verdict == "recevable", raisons
    assert raisons == ()


def test_un_SEUL_participant_rend_IRRECEVABLE() -> None:
    """🔴 Les séances d'une seule personne mesurent **cette** personne.

    ⚠ À ne pas confondre avec le minimum de **séances**, qui borne les
    répétitions. Trois séances d'une personne satisfont l'étendue et non la
    pluralité — deux questions, deux bornes.
    """
    verdict, raisons = _campagne(participants=(_participant("seul"),)).recevabilite()
    assert verdict == "irrecevable"
    assert any("participant" in r for r in raisons)
    assert PARTICIPANTS_MINIMUM == 2


def test_un_ordre_NON_contrebalance_DEGRADE_et_nomme_le_SENS_du_biais() -> None:
    """⚠ Dégradée, pas refusée — et le sens du biais est dit.

    🔴 La refuser gaspillerait une donnée rare ; l'accepter en silence
    fausserait tout ce qui en découle. Elle entre donc, et son affaiblissement
    voyage avec elle.
    """
    verdict, raisons = _campagne(ordre_des_bras="assiste_d_abord").recevabilite()
    assert verdict == "degradee"
    assert any("SURESTIME" in r for r in raisons)

    verdict, raisons = _campagne(ordre_des_bras="manuel_d_abord").recevabilite()
    assert verdict == "degradee"
    # 🔴 Le sens OPPOSE pour l autre ordre : un biais sans sens ne se corrige pas.
    assert any("SOUS-ESTIME" in r for r in raisons)


def test_les_quatre_autres_affaiblissements_DEGRADENT_chacun() -> None:
    """Chaque condition manquante dégrade, et dit laquelle."""
    cas = (
        ({"clos_le": None}, "NON CLOSE"),
        ({"exigences": ()}, "SELECTION"),
        ({"biais_declares": {}}, "non declare"),
        ({"latence_entre_bras_h": None}, "FATIGUE"),
        (
            {
                "participants": (
                    _participant("1", connaissait_deja_neomundi=True),
                    _participant("2", connaissait_deja_neomundi=True),
                )
            },
            "client median",
        ),
    )
    for remplacement, attendu in cas:
        verdict, raisons = _campagne(**remplacement).recevabilite()
        assert verdict == "degradee", (remplacement, verdict)
        assert any(attendu in r for r in raisons), (attendu, raisons)


def test_la_recevabilite_est_DERIVEE_et_ne_se_declare_PAS() -> None:
    """🔴 Une campagne qui porterait son verdict pourrait se déclarer recevable.

    ⚠ Et la seule chose qu'un verdict déclaré mesure, c'est l'optimisme de celui
    qui le déclare.
    """
    declaration = json.loads(SYNTH.read_text(encoding="utf-8"))
    declaration["recevabilite"] = "recevable"
    with pytest.raises(CampagneRefusee, match="recevabilite"):
        depuis_declaration(declaration)


# ============================ 3. la NATURE plafonne — le garde-fou du lot
def test_une_campagne_SYNTHETIQUE_plafonne_a_simule() -> None:
    """🔴 Le défaut le plus grave trouvé par ce lot, et il était antérieur.

    Sans ce plafond, l'import tamponnait `mesure` sur les durées **inventées**
    de la grille d'épreuve, au seul vu du nombre de séances. Trois séances
    inventées produisaient un état qui garantit *« chronométré, avec protocole
    et au moins trois répétitions »*.

    ⚠ Le décompte de séances mesure l'**étendue** ; il ne dit rien de la
    **provenance** des nombres.
    """
    assert PLAFOND_PAR_NATURE == {"synthetique": "simule", "terrain": "mesure"}
    synthetique = charger(SYNTH)
    assert synthetique.nature == "synthetique"
    assert synthetique.plafond_d_etat() == "simule"
    assert "SYNTHETIQUE" in synthetique.pourquoi_ce_plafond()
    # 🔴 Et `simule`, pas `estime` : `estime` est un dire d expert dont une
    # personne repond. Personne ne repond d un nombre d epreuve.
    assert ETATS.index("simule") < ETATS.index("estime")

    assert _campagne().plafond_d_etat() == "mesure"


def test_1_une_campagne_SYNTHETIQUE_traverse_TOUT_sans_devenir_une_mesure() -> None:
    """🟢 **Démonstration 1.** Le dispositif complet, de bout en bout.

    Déclaration → import → proposition d'intégration. 🔴 Et à la fin, le
    catalogue est **refusé** : aucune durée synthétique n'y entre.
    """
    campagne = charger(SYNTH)
    importeur = _script("importer_grille_c06")
    document = importeur.importer(GRILLE, "epreuve", campagne)

    # a. l import plafonne TOUS les etats a `simule`.
    assert {m["etat"] for m in document["mesures"]} == {"simule"}
    assert document["schema_version"] == 2
    assert document["campagne"]["nature"] == "synthetique"

    # b. l integration REFUSE chaque couple, en nommant la nature.
    from neomundi_coverage.economie import charger_catalogue

    integrateur = _script("integrer_mesures_au_catalogue")
    catalogue = charger_catalogue(RACINE / "economie" / "taches" / "2026-12-01")
    proposition = integrateur.proposer(document, catalogue)
    assert proposition["bascules"] == []
    assert len(proposition["refus"]) == 4
    assert all("simule" in r["raison"] for r in proposition["refus"])
    assert all("SYNTHETIQUE" in r["raison"] for r in proposition["refus"])

    # c. et les SEPT taches du catalogue restent inchangees.
    assert len(proposition["taches_INCHANGEES"]) == 7


def test_le_catalogue_du_depot_n_a_AUCUNE_duree_mesuree() -> None:
    """🔴 La contre-épreuve à l'échelle du dépôt.

    ⚠ Si une seule durée du catalogue portait `mesure`, elle viendrait
    forcément d'une campagne qui n'existe pas — et ce contrôle est le seul qui
    le dirait sans qu'on ait à relire le fichier.
    """
    from neomundi_coverage.economie import charger_catalogue

    for version in sorted(
        (RACINE / "economie" / "taches").iterdir(), key=lambda d: d.as_posix()
    ):
        catalogue = charger_catalogue(version)
        for tache in catalogue.taches:
            assert set(tache.etats.values()) == {"estime"}, (
                version.name,
                tache.identifiant,
                tache.etats,
            )


# ======================= 2. une campagne HUMAINE recevable s'intègre, sans rien casser
def test_2_une_campagne_de_TERRAIN_recevable_s_integre_SANS_rien_modifier(
    tmp_path: Path,
) -> None:
    """🟢 **Démonstration 2.** Le chemin complet d'une mesure humaine.

    🔴 La campagne et la grille sont bâties dans un répertoire **temporaire** :
    écrire un artefact `nature: terrain` dans le dépôt créerait exactement la
    fausse mesure que ce lot existe pour empêcher.

    ⚠ Et « sans modification architecturale » n'est pas une opinion : le test
    n'importe **aucun** module nouveau, n'écrit dans **aucun** chemin du dépôt,
    et le moteur économique lit la nouvelle version de catalogue par le même
    appel qu'avant.
    """
    campagne_json = tmp_path / "CAMP-TERRAIN-TEST.json"
    campagne_json.write_text(
        json.dumps(
            {
                "campagne": "CAMP-TERRAIN-TEST",
                "nature": "terrain",
                "referentiel": "eu-ai-act/2026-07-27",
                "taches": ["TACHE-COLLECTE"],
                "exigences": ["AIA-ART72-1", "AIA-ANNEXIV-9", "AIA-ART11"],
                "participants": [
                    {
                        "role": "role-conf-1",
                        "profil": "consultant_conformite",
                        "competence": "confirme",
                        "connaissait_deja_neomundi": False,
                        "connaissait_deja_le_referentiel": True,
                    },
                    {
                        "role": "role-conf-2",
                        "profil": "juriste",
                        "competence": "senior",
                        "connaissait_deja_neomundi": False,
                        "connaissait_deja_le_referentiel": True,
                    },
                ],
                "ordre_des_bras": "contrebalance",
                "criteres_de_qualite": list(CRITERES_DE_QUALITE),
                "ouverte_le": "2026-12-01",
                "clos_le": "2026-12-02",
                "latence_entre_bras_h": 24.0,
                "biais_declares": dict.fromkeys(FACTEURS_DE_BIAIS, "maitrise pour l epreuve"),
                "exclusions": ["le temps d installation"],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    campagne = charger(campagne_json)
    assert campagne.recevabilite()[0] == "recevable"
    assert campagne.plafond_d_etat() == "mesure"

    entete = (
        "date,operateur,exigence,tache,bras,unite,exigences_du_perimetre,"
        "humain_actif_min,ecoule_min,machine_s,equivalence_tenue,"
        "elements_attendus,elements_produits,ordre_des_bras,incident,remarque"
    )
    lignes = [entete]
    for jour, (manuel, assiste) in enumerate(
        ((180, 60), (175, 58), (190, 64)), start=1
    ):
        for bras, duree in (("manuel", manuel), ("assiste", assiste)):
            lignes.append(
                f"2026-12-0{jour},role-conf-{1 + jour % 2},AIA-ART72-1,"
                f"TACHE-COLLECTE,{bras},par_exigence,,{duree},{duree + 10},,"
                f"oui,6,6,contrebalance,,"
            )
    grille = tmp_path / "grille-terrain.csv"
    grille.write_text("\n".join(lignes) + "\n", encoding="utf-8")

    importeur = _script("importer_grille_c06")
    document = importeur.importer(grille, "epreuve de chemin", campagne)
    assert {m["etat"] for m in document["mesures"]} == {"mesure"}
    assert document["couples_plafonnes_par_la_nature"] == []

    from neomundi_coverage.economie import charger_catalogue

    integrateur = _script("integrer_mesures_au_catalogue")
    depart = RACINE / "economie" / "taches" / "2026-12-01"
    catalogue = charger_catalogue(depart)
    proposition = integrateur.proposer(document, catalogue)

    assert len(proposition["bascules"]) == 1
    bascule = proposition["bascules"][0]
    assert bascule["tache"] == "TACHE-COLLECTE"
    assert bascule["reference_h"]["etat_avant"] == "estime"
    assert bascule["reference_h"]["etat_apres"] == "mesure"
    assert bascule["residuel_total_h"]["etat_apres"] == "mesure"
    # 🔴 Le residuel PARTIEL reste `estime` : rien ne l a mesure, et le deduire
    # du total serait une extrapolation non declaree.
    assert bascule["residuel_partiel_h"]["etat_apres"] == "estime"
    # ⚠ Et les SIX autres taches restent entierement `estime`, duree par duree.
    assert len(proposition["taches_INCHANGEES"]) == 6

    # Le catalogue NOUVEAU s ecrit dans le temporaire, et le moteur le lit par
    # le MEME appel. 🔴 C est cela, « sans modification architecturale ».
    sortie = integrateur.ecrire(
        proposition, depart, tmp_path / "2099-01-01", Path(grille)
    )
    relu = charger_catalogue(sortie.parent)
    collecte = next(t for t in relu.taches if t.identifiant == "TACHE-COLLECTE")
    assert collecte.etats["reference"] == "mesure"
    assert collecte.etats["residuel_total"] == "mesure"
    assert collecte.etats["residuel_partiel"] == "estime"
    assert collecte.reference_h == pytest.approx(3.0, abs=0.02)

    # 🟢 Et la provenance voyage : le resultat est rejouable a l octet.
    brut = json.loads(sortie.read_text(encoding="utf-8"))
    provenance = brut["provenance_de_l_integration"]
    assert provenance["campagne"] == "CAMP-TERRAIN-TEST"
    assert provenance["nature_de_la_campagne"] == "terrain"
    assert len(provenance["artefact_sha256"]) == 64
    assert provenance["taches_basculees"] == ["TACHE-COLLECTE"]

    # 🔴 Et rien n a ete ecrit dans le DEPOT.
    assert not (RACINE / "economie" / "taches" / "2099-01-01").exists()


# ============================ 3. refusée ou explicitement dégradée
def test_3_une_campagne_INCOHERENTE_est_refusee_ou_DEGRADEE(tmp_path: Path) -> None:
    """🟢 **Démonstration 3.** Et les deux issues sont distinctes.

    ⚠ Refuser tout serait aussi faux que tout accepter : une condition
    indispensable manquante ne se compense pas, un affaiblissement se déclare.
    """
    # a. irrecevable : l import n ouvre meme pas la grille.
    irrecevable = _campagne(participants=(_participant("seul"),))
    importeur = _script("importer_grille_c06")
    with pytest.raises(importeur.ImportRefuse, match="IRRECEVABLE"):
        importeur.importer(GRILLE, "epreuve", irrecevable)

    # b. degradee : elle passe, et son affaiblissement VOYAGE.
    document = importeur.importer(GRILLE, "epreuve", charger(SYNTH))
    assert document["recevabilite_de_la_campagne"] == "degradee"
    assert any("DEGRADEE" in limite for limite in document["limites"])

    # c. une tache HORS du perimetre declare est refusee.
    hors = _campagne(taches=("TACHE-PRESENTATION",))
    with pytest.raises(importeur.ImportRefuse, match="HORS du perimetre"):
        importeur.importer(GRILLE, "epreuve", hors)


def test_3bis_les_trois_colonnes_jadis_IGNOREES_sont_desormais_lues(
    tmp_path: Path,
) -> None:
    """🔴 `ordre_des_bras`, `elements_attendus`, `elements_produits`.

    Exigés par le domaine fermé de la grille, puis **jamais relus** avant ce
    lot. ⚠ Une colonne exigée puis ignorée est pire qu'une colonne absente :
    elle fait croire à l'opérateur que l'information sert.
    """
    importeur = _script("importer_grille_c06")
    entete = (
        "date,operateur,exigence,tache,bras,unite,exigences_du_perimetre,"
        "humain_actif_min,ecoule_min,machine_s,equivalence_tenue,"
        "elements_attendus,elements_produits,ordre_des_bras,incident,remarque"
    )

    def _grille(ordre: str, attendus: str, produits: str) -> Path:
        chemin = tmp_path / f"g-{ordre}-{attendus}-{produits}.csv"
        chemin.write_text(
            f"{entete}\n2026-12-01,role-1,AIA-ART72-1,TACHE-COLLECTE,manuel,"
            f"par_exigence,,180,190,,oui,{attendus},{produits},{ordre},,\n",
            encoding="utf-8",
        )
        return chemin

    campagne = _campagne(ordre_des_bras="contrebalance")

    # a. un ordre hors domaine est REFUSE.
    with pytest.raises(importeur.ImportRefuse, match="ordre_des_bras"):
        importeur.importer(_grille("au_hasard", "6", "6"), "t", campagne)

    # b. une equivalence DEMENTIE par les decomptes est ECARTEE, pas refusee :
    #    la ligne est mauvaise, la grille ne l est pas.
    with pytest.raises(importeur.ImportRefuse, match="aucune ligne retenue"):
        importeur.importer(_grille("contrebalance", "6", "4"), "t", campagne)

    # c. et la meme ligne complete passe.
    document = importeur.importer(
        _grille("contrebalance", "6", "6"), "t", campagne
    )
    assert document["decomptes"]["lignes_retenues"] == 1
    assert document["mesures"][0]["etat"] == "declare"  # une seule seance


def test_un_residuel_SUPERIEUR_a_la_reference_est_refuse(tmp_path: Path) -> None:
    """⚠ La mesure dit l'**inverse** du modèle, et c'est un fait à lire.

    🔴 L'intégrer produirait une économie **négative** présentée comme un gain —
    et le simulateur n'a aucun moyen de distinguer un gain négatif d'une erreur
    de saisie.
    """
    campagne_json = tmp_path / "c.json"
    campagne_json.write_text(
        json.dumps(
            {
                "campagne": "CAMP-INVERSE",
                "nature": "terrain",
                "referentiel": "eu-ai-act/2026-07-27",
                "taches": ["TACHE-COLLECTE"],
                "participants": [
                    {
                        "role": f"role-{i}",
                        "profil": "ingenieur",
                        "competence": "senior",
                        "connaissait_deja_neomundi": False,
                        "connaissait_deja_le_referentiel": False,
                    }
                    for i in (1, 2)
                ],
                "ordre_des_bras": "contrebalance",
                "criteres_de_qualite": list(CRITERES_DE_QUALITE),
                "ouverte_le": "2026-12-01",
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    entete = (
        "date,operateur,exigence,tache,bras,unite,exigences_du_perimetre,"
        "humain_actif_min,ecoule_min,machine_s,equivalence_tenue,"
        "elements_attendus,elements_produits,ordre_des_bras,incident,remarque"
    )
    lignes = [entete]
    for jour in (1, 2, 3):
        # 🔴 L assiste est PLUS LENT que le manuel.
        for bras, duree in (("manuel", 60), ("assiste", 180)):
            lignes.append(
                f"2026-12-0{jour},role-{1 + jour % 2},AIA-ART72-1,"
                f"TACHE-COLLECTE,{bras},par_exigence,,{duree},{duree},,oui,"
                f"6,6,contrebalance,,"
            )
    grille = tmp_path / "g.csv"
    grille.write_text("\n".join(lignes) + "\n", encoding="utf-8")

    from neomundi_coverage.economie import charger_catalogue

    importeur = _script("importer_grille_c06")
    integrateur = _script("integrer_mesures_au_catalogue")
    document = importeur.importer(grille, "t", charger(campagne_json))
    proposition = integrateur.proposer(
        document, charger_catalogue(RACINE / "economie" / "taches" / "2026-12-01")
    )
    assert proposition["bascules"] == []
    assert any("INVERSE du modele" in r["raison"] for r in proposition["refus"])


def test_un_bras_SEUL_ne_s_integre_pas(tmp_path: Path) -> None:
    """🔴 Un `assiste` sans son `manuel` donne une **durée**, pas un **gain**.

    ⚠ L'écart se calculerait contre une **estimation**, et le résultat
    porterait l'état le plus faible des deux sans que personne le voie.
    """
    from neomundi_coverage.economie import charger_catalogue

    integrateur = _script("integrer_mesures_au_catalogue")
    document = {
        "campagne": {"campagne": "C", "nature": "terrain"},
        "recevabilite_de_la_campagne": "recevable",
        "mesures": [
            {
                "tache_assistee": "TACHE-COLLECTE",
                "bras": "assiste",
                "etat": "mesure",
                "mediane_s": 3600,
                "repetitions": 3,
            }
        ],
    }
    proposition = integrateur.proposer(
        document, charger_catalogue(RACINE / "economie" / "taches" / "2026-12-01")
    )
    assert proposition["bascules"] == []
    assert any("pas un GAIN" in r["raison"] for r in proposition["refus"])


def test_un_artefact_SANS_campagne_est_refuse_a_l_integration() -> None:
    """⚠ Un artefact d'avant `E6` n'en portait pas, et il doit être refusé.

    🔴 Ses durées existent, et rien ne dit dans quelles conditions : les
    intégrer reviendrait à nourrir le catalogue avec des nombres sans origine.
    """
    from neomundi_coverage.economie import charger_catalogue

    integrateur = _script("integrer_mesures_au_catalogue")
    with pytest.raises(integrateur.IntegrationRefusee, match="CAMPAGNE"):
        integrateur.proposer(
            {"mesures": []},
            charger_catalogue(RACINE / "economie" / "taches" / "2026-12-01"),
        )


# ========================= 4. reproductible et traçable
def test_4_la_provenance_voyage_de_la_grille_jusqu_au_catalogue() -> None:
    """🟢 **Démonstration 4.** Chaque octet est nommé et empreint.

    ⚠ Et l'empreinte est **recalculée** ici, pas relue depuis l'artefact : un
    artefact qui se vérifie lui-même ne vérifie rien.
    """
    import hashlib

    campagne = charger(SYNTH)
    assert campagne.provenance["fichier"] == SYNTH.name
    assert campagne.provenance["sha256"] == hashlib.sha256(
        SYNTH.read_bytes()
    ).hexdigest()

    importeur = _script("importer_grille_c06")
    document = importeur.importer(GRILLE, "epreuve", campagne)
    provenance = document["provenance"]
    assert provenance["grille_sha256"] == hashlib.sha256(
        GRILLE.read_bytes()
    ).hexdigest()
    assert provenance["campagne_sha256"] == campagne.provenance["sha256"]
    assert "N_ETABLIT_PAS" in " ".join(provenance)
    # 🔴 Et la provenance borne ce qu elle etablit : la reproductibilite, PAS
    # la veracite.
    assert "veracite" in provenance["ce_que_cette_provenance_N_ETABLIT_PAS"]


def test_4bis_l_artefact_de_restitution_se_REGENERE_a_l_identique() -> None:
    """Un rendu reproductible, ou ce n'est pas un artefact."""
    module = _script("assembler_restitution")
    assert module.main(["--verifier"]) == 0


# ========================= 5. le contrat de sortie
def test_la_restitution_porte_EXACTEMENT_six_blocs() -> None:
    """🔴 Exact, et non « au moins ».

    ⚠ Le bloc qui disparaît en silence est toujours celui des limites.
    """
    attendus = {
        "contrat",
        "version",
        "couverture_technique",
        "travail_restant",
        "heures_potentiellement_evitees",
        "economie",
        "hypotheses_et_limites",
        "niveau_de_qualification",
        "ce_que_ce_CONTRAT_N_AUTORISE_PAS",
    }
    diagnostics = json.loads(DIAGNOSTICS.read_text(encoding="utf-8"))
    rendu = assembler(
        diagnostic=diagnostics["diagnostics"][0], scenario="median"
    ).pour_restitution()
    assert set(rendu) == attendus, sorted(set(rendu) ^ attendus)


def test_le_niveau_de_qualification_est_le_MINIMUM_des_trois_axes() -> None:
    """🔴 Un chiffre ne vaut pas mieux que le plus faible maillon.

    ⚠ Et les axes **limitants** sortent avec lui : rendre le seul minimum
    ferait chercher la faiblesse au mauvais endroit.
    """
    # a. l economique limite, et la connaissance est plus haute.
    niveau, axes = niveau_de_qualification(
        etat_economique="simule",
        niveau_de_connaissance="inspecte",
        nature_de_campagne=None,
    )
    assert niveau == "simulation"
    assert axes["connaissance"] == "constat_inspecte"
    assert axes["axes_limitants"] == "economique"

    # b. une campagne SYNTHETIQUE abaisse, meme avec une economie mesuree.
    niveau, axes = niveau_de_qualification(
        etat_economique="mesure",
        niveau_de_connaissance="inspecte",
        nature_de_campagne="synthetique",
    )
    assert niveau == "simulation"
    assert axes["axes_limitants"] == "experimental"

    # c. l axe experimental est ABSENT sans campagne, et absent n est pas nul.
    niveau, axes = niveau_de_qualification(
        etat_economique="mesure",
        niveau_de_connaissance="inspecte",
        nature_de_campagne=None,
    )
    assert "experimental" not in axes
    assert niveau == "constat_inspecte"
    assert axes["axes_limitants"] == "connaissance"


def test_les_niveaux_HORS_PORTEE_sont_nommes_comme_tels() -> None:
    """⚠ Le domaine décrit ce que le contrat sait **porter**, pas ce que le
    dispositif sait **produire**."""
    assert set(NIVEAUX_HORS_PORTEE) == {"mesure_humaine", "valide_par_un_tiers"}
    for niveau in NIVEAUX_HORS_PORTEE:
        assert niveau in NIVEAUX_DE_QUALIFICATION
    document = json.loads(RESTITUTIONS.read_text(encoding="utf-8"))
    # 🔴 AUCUNE des restitutions publiees n atteint un niveau hors portee.
    assert set(document["decomptes"]["niveaux_atteints"]) == {"simulation"}
    assert document["decomptes"]["niveaux_HORS_PORTEE"] == list(NIVEAUX_HORS_PORTEE)


def test_la_restitution_REFUSE_un_diagnostic_incomplet() -> None:
    """⚠ Un bloc absent serait lu « cette organisation n'a rien », et non
    « nous ne le savons pas »."""
    diagnostics = json.loads(DIAGNOSTICS.read_text(encoding="utf-8"))
    ampute = {
        k: v for k, v in diagnostics["diagnostics"][0].items() if k != "inspection"
    }
    with pytest.raises(RestitutionRefusee, match="inspection"):
        assembler(diagnostic=ampute, scenario="median")
    with pytest.raises(RestitutionRefusee, match="scenario"):
        assembler(diagnostic=diagnostics["diagnostics"][0], scenario="heroique")


def test_le_contrat_DECLARE_et_le_module_portent_le_MEME_domaine() -> None:
    """🔴 Deux domaines fermés du même nom divergeraient.

    ⚠ Et le jour où ils divergent, l'un des deux a raison et personne ne sait
    lequel.
    """
    contrat = json.loads(CONTRAT.read_text(encoding="utf-8"))
    declare = contrat["niveau_de_qualification"]["domaine_ferme"]
    assert declare == list(NIVEAUX_DE_QUALIFICATION)
    hors = contrat["niveau_de_qualification"]["niveaux_HORS_PORTEE_au_2026-12-02"]
    assert set(hors) - {"pourquoi_les_nommer"} == set(NIVEAUX_HORS_PORTEE)
    assert len(contrat["refus_obligatoires"]) >= 8
    assert len(contrat["les_six_blocs"]) == 7  # six blocs + la regle


# ========================= 5bis. les invariants E1 a E5
def test_5_les_invariants_E1_a_E5_sont_PRESERVES() -> None:
    """🟢 **Démonstration 5.** Et chacun est vérifié à sa source.

    ⚠ Un invariant qu'on affirme préservé sans le mesurer est un invariant
    qu'on a cessé de tenir.
    """
    diagnostics = json.loads(DIAGNOSTICS.read_text(encoding="utf-8"))
    restitutions = json.loads(RESTITUTIONS.read_text(encoding="utf-8"))
    brut = RESTITUTIONS.read_text(encoding="utf-8")

    # `E1` — aucun pourcentage sans denominateur : la restitution porte le
    # denominateur a cote de chaque fourchette.
    for organisation in restitutions["restitutions"]:
        for rendu in organisation["par_scenario"].values():
            couverture = rendu["couverture_technique"]
            assert couverture["exigences_applicables"] > 0
            assert "denominateur" in couverture["pourquoi_ce_denominateur"]

    # `E2` — aucun decompte en prose : les limites ne portent pas de nombre
    # invente. Controle par la presence du mot `non_calculable` la ou il faut.
    for organisation in restitutions["restitutions"]:
        for rendu in organisation["par_scenario"].values():
            assert rendu["economie"]["prix_neomundi_eur"]["etat"] == "non_calculable"
            assert rendu["economie"]["roi"]["etat"] == "non_calculable"

    # `E3` — `REFUS-SECOND-CATALOGUE` : aucun identifiant `TOPO-` hors de la
    # matrice et de la jointure.
    assert "TOPO-" not in brut

    # `E4` — les trois absences ne se confondent pas : la restitution transporte
    # les reserves ET les contradictions, separement.
    for organisation in restitutions["restitutions"]:
        for rendu in organisation["par_scenario"].values():
            limites = rendu["hypotheses_et_limites"]
            assert "reserves_declaratives" in limites
            assert "contradictions_declaratives" in limites
            assert "desaccords_d_inspection" in limites

    # `E5` — les constats ECARTES voyagent avec leur raison : une exclusion
    # qu on ne voit pas est une couverture qu on surestime.
    ecartes = [
        rendu["hypotheses_et_limites"]["constats_ecartes"]
        for organisation in restitutions["restitutions"]
        for rendu in organisation["par_scenario"].values()
    ]
    assert all(e for e in ecartes), "aucun constat ecarte transporte"
    assert any("banc" in " ".join(e) or "sujet" in " ".join(e) for e in ecartes)

    # `E5` — et aucune heure n est `mesure`, nulle part.
    for diag in diagnostics["diagnostics"]:
        for scenario in diag["economie_par_scenario"].values():
            assert scenario["plancher_heures_evitees_etat"] == "simule"


def test_le_PROTOCOLE_est_utilisable_par_les_QUATRE_profils() -> None:
    """🔴 La mission le demande explicitement, et c'est contrôlable.

    ⚠ Un protocole qui ne nommerait qu'un profil laisserait les trois autres
    deviner ce qui les concerne.
    """
    brut = PROTOCOLE.read_text(encoding="utf-8")
    # ⚠ Le document est enroule a 80 colonnes : une expression peut etre coupee
    # par un saut de ligne, et un `in` sur le texte brut la manquerait. Chercher
    # une expression dans un texte enroule sans aplatir les espaces, c est
    # conclure a une absence qui n en est pas une.
    texte = " ".join(brut.replace("**", "").split())
    for profil in ("consultant", "juriste", "DPO", "ingénieur"):
        assert profil in texte, profil
    # Les sept facteurs de biais, et le SENS de chacun.
    assert texte.count("surestime") + texte.count("SURESTIME") >= 4
    assert texte.count("sous-estime") + texte.count("SOUS-ESTIME") >= 3
    # Les exclusions, les criteres de qualite, et les deux bornes.
    for attendu in (
        "installation",
        "formation",
        "3 minimum",
        "2 minimum",
        "contrebalance",
        "fausse mesure",
    ):
        assert attendu in texte, attendu
    # 🔴 Et ce que le protocole NE peut pas etablir.
    assert "ne peut pas établir" in texte
