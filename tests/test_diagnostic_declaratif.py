"""`E4` — le diagnostic déclaratif : ses refus, ses trois absences, sa chaîne.

CE QUE CE FICHIER VERROUILLE

Le lot `E4` ajoute un **contrat d'entrée**, et un contrat vaut ce que valent
ses **refus**. Quatre familles de propriétés :

1. **les trois absences ne se confondent pas** — « aucune intégration »,
   « je ne sais pas », et « j'ai cette intégration » produisent trois
   `connecteur` différents. 🔴 Confondre les deux premières annoncerait une
   couverture de zéro à un client dont on ignore simplement l'infrastructure,
   et zéro se lit comme un résultat ;
2. **une intégration déclarée n'est pas une intégration opérationnelle** —
   `crewai` porte deux topologies qualifiées et **zéro** observante. La réserve
   est nommée, et `connecteur` sort `indisponible` *dérivé*, pas supposé ;
3. **les contradictions sont nommées, jamais tranchées** — un dossier déclaré
   assemblé sans aucune source d'observation ne peut pas être vrai, et trancher
   à la place du client fabriquerait une infrastructure qu'il n'a pas décrite ;
4. **aucune contribution ni économie n'est fabriquée** — et c'est la propriété
   que la mission demande explicitement de vérifier.

⚠ Plus une cinquième, structurelle : les **deux axes d'état** du dépôt ne se
mélangent pas. `NIVEAUX_DE_CONNAISSANCE` qualifie un fait sur l'infrastructure ;
`economie.ETATS` qualifie un nombre. `declare` et `mesure` figurent dans les
deux et n'y portent pas le même objet.

DÉPENDANCES : les artefacts du dépôt. Aucun réseau, aucun dépôt source.
"""

from __future__ import annotations

import importlib.util
import json
import sys
import unicodedata
from pathlib import Path
from typing import Any

import pytest

from neomundi_coverage.applicabilite import charger as charger_exigences
from neomundi_coverage.applicabilite import perimetre
from neomundi_coverage.correspondances import charger as charger_rap
from neomundi_coverage.diagnostic import (
    NIVEAUX_D_UN_CHAMP,
    NIVEAUX_DE_CONNAISSANCE,
    NIVEAUX_HORS_PERIMETRE,
    NIVEAUX_INATTEIGNABLES,
    NIVEAUX_QUI_EXIGENT_UN_TEMOIN,
    POURQUOI_REFUSE,
    Champ,
    DiagnosticRefuse,
    depuis_reponses,
    topologies_compatibles,
    vers_profil,
    vers_situation,
)
from neomundi_coverage.economie import (
    ETATS,
    calculer,
    charger_catalogue,
    charger_jeux,
)
from neomundi_coverage.jointure import (
    BORNES,
    contribution_sous_situation,
    joindre,
)
from neomundi_coverage.registre_capacites import charger as charger_registre
from neomundi_coverage.topologies import charger as charger_matrice

RACINE = Path(__file__).resolve().parents[1]
CORPUS = RACINE / "corpus" / "eu-ai-act" / "2026-07-27"
V1 = RACINE / "correspondances" / "eu-ai-act" / "2026-07-27" / "v1"
TACHES = RACINE / "economie" / "taches" / "2026-12-01"
HYPOTHESES = RACINE / "economie" / "hypotheses" / "2026-12-01"
DECLARATIONS = RACINE / "diagnostic" / "declarations" / "2026-12-02"
RESULTATS = RACINE / "diagnostic" / "resultats" / "2026-12-02" / "diagnostics.json"

#: 🔴 `crewai` : deux topologies qualifiées, ZÉRO observante. C'est le cas réel
#: de l'intégration déclarée sans être opérationnelle, et il est mesuré — pas
#: construit pour l'occasion.
SANS_OBSERVATION = "crewai"


