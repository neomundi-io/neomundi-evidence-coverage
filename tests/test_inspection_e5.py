"""`E5` — le passage du **déclaré** à l'**inspecté**, éprouvé.

## 🔴 Ce que cette suite sépare, et pourquoi

Trois choses se ressemblent et ne sont pas la même :

1. **un résultat expérimental réel** — tiré d'octets versés avec leur
   provenance et leur empreinte, produits par une exécution contre la
   production. Les épreuves qui en dépendent portent `REEL` dans leur nom ;
2. **un test synthétique** — un `Constat` fabriqué ici pour atteindre un cas
   que les données réelles ne contiennent pas (une donnée périmée, un
   périmètre de campagne). Son identifiant porte `SYNTHETIQUE` ;
3. **une absence de donnée** — qui n'est ni l'un ni l'autre, et qui rend
   l'épreuve **NON TESTÉE** plutôt que verte.

⚠ Confondre 1 et 2 serait la faute que tout le lot existe pour empêcher : un
test qui passe sur un constat fabriqué ne démontre rien sur la production.
`test_la_FRONTIERE_reel_synthetique_est_explicite` contrôle cette règle
elle-même.
"""

from __future__ import annotations

import ast
import hashlib
import json
import re
from datetime import date
from pathlib import Path
from typing import Any

import pytest

from neomundi_coverage.applicabilite import charger as charger_exigences
from neomundi_coverage.applicabilite import perimetre
from neomundi_coverage.correspondances import charger as charger_rapprochement
from neomundi_coverage.diagnostic import (
    Champ,
    DiagnosticRefuse,
    depuis_reponses,
    vers_profil,
    vers_situation,
)
from neomundi_coverage.economie import calculer, charger_catalogue, charger_jeux
from neomundi_coverage.inspection import (
    ETENDUES,
    PERIMETRES,
    PERIMETRES_QUI_SURCLASSENT,
    SUJET_DU_BANC,
    VERDICTS,
    Constat,
    InspectionRefusee,
    fusionner,
    inspecter_dossier,
    inspecter_releves,
)
from neomundi_coverage.jointure import (
    BORNES,
    contribution_sous_situation,
    joindre,
)
from neomundi_coverage.registre_capacites import charger as charger_registre
from neomundi_coverage.topologies import charger as charger_matrice

RACINE = Path(__file__).resolve().parents[1]

#: 🔴 La date est DECLAREE, jamais lue sur l horloge : une epreuve qui lit
#: l heure devient rouge a minuit sans qu une ligne ne change.
DATE_DECLAREE = "2026-12-02"
RELEVES = RACINE / "inspection" / "releves-temoins"
DOSSIER = RACINE / "inspection" / "dossier-temoin" / "observations.json"
PROVENANCE_RELEVES = RELEVES / "PROVENANCE.json"
PROVENANCE_DOSSIER = DOSSIER.parent / "PROVENANCE.json"
RESULTATS = RACINE / "diagnostic" / "resultats" / "2026-12-02" / "diagnostics.json"
TACHES = RACINE / "economie" / "taches" / "2026-12-01"
HYPOTHESES = RACINE / "economie" / "hypotheses" / "2026-12-01"

#: ⚠ La même date que l'orchestration, et un **paramètre**. `date.today()`
#: ferait rougir cette suite au bout de 90 jours sans qu'aucune donnée ait
#: bougé — la péremption se teste en déplaçant la date, pas en attendant.
AUJOURD_HUI = date(2026, 12, 2)

SRC = "reponse SYNTHETIQUE d epreuve -- aucun client reel"


# ===================================================== le socle
@pytest.fixture(scope="module")
def socle() -> dict[str, Any]:
    corpus = RACINE / "corpus" / "eu-ai-act" / "2026-07-27"
    v1 = RACINE / "correspondances" / "eu-ai-act" / "2026-07-27" / "v1"
    registre = charger_registre()
    return {
        "exigences": charger_exigences(corpus),
        "matrice": charger_matrice(),
        "registre": registre,
        "rapprochement": charger_rapprochement(v1, corpus, registre),
        "catalogue": charger_catalogue(TACHES),
        "jeux": charger_jeux(HYPOTHESES),
    }


@pytest.fixture(scope="module")
def constats_reels(socle: dict[str, Any]) -> tuple[Constat, ...]:
    """🟢 REEL — les constats tirés des octets versés, avec leur empreinte."""
    return (
        *inspecter_releves(
            RELEVES,
            integrations=tuple(sorted(socle["matrice"].integrations)),
            date_declaree=DATE_DECLAREE,
        ),
        inspecter_dossier(
            DOSSIER, identifiant="eu-ai-act-v1-2026-11", date_declaree=DATE_DECLAREE
        ),
    )


def _declarer(
    socle: dict[str, Any],
    *,
    dossier: str = "indisponible",
    campagne: str = "indisponible",
    integrations: list[str] | None = None,
    artefacts: dict[str, str] | None = None,
) -> Any:
    reponses: dict[str, Any] = {
        "libelle": "epreuve",
        "role": {"valeur": "provider", "source": SRC},
        "categorie": {"valeur": "annex_iii_high_risk", "source": SRC},
        "date_d_evaluation": {"valeur": "2028-01-01", "source": SRC},
        "integrations": {
            "valeur": ["n8n"] if integrations is None else integrations,
            "source": SRC,
        },
        "campagne": {"valeur": campagne, "source": SRC},
        "dossier": {"valeur": dossier, "source": SRC},
    }
    if artefacts is not None:
        reponses["artefacts_du_client"] = artefacts
    return depuis_reponses(reponses, exigences=socle["exigences"], matrice=socle["matrice"])