@pytest.fixture(scope="module")
def socle() -> dict[str, Any]:
    exigences = charger_exigences(CORPUS)
    matrice = charger_matrice()
    registre = charger_registre()
    return {
        "exigences": exigences,
        "matrice": matrice,
        "registre": registre,
        "rapprochement": charger_rap(V1, CORPUS, registre),
        "catalogue": charger_catalogue(TACHES),
        "jeux": charger_jeux(HYPOTHESES),
    }


def _reponses(**surcharges: Any) -> dict[str, Any]:
    """Un jeu de six réponses valide, que chaque cas abîme à un seul endroit."""
    base: dict[str, Any] = {
        "libelle": "cas-de-test",
        "role": {"valeur": "provider", "source": "jeu d epreuve"},
        "categorie": {
            "valeur": "annex_iii_high_risk",
            "source": "jeu d epreuve",
        },
        "date_d_evaluation": {"valeur": "2028-01-01", "source": "jeu d epreuve"},
        "integrations": {"valeur": ["n8n"], "source": "jeu d epreuve"},
        "campagne": {"valeur": "indisponible", "source": "jeu d epreuve"},
        "dossier": {"valeur": "indisponible", "source": "jeu d epreuve"},
    }
    base.update(surcharges)
    return base


def _declarer(socle: dict[str, Any], **surcharges: Any) -> Any:
    return depuis_reponses(
        _reponses(**surcharges),
        exigences=socle["exigences"],
        matrice=socle["matrice"],
    )


# ============================================= 1. les trois absences
def test_AUCUNE_integration_rend_connecteur_INDISPONIBLE(
    socle: dict[str, Any],
) -> None:
    """Une absence CONSTATÉE : le client a répondu, et sa réponse est « aucune »."""
    declaration = _declarer(
        socle, integrations={"valeur": [], "source": "aucune, declare"}
    )
    situation = vers_situation(declaration, socle["matrice"])
    assert situation.sources["connecteur"] == "indisponible"
    assert "DECLARE" in situation.pourquoi["connecteur"]


def test_integrations_NON_RENSEIGNEES_rendent_connecteur_INCONNU(
    socle: dict[str, Any],
) -> None:
    """🔴 LA distinction qui justifie le lot.

    `null` n'est pas `[]`. Une absence d'**information** n'est pas une absence
    d'**intégration**, et la confondre annoncerait une couverture de zéro.
    """
    declaration = _declarer(
        socle, integrations={"valeur": None, "source": "non su"}
    )
    situation = vers_situation(declaration, socle["matrice"])
    assert situation.sources["connecteur"] == "inconnu"
    assert "NON RENSEIGNE" in situation.pourquoi["connecteur"]
    assert "n est PAS" in situation.pourquoi["connecteur"]
    # 🔴 Et la conséquence mesurable : une fourchette, pas un nombre.
    assert "connecteur" in situation.inconnues


def test_les_deux_absences_ne_rendent_PAS_le_meme_resultat(
    socle: dict[str, Any],
) -> None:
    """La contre-épreuve de la distinction : si les deux donnaient le même
    résultat, le champ `null` serait décoratif."""
    perim = perimetre(
        socle["exigences"],
        vers_profil(_declarer(socle), socle["exigences"]),
    )

    def mobilisables(
        valeur: Any, autres: str
    ) -> tuple[int, int]:
        declaration = _declarer(
            socle,
            integrations={"valeur": valeur, "source": "jeu d epreuve"},
            campagne={"valeur": autres, "source": "jeu d epreuve"},
            dossier={"valeur": autres, "source": "jeu d epreuve"},
        )
        fourchette = joindre(
            vers_situation(declaration, socle["matrice"]),
            perim,
            socle["rapprochement"],
            socle["matrice"],
            socle["registre"],
        )
        d = fourchette.decomptes()
        return (
            d["plancher"]["exigences_mobilisables"],
            d["plafond"]["exigences_mobilisables"],
        )

    # 🔴 La sonde doit isoler le connecteur. Avec les deux autres sources
    # `indisponible`, lui seul varie — et les deux reponses divergent.
    assert mobilisables([], "indisponible") != mobilisables(
        None, "indisponible"
    ), (
        "« aucune integration » et « je ne sais pas » rendent le MEME "
        "resultat : la distinction serait decorative"
    )

    # ⚠ ET la propriete inverse, mesuree et CONSERVEE a dessein : quand les
    # deux autres sources sont `inconnu`, les deux reponses COINCIDENT. Ce
    # n est pas un defaut -- au plafond, une campagne inconnue satisfait deja
    # `observation_quelconque`, donc l etat du connecteur ne deplace plus
    # aucune borne. 🔴 L ecrire ici evite qu un lecteur futur « corrige » une
    # coincidence legitime, et rappelle que la distinction porte sur la
    # SOURCE declaree, pas sur le resultat qu elle produit toujours.
    assert mobilisables([], "inconnu") == mobilisables(None, "inconnu")


# ========================= 2. declaree n est pas operationnelle
def test_une_integration_DECLAREE_sans_topologie_observante_porte_une_RESERVE(
    socle: dict[str, Any],
) -> None:
    """🔴 Le cœur de « ne jamais assimiler déclarée et opérationnelle ».

    `crewai` est déclarée présente ; aucune de ses topologies qualifiées ne
    produit d'observation soumise. La réserve le **dit**, et `connecteur` sort
    `indisponible` **dérivé de la matrice**, pas supposé.
    """
    declaration = _declarer(
        socle,
        integrations={"valeur": [SANS_OBSERVATION], "source": "declaree"},
    )
    assert declaration.reserves, "aucune reserve nommee"
    reserve = " ".join(declaration.reserves)
    assert SANS_OBSERVATION in reserve
    assert "DECLAREE" in reserve
    assert "operationnelle" in reserve

    situation = vers_situation(declaration, socle["matrice"])
    assert situation.sources["connecteur"] == "indisponible"
    assert "DERIVE de la matrice" in situation.pourquoi["connecteur"]


def test_UNE_topologie_observante_suffit_et_la_reserve_SURVIT(
    socle: dict[str, Any],
) -> None:
    """⚠ La réserve n'est pas un verdict : elle informe sans dégrader.

    Un client qui câble `crewai` **et** `n8n` observe — par `n8n`. La réserve
    sur `crewai` reste écrite, parce qu'elle reste vraie.
    """
    declaration = _declarer(
        socle,
        integrations={
            "valeur": [SANS_OBSERVATION, "n8n"],
            "source": "declarees",
        },
    )
    assert any(SANS_OBSERVATION in x for x in declaration.reserves)
    situation = vers_situation(declaration, socle["matrice"])
    assert situation.sources["connecteur"] == "disponible"


def test_les_integrations_compatibles_ne_rendent_AUCUN_verdict(
    socle: dict[str, Any],
) -> None:
    """Une topologie `demontre` l'est sur NOTRE banc, pas chez le client."""
    rendu = topologies_compatibles(
        _declarer(socle, integrations={"valeur": ["n8n"], "source": "x"}),
        socle["matrice"],
    )
    assert "NOTRE banc" in rendu["pourquoi"]
    for entree in rendu["declarees"]:
        assert "topologies_qualifiees" in entree
        assert "topologies_qui_observent" in entree
        assert "conforme" not in json.dumps(entree, ensure_ascii=False).lower()


def test_les_integrations_NON_RENSEIGNEES_n_ecartent_AUCUNE_candidate(
    socle: dict[str, Any],
) -> None:
    """⚠ Une absence d'information n'écarte rien."""
    rendu = topologies_compatibles(
        _declarer(socle, integrations={"valeur": None, "source": "non su"}),
        socle["matrice"],
    )
    assert rendu["renseigne"] is False
    assert len(rendu["candidates"]) == len(socle["matrice"].integrations)
    assert rendu["declarees"] == []