def _constat_synthetique(**remplacements: Any) -> Constat:
    """SYNTHETIQUE — un constat fabriqué, et son libellé le **dit**."""
    base: dict[str, Any] = {
        "identifiant": "SYNTHETIQUE-DOSSIER",
        "source_visee": "dossier",
        "verdict": "observations_presentes",
        "perimetre": "dossier_client",
        "sujet": "dossier-de-l-epreuve",
        "date_du_constat": "2026-11-27",
        "provenance": {
            "fichier": "aucun -- constat FABRIQUE pour l epreuve",
            "sha256": "0" * 64,
            "quoi": "SYNTHETIQUE : ne demontre rien sur la production",
        },
        "etendue": "echantillon",
        "n_etablit_pas": ("🔴 SYNTHETIQUE : ne demontre rien sur la production.",),
    }
    base.update(remplacements)
    return Constat(**base)


# ================================================ 1. le contrat d'un constat
def test_un_constat_SANS_provenance_est_refuse() -> None:
    """🔴 Sans fichier ni empreinte, un « constat » est un dire.

    ⚠ Et un dire sans témoin est exactement ce que le niveau `declare`
    désigne déjà : accepter l'un sous le nom de l'autre détruirait la
    distinction que tout le lot construit.
    """
    for provenance in ({}, {"fichier": "x.json"}, {"sha256": "a" * 64}):
        with pytest.raises(InspectionRefusee, match="provenance"):
            _constat_synthetique(provenance=provenance)


def test_un_constat_SANS_limites_est_refuse() -> None:
    """🔴 `n_etablit_pas` est obligatoire et non vide.

    Un constat qui ne borne pas sa portée se lira comme une preuve de tout.
    """
    with pytest.raises(InspectionRefusee, match=r"n_etablit_pas|limite"):
        _constat_synthetique(n_etablit_pas=())


def test_un_constat_SANS_sujet_est_refuse() -> None:
    """🔴 Le trou corrigé le 2026-12-02 : `dossier_client` dit la **nature** du
    sujet, jamais son **identité**.

    Sans ce champ, le constat du dossier témoin s'appliquait aux six
    infrastructures synthétiques de la flotte — mesuré. C'est la même
    approximation que le périmètre empêche, un cran plus bas.
    """
    with pytest.raises(InspectionRefusee, match="sujet"):
        _constat_synthetique(sujet="  ")


def test_les_domaines_sont_FERMES() -> None:
    """⚠ Trois domaines fermés, et un hors-domaine est refusé — pas corrigé."""
    with pytest.raises(InspectionRefusee, match="perimetre"):
        _constat_synthetique(perimetre="chez_le_client_peut_etre")
    with pytest.raises(InspectionRefusee, match="verdict"):
        _constat_synthetique(verdict="ca_marche")
    with pytest.raises(InspectionRefusee, match="etendue"):
        _constat_synthetique(etendue="tout_l_historique")
    assert "banc_neomundi" in PERIMETRES
    assert "banc_neomundi" not in PERIMETRES_QUI_SURCLASSENT
    assert set(ETENDUES) == {"echantillon", "periode_declaree_par_la_route"}
    assert "indetermine" in VERDICTS


# ========================================= 2. REEL — ce que les relevés disent
def test_REEL_les_releves_sont_verses_avec_leur_empreinte() -> None:
    """🔴 La provenance d'abord : sans elle, ces octets ne valent rien.

    ⚠ Et l'empreinte est **recalculée** ici, pas relue depuis la fiche. Une
    fiche qui se vérifie elle-même ne vérifie rien.
    """
    fiche = json.loads(PROVENANCE_RELEVES.read_text(encoding="utf-8"))
    assert fiche["source"]["commit"]
    assert fiche["ce_que_ces_releves_N_ETABLISSENT_PAS"]
    for artefact in fiche["artefacts"]:
        octets = (RELEVES / artefact["fichier"]).read_bytes()
        assert hashlib.sha256(octets).hexdigest() == artefact["sha256"], artefact["fichier"]
    assert len(fiche["artefacts"]) == 20


def test_REEL_tous_les_constats_de_releve_sont_au_perimetre_du_BANC(
    constats_reels: tuple[Constat, ...],
) -> None:
    """🔴 Et le module le **lit** dans l'artefact, il ne le suppose pas.

    Chaque relevé porte `role: devrel-verify*` ou un compte de service. ⚠ Si
    un jour un relevé client arrivait là, le périmètre changerait **tout
    seul** — c'est la raison de le lire plutôt que de le coder.
    """
    de_releve = [c for c in constats_reels if c.source_visee == "connecteur"]
    assert de_releve, "aucun constat de releve : epreuve NON TESTEE"
    for constat in de_releve:
        assert constat.perimetre == "banc_neomundi", constat.identifiant
        assert constat.peut_surclasser is False
        assert constat.sujet == SUJET_DU_BANC