# ===================================== 3. les contradictions sont NOMMEES
def test_un_dossier_SANS_aucune_source_est_une_contradiction_NOMMEE(
    socle: dict[str, Any],
) -> None:
    """🔴 Nommée, et **non tranchée** : les deux déclarations survivent.

    Un dossier s'assemble à partir d'observations. Déclarer un dossier
    assemblé sans aucune source est impossible — mais corriger la réponse du
    client fabriquerait une infrastructure qu'il n'a pas décrite.
    """
    declaration = _declarer(
        socle,
        integrations={"valeur": [], "source": "aucune"},
        campagne={"valeur": "indisponible", "source": "aucune"},
        dossier={"valeur": "disponible", "source": "affirme"},
    )
    assert len(declaration.contradictions) == 1
    assert "CONSERVEES" in declaration.contradictions[0]
    # 🔴 Et rien n a ete tranche : les deux valeurs sont intactes.
    assert declaration.dossier.valeur == "disponible"
    assert declaration.campagne.valeur == "indisponible"
    assert declaration.integrations.valeur == []


def test_une_contradiction_ne_fabrique_AUCUNE_economie(
    socle: dict[str, Any],
) -> None:
    """La propriété que la mission demande explicitement de vérifier."""
    declaration = _declarer(
        socle,
        integrations={"valeur": [], "source": "aucune"},
        campagne={"valeur": "indisponible", "source": "aucune"},
        dossier={"valeur": "disponible", "source": "affirme, contradictoire"},
    )
    perim = perimetre(socle["exigences"], vers_profil(declaration, socle["exigences"]))
    fourchette = joindre(
        vers_situation(declaration, socle["matrice"]),
        perim,
        socle["rapprochement"],
        socle["matrice"],
        socle["registre"],
    )
    for borne in BORNES:
        contrib = contribution_sous_situation(fourchette, perim, borne)
        for jeu in socle["jeux"].values():
            resultat = calculer(contrib, socle["catalogue"], jeu)
            assert resultat.heures_economisees.nombre == 0.0, (
                f"{borne} / {jeu.identifiant} : une economie est fabriquee sur "
                f"une declaration contradictoire"
            )


# =============================== 4. les refus du contrat d entree
@pytest.mark.parametrize(
    ("surcharge", "motif"),
    [
        ({"role": {"valeur": "fournisseur", "source": "x"}}, "role"),
        ({"categorie": {"valeur": "haut_risque", "source": "x"}}, "categorie"),
        ({"date_d_evaluation": {"valeur": "01/01/2028", "source": "x"}}, "AAAA-MM-JJ"),
        ({"date_d_evaluation": {"valeur": "", "source": "x"}}, "absente"),
        ({"campagne": {"valeur": "peut-etre", "source": "x"}}, "domaine ferme"),
        ({"dossier": {"valeur": True, "source": "x"}}, "domaine ferme"),
        ({"integrations": {"valeur": ["kubeflow"], "source": "x"}}, "inconnue"),
        ({"integrations": {"valeur": "n8n", "source": "x"}}, "liste de slugs"),
        ({"role": {"valeur": "provider", "source": "   "}}, "sans `source`"),
        ({"role": {"valeur": "provider", "source": "x", "niv": "declare"}}, "inconnue"),
        ({"libelle": "   "}, "libelle"),
    ],
    ids=[
        "role-inconnu",
        "categorie-inconnue",
        "date-mal-formee",
        "date-vide",
        "campagne-hors-domaine",
        "dossier-non-textuel",
        "integration-inconnue",
        "integrations-non-liste",
        "source-vide",
        "cle-mal-orthographiee",
        "libelle-vide",
    ],
)
def test_une_reponse_INVALIDE_est_refusee_en_la_NOMMANT(
    socle: dict[str, Any], surcharge: dict[str, Any], motif: str
) -> None:
    """🔴 Onze refus, et chacun **nomme** ce qui ne va pas.

    ⚠ Un refus muet envoie chercher la faute partout. Et `cle-mal-orthographiee`
    mérite sa place : sans ce contrôle, une faute de frappe deviendrait un champ
    silencieusement ignoré, donc une valeur par défaut invisible.
    """
    with pytest.raises(DiagnosticRefuse, match=motif):
        _declarer(socle, **surcharge)


@pytest.mark.parametrize("manquante", ["role", "categorie", "integrations", "dossier"])
def test_une_reponse_MANQUANTE_est_refusee_et_n_est_PAS_un_inconnu(
    socle: dict[str, Any], manquante: str
) -> None:
    """🔴 `inconnu` se DÉCLARE, et il produit une fourchette ; une omission ne
    produit rien du tout. Les traiter pareil laisserait un formulaire
    incomplet rendre un résultat."""
    reponses = _reponses()
    del reponses[manquante]
    with pytest.raises(DiagnosticRefuse, match="manquante"):
        depuis_reponses(
            reponses, exigences=socle["exigences"], matrice=socle["matrice"]
        )


@pytest.mark.parametrize("niveau", NIVEAUX_INATTEIGNABLES)
def test_tout_niveau_HORS_du_domaine_d_un_champ_est_refuse(
    socle: dict[str, Any], niveau: str
) -> None:
    """🔴 Les refus restants, et chacun **nomme sa raison**.

    ⚠ Ils étaient trois en `E4` ; `E5` en a levé un — `inspecte`, parce qu'un
    mécanisme le produit désormais. Les deux qui restent le sont pour des
    raisons **différentes**, et le contrôle lit `POURQUOI_REFUSE` plutôt que de
    les confondre : `derive` n'a pas de mécanisme **côté déclaration** — la
    seule dérivation de la chaîne porte sur la source `connecteur` et c'est la
    **matrice** qui la fait ; `mesure` n'a de mécanisme nulle part, et c'est
    `E6`.

    🔴 Le nom de l'épreuve ne dit plus « autre que `declare` » : il le disait
    encore alors que `inspecte` était devenu acceptable, et un nom faux
    survit bien plus longtemps qu'une assertion fausse.
    """
    with pytest.raises(DiagnosticRefuse) as refus:
        _declarer(
            socle,
            campagne={
                "valeur": "disponible",
                "niveau": niveau,
                "source": "x",
                "temoin": "un releve",
            },
        )
    assert POURQUOI_REFUSE[niveau][:40] in str(refus.value)


def test_les_deux_notions_d_INATTEIGNABLE_ne_se_confondent_PAS() -> None:
    """⚠ `derive` est inatteignable pour un CHAMP, et pourtant ATTEINT par la
    chaîne — sur la source `connecteur`.

    🔴 Le déclarer inatteignable tout court serait faux ; le déclarer
    atteignable pour un champ le serait aussi. Deux noms, deux faits.

    ⚠ Et le lot `E5` a déplacé **une** de ces valeurs, pas les deux : `inspecte`
    est sorti de `NIVEAUX_HORS_PERIMETRE` — un mécanisme le produit désormais —
    et il est entré dans `NIVEAUX_D_UN_CHAMP`. `derive` n'a pas bougé, et c'est
    la preuve que les deux constantes ne sont pas synonymes : si elles
    l'étaient, un seul changement en aurait déplacé quatre valeurs.
    """
    assert NIVEAUX_D_UN_CHAMP == ("declare", "inspecte")
    assert "derive" in NIVEAUX_INATTEIGNABLES
    assert "derive" not in NIVEAUX_HORS_PERIMETRE
    # 🔴 `inspecte` n est PLUS hors perimetre : `inspection.inspecter_*` le
    # produit sur des octets verses avec leur provenance (lot `E5`).
    assert NIVEAUX_HORS_PERIMETRE == ("mesure",)
    # ⚠ Mais il n est pas devenu gratuit : un champ qui s en reclame doit
    # nommer son temoin. Atteignable n est pas sans condition.
    assert "inspecte" in NIVEAUX_QUI_EXIGENT_UN_TEMOIN