def test_REEL_les_trois_NON_IMPLICATIONS_sont_tenues_par_les_donnees(
    constats_reels: tuple[Constat, ...],
) -> None:
    """🔴 Les trois non-implications de la mission, chacune **mesurée**.

    ⚠ Ce ne sont pas des règles écrites dans le module : ce sont des faits que
    les relevés réels portent. Une règle peut être retirée d'un fichier ; un
    fait se constate à nouveau.
    """
    de_releve = [c for c in constats_reels if c.source_visee == "connecteur"]

    # 1. présente ⇒ active : NON. Une intégration sans aucun relevé réel.
    absences = [c for c in de_releve if c.verdict == "absence_constatee"]
    assert absences, (
        "aucune absence constatee : l epreuve de « presente n implique pas "
        "active » serait NON TESTEE"
    )

    # 2. active ⇒ observante : NON. Soumettre et se faire refuser.
    refus = [c for c in de_releve if (c.detail.get("phases_refusees") or 0) > 0]
    assert refus, "aucun refus releve : la non-implication 2 serait NON TESTEE"

    # 3. observante ⇒ toutes capacités : NON. Chaque constat le borne.
    observants = [c for c in de_releve if c.verdict == "exercee_pour_de_vrai"]
    assert observants
    for constat in observants:
        assert any(
            "capacite" in limite.lower() or "palier" in limite.lower()
            for limite in constat.n_etablit_pas
        ), constat.identifiant


def test_REEL_un_nom_de_FOURNISSEUR_ne_fait_pas_une_integration(
    socle: dict[str, Any], constats_reels: tuple[Constat, ...]
) -> None:
    """🔴 « Ne jamais déduire une intégration depuis un simple nom de
    fournisseur. »

    L'épreuve est structurelle : un constat de relevé vise la source
    `connecteur` et **aucun** ne peut surclasser quoi que ce soit. Il n'existe
    donc aucun chemin par lequel un nom lu dans un relevé devienne une
    intégration *du client*.
    """
    for constat in constats_reels:
        if constat.source_visee == "connecteur":
            assert not constat.peut_surclasser

    # ⚠ Et la contre-epreuve : la source `connecteur` du client reste derivee
    # de la MATRICE, par le nom qu il a lui-meme declare.
    declaree = _declarer(socle, integrations=["n8n"])
    fusion = fusionner(
        declaree,
        constats_reels,
        matrice=socle["matrice"],
        aujourd_hui=AUJOURD_HUI,
        artefacts_du_client={"dossier": "eu-ai-act-v1-2026-11"},
    )
    assert "connecteur" not in fusion.surclassees


def test_REEL_le_dossier_est_un_ECHANTILLON_et_jamais_une_periode() -> None:
    """🔴 `EVPACK-004`, là où il mord exactement.

    La clef `exhaustivite` du schéma du dossier est **absente** de la
    projection. Sans elle, rien n'établit que cet ensemble couvre un périmètre
    sur une durée — et le constat le dit dans ses limites, pas seulement dans
    un commentaire de code.
    """
    constat = inspecter_dossier(
        DOSSIER, identifiant="eu-ai-act-v1-2026-11", date_declaree=DATE_DECLAREE
    )
    assert constat.etendue == "echantillon"
    assert constat.detail["exhaustivite_declaree"] is None
    assert any("ÉCHANTILLON" in limite for limite in constat.n_etablit_pas)
    assert any("EVPACK-004" in limite for limite in constat.n_etablit_pas)
    # ⚠ Il porte le NOMBRE, qui est un fait, sans la PERIODE, qui n en est pas
    # un. Les deux horodatages bornent l echantillon ; ils ne le couvrent pas.
    assert constat.detail["observations"] == 248
    assert constat.detail["premier_horodatage"]
    assert constat.detail["dernier_horodatage"]


def test_REEL_le_dossier_ne_dit_RIEN_du_connecteur() -> None:
    """🔴 Zéro sur 248 : l'attribution n'est pas reprojetée.

    ⚠ C'est le fait qui interdit d'inspecter la source `connecteur` depuis un
    dossier. La déduire serait exactement le proxy supprimé le 2026-12-02.
    """
    constat = inspecter_dossier(
        DOSSIER, identifiant="eu-ai-act-v1-2026-11", date_declaree=DATE_DECLAREE
    )
    assert constat.detail["observations_attribuees_a_une_integration"] == 0
    assert any("connecteur" in limite for limite in constat.n_etablit_pas)


# ================================================== 3. la fusion, règle à règle
def test_un_constat_du_BANC_est_ECARTE_et_NOMME(
    socle: dict[str, Any], constats_reels: tuple[Constat, ...]
) -> None:
    """🔴 Écarté, et dit. Une exclusion qu'on ne voit pas est une couverture
    qu'on surestime.
    """
    declaree = _declarer(socle)
    fusion = fusionner(
        declaree,
        constats_reels,
        matrice=socle["matrice"],
        aujourd_hui=AUJOURD_HUI,
    )
    assert fusion.ecartes
    assert not fusion.surclassees
    assert any("banc" in e or "sujet" in e for e in fusion.ecartes)
    # ⚠ Et tous les constats restent JOINTS a la fusion : ecarte n est pas
    # supprime -- une exclusion silencieuse serait indiscernable d une absence.
    assert len(fusion.constats) == len(constats_reels)


def test_un_constat_sur_un_AUTRE_SUJET_est_ECARTE(socle: dict[str, Any]) -> None:
    """🔴 SYNTHETIQUE — le trou du 2026-12-02, en épreuve.

    Deux constats au **même périmètre** `dossier_client`, l'un sur le dossier
    du client, l'autre sur celui de quelqu'un d'autre. Le second ne doit rien
    changer.
    """
    mien = _constat_synthetique(sujet="le-mien", identifiant="SYNTH-MIEN")
    autre = _constat_synthetique(sujet="celui-d-un-autre", identifiant="SYNTH-AUTRE")
    declaree = _declarer(socle, dossier="inconnu")

    fusion = fusionner(
        declaree,
        (autre,),
        matrice=socle["matrice"],
        aujourd_hui=AUJOURD_HUI,
        artefacts_du_client={"dossier": "le-mien"},
    )
    assert not fusion.surclassees
    assert any("SYNTH-AUTRE" in e and "sujet" in e for e in fusion.ecartes)

    fusion = fusionner(
        declaree,
        (mien, autre),
        matrice=socle["matrice"],
        aujourd_hui=AUJOURD_HUI,
        artefacts_du_client={"dossier": "le-mien"},
    )
    assert fusion.surclassees == {"dossier": "SYNTH-MIEN"}