def test_la_DERIVATION_de_la_chaine_porte_bien_sur_le_connecteur(
    socle: dict[str, Any],
) -> None:
    """🟢 La contre-épreuve : `derive` n'est pas du vocabulaire mort.

    Il est produit — mais sur la **source**, par la matrice, et jamais sur une
    réponse du client.
    """
    situation = vers_situation(
        _declarer(socle, integrations={"valeur": ["n8n"], "source": "x"}),
        socle["matrice"],
    )
    assert "DERIVE de la matrice" in situation.pourquoi["connecteur"]
    assert "DECLARE" in situation.pourquoi["campagne"]


def test_un_niveau_HORS_DOMAINE_est_refuse() -> None:
    with pytest.raises(DiagnosticRefuse, match="domaine ferme"):
        Champ(valeur="x", niveau="suppose", source="x")


def test_la_raison_du_refus_de_DERIVE_nomme_la_matrice(
    socle: dict[str, Any],
) -> None:
    """🔴 Rien dans le code ne sait si une campagne tourne.

    ⚠ Un second contrôle exigeait `declare` sur ces deux champs. Il a été
    RETIRÉ : depuis que la porte du `Champ` n'accepte plus que `declare`, il ne
    pouvait **plus se déclencher** — et une règle qui ne peut pas se déclencher
    n'est pas de la prudence, c'est du code mort qui laisse croire qu'une
    propriété est gardée. La raison vit désormais là où elle se tient.
    """
    with pytest.raises(DiagnosticRefuse, match="MATRICE"):
        _declarer(
            socle,
            campagne={"valeur": "disponible", "niveau": "derive", "source": "x"},
        )


# ====================== 5. les deux axes d etat ne se melangent pas
def test_les_deux_domaines_d_etat_sont_DISTINCTS() -> None:
    """⚠ `declare` et `mesure` figurent dans les deux, et n'y portent pas le
    même objet : qu'une intégration soit déclarée présente ne dit rien de
    l'état d'une durée."""
    assert NIVEAUX_DE_CONNAISSANCE != ETATS
    communs = set(NIVEAUX_DE_CONNAISSANCE) & set(ETATS)
    assert communs == {"declare", "mesure"}
    # 🔴 Et ce que l un porte et pas l autre.
    assert "derive" in NIVEAUX_DE_CONNAISSANCE and "derive" not in ETATS
    assert "simule" in ETATS and "simule" not in NIVEAUX_DE_CONNAISSANCE


def test_le_niveau_le_plus_faible_est_le_MINIMUM_et_non_la_moyenne(
    socle: dict[str, Any],
) -> None:
    """Une restitution vaut ce que vaut sa pire entrée."""
    declaration = _declarer(socle)
    assert declaration.niveau_le_plus_faible == "declare"


# ==================================== 6. la chaine de bout en bout
def test_les_HUIT_declarations_du_depot_se_chargent_TOUTES(
    socle: dict[str, Any],
) -> None:
    """⚠ Six en `E4`, huit depuis `E5`.

    🔴 Les deux ajoutées ne sont pas des variantes de plus : elles sont les
    seules dont un artefact RÉEL est le sujet, et elles exercent les deux
    règles que les six premières ne pouvaient pas atteindre — un constat qui
    **résout** un `inconnu`, et un constat qui **contredit** une affirmation
    ferme. Le compte est exact et non « au moins » : une déclaration qui
    disparaîtrait ne doit pas passer inaperçue.
    """
    fichiers = sorted(DECLARATIONS.glob("*.json"), key=lambda c: c.as_posix())
    assert len(fichiers) == 8
    for chemin in fichiers:
        depuis_reponses(
            json.loads(chemin.read_text(encoding="utf-8")),
            exigences=socle["exigences"],
            matrice=socle["matrice"],
        )