def test_SANS_artefacts_du_client_AUCUN_constat_ne_s_applique(
    socle: dict[str, Any],
) -> None:
    """🔴 Le bon défaut, et il est strict.

    ⚠ Un client dont on ne sait pas quels artefacts sont les siens ne reçoit
    aucun constat. Supposer qu'un dossier trouvé est le sien serait la faute
    symétrique de celle que le périmètre empêche.
    """
    constat = _constat_synthetique(sujet="un-dossier")
    declaree = _declarer(socle, dossier="inconnu")
    fusion = fusionner(declaree, (constat,), matrice=socle["matrice"], aujourd_hui=AUJOURD_HUI)
    assert not fusion.surclassees
    assert any("AUCUN" in e for e in fusion.ecartes)
    assert declaree.dossier.niveau == "declare"


def test_un_constat_PERIME_est_signale_et_non_applique(
    socle: dict[str, Any],
) -> None:
    """🔴 SYNTHETIQUE — et il **doit** l'être.

    ⚠ Les vingt relevés réels ont tous moins de sept jours : la péremption
    n'est pas atteignable sur les données réelles. Jouer sur `date.today()`
    pour l'atteindre ferait rougir la suite dans 90 jours sans qu'aucune
    donnée ait bougé. Le constat est donc fabriqué, et la date de référence
    est un paramètre.
    """
    vieux = _constat_synthetique(
        identifiant="SYNTH-VIEUX", sujet="le-mien", date_du_constat="2026-01-15"
    )
    declaree = _declarer(socle, dossier="inconnu")
    fusion = fusionner(
        declaree,
        (vieux,),
        matrice=socle["matrice"],
        aujourd_hui=AUJOURD_HUI,
        artefacts_du_client={"dossier": "le-mien"},
    )
    assert not fusion.surclassees
    assert fusion.perimes
    assert any("SYNTH-VIEUX" in p for p in fusion.perimes)
    # 🔴 Perime n est pas ECARTE : les deux raisons sont distinctes, et les
    # confondre ferait chercher la faute au mauvais endroit.
    assert not any("SYNTH-VIEUX" in e for e in fusion.ecartes)

    # ⚠ Contre-epreuve : au seuil ELARGI, le meme constat s applique. La
    # peremption est un parametre declare, pas une propriete du constat.
    large = fusionner(
        declaree,
        (vieux,),
        matrice=socle["matrice"],
        aujourd_hui=AUJOURD_HUI,
        artefacts_du_client={"dossier": "le-mien"},
        seuil_de_peremption_jours=400,
    )
    assert large.surclassees == {"dossier": "SYNTH-VIEUX"}


def test_un_seuil_de_peremption_NUL_est_refuse(socle: dict[str, Any]) -> None:
    """⚠ Un seuil nul périmerait tout constat dès sa production."""
    with pytest.raises(InspectionRefusee, match="seuil"):
        fusionner(
            _declarer(socle),
            (),
            matrice=socle["matrice"],
            aujourd_hui=AUJOURD_HUI,
            seuil_de_peremption_jours=0,
        )


def test_un_constat_qui_RESOUT_un_inconnu_fait_monter_a_inspecte(
    socle: dict[str, Any],
) -> None:
    """🟢 Le cas le plus utile au produit : le prospect ne sait pas, nous le
    disons.

    🔴 Et `inconnu` n'est **pas** une affirmation : le traiter comme un
    désaccord rendrait une fourchette là où un fait établi existe. La première
    version du module faisait exactement cette faute.
    """
    declaree = _declarer(socle, dossier="inconnu")
    assert "dossier" in vers_situation(declaree, socle["matrice"]).inconnues

    fusion = fusionner(
        declaree,
        (_constat_synthetique(sujet="le-mien"),),
        matrice=socle["matrice"],
        aujourd_hui=AUJOURD_HUI,
        artefacts_du_client={"dossier": "le-mien"},
    )
    assert fusion.surclassees["dossier"] == "SYNTHETIQUE-DOSSIER"
    assert fusion.declaration.dossier.niveau == "inspecte"
    assert fusion.declaration.dossier.temoin == "SYNTHETIQUE-DOSSIER"
    assert fusion.situation.sources["dossier"] == "disponible"
    # 🟢 Et la fourchette se REFERME : un inconnu resolu n est plus un inconnu.
    assert not fusion.situation.inconnues
    assert not fusion.contradictions


def test_un_constat_qui_CONFIRME_fait_monter_a_inspecte(
    socle: dict[str, Any],
) -> None:
    """🟢 Le client dit vrai, et nous pouvons désormais le dire autrement que
    sur sa parole."""
    declaree = _declarer(socle, dossier="disponible")
    fusion = fusionner(
        declaree,
        (_constat_synthetique(sujet="le-mien"),),
        matrice=socle["matrice"],
        aujourd_hui=AUJOURD_HUI,
        artefacts_du_client={"dossier": "le-mien"},
    )
    assert fusion.declaration.dossier.niveau == "inspecte"
    assert not fusion.contradictions


def test_un_constat_qui_CONTREDIT_ne_tranche_PAS(socle: dict[str, Any]) -> None:
    """🔴 « Préserver les contradictions entre déclarations et constats. »

    Le client affirme l'absence, le constat établit la présence. L'outil ne
    choisit pas : la source repasse en `inconnu` — donc en **fourchette** — et
    les deux versions sont conservées. Préférer l'une en silence effacerait
    soit la parole du client, soit un fait vérifiable.
    """
    declaree = _declarer(socle, dossier="indisponible")
    fusion = fusionner(
        declaree,
        (_constat_synthetique(sujet="le-mien"),),
        matrice=socle["matrice"],
        aujourd_hui=AUJOURD_HUI,
        artefacts_du_client={"dossier": "le-mien"},
    )
    # 🔴 PAS de montee : un desaccord n etablit rien.
    assert not fusion.surclassees
    assert fusion.declaration.dossier.niveau == "declare"
    # 🔴 Mais le temoin est CONSERVE, et la source devient inconnue.
    assert fusion.declaration.dossier.temoin == "SYNTHETIQUE-DOSSIER"
    assert fusion.situation.sources["dossier"] == "inconnu"
    assert "dossier" in fusion.situation.inconnues
    assert len(fusion.contradictions) == 1
    texte = fusion.contradictions[0]
    assert "indisponible" in texte and "disponible" in texte
    assert "CONSERV" in texte.upper()


def test_un_constat_d_ABSENCE_sur_le_client_confirme_une_absence(
    socle: dict[str, Any],
) -> None:
    """⚠ L'absence se constate aussi, et elle n'est pas l'ignorance.

    🔴 Trois absences ne se confondent pas : « constatée absente », « déclarée
    absente » et « inconnue ». La première est un fait.
    """
    absent = _constat_synthetique(
        identifiant="SYNTH-ABSENT",
        sujet="le-mien",
        verdict="absence_constatee",
        n_etablit_pas=("🔴 SYNTHETIQUE : absence CONSTATEE, non deduite.",),
    )
    declaree = _declarer(socle, dossier="inconnu")
    fusion = fusionner(
        declaree,
        (absent,),
        matrice=socle["matrice"],
        aujourd_hui=AUJOURD_HUI,
        artefacts_du_client={"dossier": "le-mien"},
    )
    assert fusion.declaration.dossier.niveau == "inspecte"
    assert fusion.situation.sources["dossier"] == "indisponible"
    assert "dossier" not in fusion.situation.inconnues


def test_un_verdict_INDETERMINE_ne_tranche_rien(socle: dict[str, Any]) -> None:
    """⚠ Une observation **partielle** ne conclut pas.

    🔴 Un constat qui ne sait pas doit laisser la source où elle était, et non
    la pousser dans un sens par défaut.
    """
    flou = _constat_synthetique(
        identifiant="SYNTH-FLOU",
        sujet="le-mien",
        verdict="indetermine",
        n_etablit_pas=("🔴 SYNTHETIQUE : rien de concluant.",),
    )
    declaree = _declarer(socle, dossier="inconnu")
    fusion = fusionner(
        declaree,
        (flou,),
        matrice=socle["matrice"],
        aujourd_hui=AUJOURD_HUI,
        artefacts_du_client={"dossier": "le-mien"},
    )
    assert not fusion.surclassees
    assert fusion.declaration.dossier.niveau == "declare"
    assert fusion.situation.sources["dossier"] == "inconnu"


def test_une_integration_EXERCEE_EN_BLANC_ne_TRANCHE_rien(
    socle: dict[str, Any],
) -> None:
    """🔴 `exercee_en_blanc` — un `dry_run` soumet **zéro** observation.

    ⚠ J'attendais d'abord que ce verdict fasse monter la source à `inspecte`
    en l'établissant **indisponible**. Le module refuse, et il a raison :
    exercer à blanc ne prouve ni la présence ni l'absence d'une campagne — le
    `dry_run` n'a simplement rien tenté. Le confondre avec `absence_constatee`
    inventerait un fait négatif.

    🔴 Le constat est donc **écarté**, et son verdict est **nommé** dans la
    raison : `exercee_en_blanc` et `indetermine` ne concluent ni l'un ni
    l'autre, mais la restitution doit pouvoir les distinguer.
    """
    blanc = _constat_synthetique(
        identifiant="SYNTH-BLANC",
        source_visee="campagne",
        sujet="ma-campagne",
        perimetre="campagne_client",
        verdict="exercee_en_blanc",
        n_etablit_pas=("🔴 SYNTHETIQUE : exercee a blanc, zero observation.",),
    )
    declaree = _declarer(socle, campagne="inconnu")
    fusion = fusionner(
        declaree,
        (blanc,),
        matrice=socle["matrice"],
        aujourd_hui=AUJOURD_HUI,
        artefacts_du_client={"campagne": "ma-campagne"},
    )
    assert not fusion.surclassees
    assert fusion.declaration.campagne.niveau == "declare"
    assert fusion.situation.sources["campagne"] == "inconnu"
    assert any("SYNTH-BLANC" in e and "exercee_en_blanc" in e for e in fusion.ecartes)
    # 🔴 Et la contre-epreuve qui separe les deux absences :
    # `absence_constatee` TRANCHE, lui. Une absence constatee est un fait ; un
    # essai a blanc n en est pas un.
    constate = _constat_synthetique(
        identifiant="SYNTH-VIDE",
        source_visee="campagne",
        sujet="ma-campagne",
        perimetre="campagne_client",
        verdict="absence_constatee",
        n_etablit_pas=("🔴 SYNTHETIQUE : absence CONSTATEE.",),
    )
    tranche = fusionner(
        declaree,
        (constate,),
        matrice=socle["matrice"],
        aujourd_hui=AUJOURD_HUI,
        artefacts_du_client={"campagne": "ma-campagne"},
    )
    assert tranche.declaration.campagne.niveau == "inspecte"
    assert tranche.situation.sources["campagne"] == "indisponible"