def test_BOUT_EN_BOUT_diagnostic_jointure_couverture_economie(
    socle: dict[str, Any],
) -> None:
    """🔴 La chaîne complète, sur les HUIT infrastructures et les trois scénarios.

    Trois propriétés tenues ensemble :

    - `plancher ≤ plafond`, toujours ;
    - une situation **sans aucune source** rend `0,00 h` dans les trois
      scénarios — le sens que le proxy supprimé ne pouvait jamais rendre ;
    - aucune exigence n'est **entièrement couverte**, nulle part.
    """
    vus = {"sans_source": 0, "avec_source": 0}
    for chemin in sorted(DECLARATIONS.glob("*.json"), key=lambda c: c.as_posix()):
        declaration = depuis_reponses(
            json.loads(chemin.read_text(encoding="utf-8")),
            exigences=socle["exigences"],
            matrice=socle["matrice"],
        )
        situation = vers_situation(declaration, socle["matrice"])
        perim = perimetre(
            socle["exigences"], vers_profil(declaration, socle["exigences"])
        )
        fourchette = joindre(
            situation,
            perim,
            socle["rapprochement"],
            socle["matrice"],
            socle["registre"],
        )
        aucune_source = all(
            etat == "indisponible" for etat in situation.sources.values()
        )
        vus["sans_source" if aucune_source else "avec_source"] += 1

        for nom, jeu in socle["jeux"].items():
            bas = calculer(
                contribution_sous_situation(fourchette, perim, "plancher"),
                socle["catalogue"],
                jeu,
            )
            haut = calculer(
                contribution_sous_situation(fourchette, perim, "plafond"),
                socle["catalogue"],
                jeu,
            )
            assert (
                bas.heures_economisees.nombre <= haut.heures_economisees.nombre
            ), f"{chemin.name} / {nom} : plancher > plafond"
            assert bas.entierement_couvertes == 0
            assert haut.entierement_couvertes == 0
            if aucune_source:
                assert haut.heures_economisees.nombre == 0.0, (
                    f"{chemin.name} / {nom} : une economie sortie d une "
                    f"infrastructure SANS aucune source"
                )

    # ⚠ Le controle a-t-il MESURE les deux cas ? Sans cela il passerait vert
    # en n en voyant aucun.
    assert vus["sans_source"] >= 1 and vus["avec_source"] >= 1, vus


def test_l_artefact_des_diagnostics_se_REGENERE_a_l_identique() -> None:
    """Un artefact reproductible, ou ce n'est pas une mesure."""
    specification = importlib.util.spec_from_file_location(
        "diagnostiquer", RACINE / "scripts" / "diagnostiquer.py"
    )
    assert specification and specification.loader
    module = importlib.util.module_from_spec(specification)
    sys.modules["diagnostiquer"] = module
    specification.loader.exec_module(module)
    assert module.main(["--verifier"]) == 0


def test_l_artefact_ne_NOMME_aucune_topologie() -> None:
    """🔴 `REFUS-SECOND-CATALOGUE` : seules la matrice et la jointure peuvent
    porter un identifiant `TOPO-`.

    ⚠ Le garde-fou a refusé la première version de cet artefact — il a servi.
    La redaction est donc **déclarée** dans le texte, pas silencieuse.
    """
    brut = RESULTATS.read_text(encoding="utf-8")
    assert "TOPO-" not in brut
    assert "REFUS-SECOND-CATALOGUE" in brut
    assert "redacte" in brut