# ====================================== 4. le niveau `inspecte` exige un témoin
def test_un_champ_INSPECTE_sans_temoin_est_refuse() -> None:
    """🔴 Atteignable n'est pas sans condition.

    ⚠ Un champ qui s'arrogerait `inspecte` sans nommer le constat qui
    l'établit rendrait le niveau décoratif — et c'est le reproche exact que
    `E5` existe pour lever.
    """
    with pytest.raises(DiagnosticRefuse, match="temoin"):
        Champ(valeur="disponible", source="x", niveau="inspecte")
    champ = Champ(valeur="disponible", source="x", niveau="inspecte", temoin="UN-CONSTAT")
    assert champ.temoin == "UN-CONSTAT"


def test_les_niveaux_hors_du_domaine_d_un_champ_restent_refuses() -> None:
    """⚠ `derive` et `mesure` restent refusés — pour des raisons **différentes**,
    chacune nommée."""
    for niveau in ("derive", "mesure"):
        with pytest.raises(DiagnosticRefuse):
            Champ(valeur="disponible", source="x", niveau=niveau, temoin="t")


def test_artefacts_du_client_refuse_la_source_CONNECTEUR(
    socle: dict[str, Any],
) -> None:
    """🔴 `connecteur` n'est pas un artefact nommable.

    ⚠ Aucun constat ne le surclasse — l'attribution d'une observation à une
    intégration n'existe pas dans un dossier (0 sur 248, mesuré). Accepter la
    clef laisserait croire qu'un jour elle agirait.
    """
    with pytest.raises(DiagnosticRefuse, match="connecteur"):
        _declarer(socle, artefacts={"connecteur": "n8n"})


# ============================ 5. la propagation : jointure, couverture, économie
def _rendus(
    socle: dict[str, Any], declaration: Any, situation: Any
) -> dict[str, dict[str, Any]]:
    """🔴 Le chemin RÉEL du moteur, et pas un chemin parallèle.

    ⚠ `diagnostiquer.py` enchaîne `perimetre` → `joindre` →
    `contribution_sous_situation` → `calculer`. Refaire cet enchaînement
    autrement dans une épreuve en créerait un second, qui divergerait — et
    l'épreuve mesurerait alors sa propre copie plutôt que le moteur.
    """
    profil = vers_profil(declaration, socle["exigences"])
    perim = perimetre(socle["exigences"], profil)
    fourchette = joindre(
        situation, perim, socle["rapprochement"], socle["matrice"], socle["registre"]
    )
    rendus: dict[str, dict[str, Any]] = {}
    for borne in BORNES:
        contrib = contribution_sous_situation(fourchette, perim, borne)
        resultat = calculer(contrib, socle["catalogue"], socle["jeux"]["median"])
        rendus[borne] = resultat.decomptes()
    return rendus


def _heures(socle: dict[str, Any], declaration: Any, situation: Any) -> tuple[float, float]:
    rendus = _rendus(socle, declaration, situation)
    return (
        float(rendus["plancher"]["5_heures_economisees_h"]["valeur"] or 0.0),
        float(rendus["plafond"]["5_heures_economisees_h"]["valeur"] or 0.0),
    )


def test_BOUT_EN_BOUT_un_inconnu_RESOLU_resserre_la_fourchette(
    socle: dict[str, Any],
) -> None:
    """🟢 La chaîne entière, d'un constat jusqu'aux heures.

    🔴 Et la propriété qui compte : un constat qui **résout** un inconnu
    resserre la fourchette sans jamais déplacer son plafond. Il supprime une
    ignorance ; il n'améliore pas la situation.
    """
    declaree = _declarer(socle, dossier="inconnu")
    avant = _heures(socle, declaree, vers_situation(declaree, socle["matrice"]))

    fusion = fusionner(
        declaree,
        (_constat_synthetique(sujet="le-mien"),),
        matrice=socle["matrice"],
        aujourd_hui=AUJOURD_HUI,
        artefacts_du_client={"dossier": "le-mien"},
    )
    apres = _heures(socle, fusion.declaration, fusion.situation)

    assert avant[0] <= apres[0], "le plancher ne doit pas baisser"
    assert apres[1] <= avant[1], "le plafond ne doit pas monter"
    assert apres[0] == apres[1], "un inconnu resolu rend une fourchette SERREE"
    # ⚠ Et le plafond d avant etait bien le fait etabli : le constat a releve
    # le plancher jusqu a lui, sans rien inventer au-dessus.
    assert apres[1] == avant[1]


def test_BOUT_EN_BOUT_une_contradiction_OUVRE_la_fourchette(
    socle: dict[str, Any],
) -> None:
    """🔴 La contre-épreuve, et c'est la plus importante.

    Un désaccord doit **coûter** de la précision, pas en gagner. Si contredire
    une déclaration resserrait la fourchette, l'outil récompenserait le
    désaccord.
    """
    declaree = _declarer(socle, dossier="indisponible")
    avant = _heures(socle, declaree, vers_situation(declaree, socle["matrice"]))
    assert avant[0] == avant[1], "le cas de depart doit etre SERRE"

    fusion = fusionner(
        declaree,
        (_constat_synthetique(sujet="le-mien"),),
        matrice=socle["matrice"],
        aujourd_hui=AUJOURD_HUI,
        artefacts_du_client={"dossier": "le-mien"},
    )
    apres = _heures(socle, fusion.declaration, fusion.situation)
    assert apres[0] < apres[1], "une contradiction doit OUVRIR la fourchette"
    assert apres[0] == avant[0], "le plancher reste la parole du client"


def test_AUCUNE_economie_n_est_creee_par_un_constat(socle: dict[str, Any]) -> None:
    """🔴 « Aucune économie artificiellement créée. »

    L'axe de **connaissance** et l'axe **économique** sont indépendants et ne
    se somment jamais. Monter à `inspecte` ne change aucun état économique, et
    le prix reste `non_calculable` — faute de prix déclaré, pas faute de
    certitude.
    """
    declaree = _declarer(socle, dossier="inconnu")
    fusion = fusionner(
        declaree,
        (_constat_synthetique(sujet="le-mien"),),
        matrice=socle["matrice"],
        aujourd_hui=AUJOURD_HUI,
        artefacts_du_client={"dossier": "le-mien"},
    )
    assert fusion.declaration.dossier.niveau == "inspecte"

    rendus = _rendus(socle, fusion.declaration, fusion.situation)
    for borne, publie in rendus.items():
        # 🔴 Les heures restent `simule` : elles viennent de durees `estime`
        # combinees a des parametres de modele. Un constat ne chronometre rien.
        assert publie["5_heures_economisees_h"]["etat"] == "simule", borne
        # 🔴 Et le prix reste ABSENT, donc `non_calculable` : `D-EVP-1`.
        # ⚠ On LIT la regle du moteur -- `etat if calculable else
        # non_calculable` -- au lieu de la refaire : la reecrire ici creerait
        # une seconde convention, et la premiere version de l orchestration
        # publiait `simule` pour un prix ABSENT, ce qui se lit comme un prix
        # simule qui existe.
        assert publie["8_prix_neomundi_eur"]["valeur"] is None, borne
        assert publie["8_prix_neomundi_eur"]["etat"] == "non_calculable", borne
        assert publie["9_roi"]["etat"] == "non_calculable", borne

    # ⚠ Contre-epreuve sur l artefact publie : AUCUN etat economique ne
    # s ameliore la ou l inspection a agi.
    document = json.loads(RESULTATS.read_text(encoding="utf-8"))
    for diag in document["diagnostics"]:
        for scenario in diag["economie_par_scenario"].values():
            assert scenario["plancher_heures_evitees_etat"] == "simule"
            assert scenario["plancher_prix_neomundi_eur_etat"] == "non_calculable"
            assert scenario["plafond_roi_etat"] == "non_calculable"


# =========================================== 6. la frontière réel / synthétique
def test_la_FRONTIERE_reel_synthetique_est_explicite() -> None:
    """🔴 Le contrôle du contrôle.

    ⚠ Chaque épreuve qui dépend de données réelles porte `REEL` dans son nom,
    et chaque constat fabriqué porte `SYNTHETIQUE` dans son identifiant et
    dans ses limites. Sans cette règle, une suite verte ne dirait pas sur
    **quoi** elle est verte — et c'est précisément le défaut que `E5` corrige
    d'un niveau au-dessus.
    """
    source = Path(__file__).read_text(encoding="utf-8")
    reelles = [ligne for ligne in source.splitlines() if ligne.startswith("def test_REEL_")]
    assert len(reelles) >= 5, reelles

    # 🔴 Tout constat fabrique le DIT, dans son identifiant et dans ses
    # limites. Un constat synthetique muet se lirait comme un resultat.
    fabrique = _constat_synthetique()
    assert "SYNTHETIQUE" in fabrique.identifiant
    assert any("SYNTHETIQUE" in limite for limite in fabrique.n_etablit_pas)
    assert "SYNTHETIQUE" in fabrique.provenance["quoi"]

    # ⚠ Et un constat REEL ne porte JAMAIS ce mot : sa provenance est un
    # fichier verse avec son empreinte, recalculable.
    reel = inspecter_dossier(
        DOSSIER, identifiant="eu-ai-act-v1-2026-11", date_declaree=DATE_DECLAREE
    )
    assert "SYNTHETIQUE" not in reel.identifiant
    assert reel.provenance["sha256"] == hashlib.sha256(DOSSIER.read_bytes()).hexdigest()