def test_l_artefact_declare_ce_qu_il_N_EST_PAS() -> None:
    document = json.loads(RESULTATS.read_text(encoding="utf-8"))
    nie = " ".join(document["ce_que_ce_fichier_N_EST_PAS"])
    # ⚠ Comparaison SANS accent : l artefact ecrit « SYNTHÉTIQUES » et
    # « conformité », et un controle qui cherche la forme nue manquerait
    # l occurrence. Ce depot a deja paye ce piege dans les deux sens.
    plat = unicodedata.normalize("NFKD", nie)
    plat = "".join(c for c in plat if not unicodedata.combining(c))
    for mot in ("SYNTHETIQUES", "conformite", "mesure", "devis"):
        assert mot in plat, mot
    # 🔴 Et les deux niveaux inatteignables sont nommes comme tels.
    niveaux = document["les_quatre_niveaux_de_connaissance"]
    # 🔴 Seuls les niveaux HORS PERIMETRE sont annonces inatteignables.
    # ⚠ `derive` n en fait PAS partie : la matrice le produit sur la source
    # `connecteur`, et l annoncer inatteignable serait faux.
    for niveau in NIVEAUX_HORS_PERIMETRE:
        assert "INATTEIGNABLE" in niveaux[niveau]
    assert "INATTEIGNABLE" not in niveaux["derive"]
    assert "empreinte" in niveaux["derive"]
    # 🔴 `E5` : `inspecte` n est plus annonce inatteignable -- ce serait
    # desormais FAUX -- mais la page doit dire a quelles CONDITIONS il est
    # atteint, sinon « atteint » se lirait « atteint partout ».
    assert "INATTEIGNABLE" not in niveaux["inspecte"]
    assert "temoin" in niveaux["inspecte"].lower()
    assert "huit" in niveaux["inspecte"]


def test_le_prix_reste_NON_CALCULABLE_sur_les_HUIT_diagnostics() -> None:
    """🔴 `D-EVP-1` : aucun prix inventé, et aucun ROI sur un coût supposé nul."""
    document = json.loads(RESULTATS.read_text(encoding="utf-8"))
    for diag in document["diagnostics"]:
        for scenario in diag["economie_par_scenario"].values():
            for borne in BORNES:
                # 🔴 La valeur ET son état. La première version de ce contrôle
                # ne regardait que la valeur, et le script publiait alors
                # `simule` pour un prix ABSENT — ce qui se lit comme un prix
                # simulé qui existe. C'est l'état qui porte le fait.
                for sortie in (
                    "prix_neomundi_eur",
                    "economies_nettes_eur",
                    "roi",
                ):
                    assert scenario[f"{borne}_{sortie}"] is None
                    assert (
                        scenario[f"{borne}_{sortie}_etat"] == "non_calculable"
                    ), f"{borne}/{sortie} n est pas declare non calculable"


def test_chaque_diagnostic_porte_les_DIX_elements_de_restitution() -> None:
    """La restitution demandée, point par point — et le contrôle est exact.

    ⚠ Un contrôle qui vérifierait « au moins ces clés » laisserait disparaître
    un élément sans rien dire.
    """
    attendus = {
        "declaration",
        "profil",
        "potentiel_theorique",
        "situation_declaree",
        # 🟢 `E5` : ce que les constats changent, et ce qu ils ne POUVAIENT
        # pas changer. Un onzieme element, et le controle reste EXACT.
        "inspection",
        "integrations",
        "plancher",
        "plafond",
        "economie_par_scenario",
        "exigences",
        "taches_residuelles",
        "prochaines_etapes",
    }
    document = json.loads(RESULTATS.read_text(encoding="utf-8"))
    for diag in document["diagnostics"]:
        assert set(diag) == attendus, sorted(set(diag) ^ attendus)
        assert diag["exigences"], "aucune exigence rendue"
        assert diag["taches_residuelles"], "aucune tache residuelle rendue"
        for etape in diag["prochaines_etapes"]:
            # 🔴 Une etape qui ne dit pas ce qu elle NE leve pas est un
            # argumentaire, pas un parcours.
            assert etape["ce_que_cela_ne_leve_PAS"]