def test_aucun_tri_de_PATH_ne_decide_de_l_ordre_d_un_artefact() -> None:
    """🔴 Le defaut du 2026-12-02, et il ne se voyait QUE sur l'autre
    plateforme.

    `sorted()` sur des `Path` compare par `PurePath._str_normcase` :
    **minuscule sous Windows**, **sensible a la casse sous POSIX**. Avec un nom
    a majuscules, l'ordre differe — et l'artefact des diagnostics publie ses
    declarations **dans cet ordre**. La porte `--verifier` rendait donc `0` en
    local et `1` sur Linux, sur des octets identiques.

    ⚠ L'epreuve ne verifie pas « l'ordre est bon » : elle verifie qu'**aucun
    code produisant un artefact ne trie des `Path` sans clef**. Controler
    l'ordre laisserait le piege revenir au premier nom a majuscule ajoute, et
    sans rien pour l'arreter.

    🔴 Et la contre-epreuve montre le mecanisme plutot que de le decrire :
    les deux cles donnent deux ordres differents sur les noms reels du depot.
    """
    # 1. le mecanisme, demontre.
    noms = ["dossier-REELLEMENT-inspecte", "dossier-declare-absent"]
    casse_pliee = sorted(noms, key=str.lower)
    casse_tenue = sorted(noms)
    assert casse_pliee != casse_tenue, (
        "si ces deux ordres coincident, l epreuve ne demontre plus rien : "
        "choisir des noms qui divergent"
    )

    # 2. le controle : aucun tri de `Path` sans clef dans le code d artefact.
    #    ⚠ `tests/` est hors perimetre a dessein -- une epreuve qui enumere des
    #    modules ne publie pas d artefact, et son ordre n engage personne.
    motif = re.compile(r"sorted\(\s*[A-Za-z_][\w.]*\.(?:glob|rglob|iterdir)\([^)]*\)\s*\)")
    fautifs: list[str] = []
    for repertoire in ("src", "scripts"):
        for chemin in sorted((RACINE / repertoire).rglob("*.py"), key=lambda c: c.as_posix()):
            for numero, ligne in enumerate(chemin.read_text(encoding="utf-8").splitlines(), 1):
                if motif.search(ligne):
                    fautifs.append(f"{chemin.name}:{numero} — {ligne.strip()}")
    assert not fautifs, (
        "tri de `Path` sans `key=` : l ordre dependra de la plateforme.\n" + "\n".join(fautifs)
    )


def test_une_source_ABSENTE_rend_NON_TESTE_et_jamais_un_accord(
    tmp_path: Path,
) -> None:
    """🔴 Le troisième cas : ni réel, ni synthétique — **absent**.

    ⚠ Une absence de relevé n'est pas une absence d'activité, et un dossier
    illisible n'est pas un dossier vide. Les deux se refusent, bruyamment.
    """
    with pytest.raises(InspectionRefusee, match="NON TESTEE"):
        inspecter_releves(
            tmp_path / "nulle-part", integrations=("n8n",), date_declaree=DATE_DECLAREE
        )
    with pytest.raises(InspectionRefusee, match="NON TESTEE"):
        inspecter_dossier(
            tmp_path / "absent.json", identifiant="x", date_declaree=DATE_DECLAREE
        )

    vide = tmp_path / "vide.json"
    vide.write_text(json.dumps({"observations": []}), encoding="utf-8")
    with pytest.raises(InspectionRefusee, match="aucune observation"):
        inspecter_dossier(vide, identifiant="x", date_declaree=DATE_DECLAREE)


def test_la_PROVENANCE_du_dossier_temoin_borne_ce_qu_il_etablit() -> None:
    """🔴 La fiche dit ce que ces octets n'établissent **pas**, et c'est le
    plus important qu'elle porte."""
    fiche = json.loads(PROVENANCE_DOSSIER.read_text(encoding="utf-8"))
    octets = DOSSIER.read_bytes()
    assert hashlib.sha256(octets).hexdigest() == fiche["artefact"]["sha256"]
    assert fiche["artefact"]["observations"] == 248
    nie = " ".join(fiche["ce_que_cette_copie_N_ETABLIT_PAS"])
    # ⚠ La fiche borne ce que ces OCTETS n etablissent pas : qu ils soient
    # ceux d un client, et qu ils couvrent une periode. Le fait sur la source
    # `connecteur` -- 0 sur 248 -- est porte par le CONSTAT, pas par la fiche,
    # et il est eprouve par `test_REEL_le_dossier_ne_dit_RIEN_du_connecteur`.
    # Chercher ici ce qui vit la-bas ferait passer une absence de mot pour une
    # absence de garde-fou.
    for mot in ("EVPACK-004", "PERIODE", "client"):
        assert mot in nie, mot
    assert "ECHANTILLON" in nie


def test_aucun_module_d_inspection_ne_lit_l_horloge() -> None:
    """🔴 La barriere qui manquait, et qui a coute un `main` ROUGE.

    `inspection.py` portait TROIS `date.today()` en repli, alors que
    `scripts/diagnostiquer.py` disait dans son propre commentaire : « `date.today()`
    : un artefact qui lit l horloge n est pas reproductible ». Son auteur avait
    epingle sa date ; le module lisait l horloge quand la source n en portait pas.

    ⚠ Le 2026-12-02 le repli coincidait avec la date epinglee, et la barriere de
    reproductibilite etait VERTE. Elle est devenue ROUGE a minuit, sans qu une
    ligne ne change.

    🔴 La date d un constat est une propriete du CONSTAT, pas du moment ou on le
    regenere. Elle se declare.
    """
    chemin = RACINE / "src" / "neomundi_coverage" / "inspection.py"
    source = chemin.read_text(encoding="utf-8")

    # 🔴 On cherche l APPEL, pas la MENTION. La premiere version de cette epreuve
    # echouait sur la docstring du correctif lui-meme, qui ecrit le nom du defaut
    # entre accents graves pour dire ce qu elle remplace. Une garde qui refuse
    # qu on NOMME le defaut qu elle garde est une mauvaise garde.
    arbre = ast.parse(source)
    horloge = [
        noeud
        for noeud in ast.walk(arbre)
        if isinstance(noeud, ast.Call)
        and isinstance(noeud.func, ast.Attribute)
        and noeud.func.attr in {"today", "now"}
    ]
    assert not horloge, f"appel(s) a l horloge en {[n.lineno for n in horloge]}"

    # Et la raison doit etre ECRITE, sans quoi la garde se lira comme un caprice.
    assert "se déclare" in source
    assert "datetime.now(" not in source
    # Et la raison doit etre ECRITE, sans quoi la garde se lira comme un caprice.
    assert "pas du\n    moment où on le régénère" in source or "se déclare" in source
