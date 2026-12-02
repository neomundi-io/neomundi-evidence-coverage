"""`E6` — le contrat de sortie, et le **niveau de qualification** d'un résultat.

## 🔴 Ce module ASSEMBLE, il ne calcule rien

Tout ce qu'un front-end doit montrer existe déjà, produit par les lots
précédents : la couverture par `jointure`, le travail restant par
`contribution`, les heures et les fourchettes par `economie`, le niveau de
connaissance par `inspection`. Ce module en fait une **projection stable**.

⚠ **Recalculer ici aurait créé un second moteur** — et le jour où les deux
divergent, l'un des deux a raison et personne ne sait lequel. Le contrat
n'autorise donc aucune arithmétique sur les nombres qu'il transporte.

## 🔴 Le niveau de qualification est DÉRIVÉ de trois axes

Un front-end a besoin d'**un** mot pour dire ce que vaut ce qu'il affiche. Il
n'est pas déclaré : il se lit dans les trois axes déjà en service, qui ne se
somment jamais.

**connaissance** — de `diagnostic` et `inspection` (`E4`, `E5`) : comment on
sait un fait sur l'infrastructure.

**état économique** — de `economie.ETATS` : comment on sait un nombre.

**expérimental** — de `campagne` (`E6`) : d'où viennent les durées.

🔴 **Le niveau retenu est le plus faible des trois.** Un chiffre ne vaut pas
mieux que le plus faible maillon de ce qui le compose — c'est la règle du
contrat de valorisation, appliquée un étage plus haut.

⚠ Et il ne **monte** jamais au-delà de ce que le dispositif a réellement
produit : tant qu'aucune campagne de terrain n'a eu lieu, `mesure_humaine`
reste inatteignable, et le contrat le **dit** plutôt que de laisser croire que
le plafond est proche.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .economie import ETATS

__all__ = [
    "NIVEAUX_DE_QUALIFICATION",
    "POURQUOI_CHAQUE_NIVEAU",
    "QUALIFICATION_PAR_ETAT_ECONOMIQUE",
    "Restitution",
    "RestitutionRefusee",
    "assembler",
    "niveau_de_qualification",
]

#: 🔴 Domaine **FERMÉ** des niveaux de qualification, du plus faible au plus
#: fort. L'ordre compte : le niveau retenu est le **minimum**.
NIVEAUX_DE_QUALIFICATION: tuple[str, ...] = (
    "simulation",
    "estimation_interne",
    "declaration_de_tiers",
    "constat_inspecte",
    "mesure_humaine",
    "valide_par_un_tiers",
)

POURQUOI_CHAQUE_NIVEAU: dict[str, str] = {
    "simulation": (
        "🔴 Une coherence INTERNE de modele, et rien de plus. Aucune source "
        "exterieure. ⚠ C est le niveau d un chiffre qui sort d un parametre "
        "que nous avons choisi nous-memes."
    ),
    "estimation_interne": (
        "Un dire d expert interne : une personne en repond. ⚠ Contestable "
        "aupres de nous seulement."
    ),
    "declaration_de_tiers": (
        "Un tiers NOMME l affirme — donc attribuable, donc contestable aupres "
        "de lui. 🟢 C est pourquoi ce niveau est AU-DESSUS d une estimation "
        "interne : ce n est pas une hierarchie de competence, c est une "
        "hierarchie de contestabilite."
    ),
    "constat_inspecte": (
        "🟢 Etabli sur un artefact verse avec sa provenance et son empreinte, "
        "par un temoin nomme. ⚠ Ne porte que sur ce que l artefact couvre — un "
        "echantillon n est pas une periode."
    ),
    "mesure_humaine": (
        "🟢 Chronometre par des professionnels, avec protocole, au moins trois "
        "repetitions et deux bras comparables. 🔴 INATTEIGNABLE tant qu aucune "
        "campagne de TERRAIN recevable n a eu lieu."
    ),
    "valide_par_un_tiers": (
        "Confirme par un tiers independant. 🔴 INATTEIGNABLE : exige d abord "
        "une mesure humaine, puis sa relecture externe."
    ),
}

#: La traduction de l'état économique vers le niveau de qualification.
#:
#: 🔴 Deux domaines distincts, et une table explicite entre eux. Les confondre
#: parce qu'ils se ressemblent serait la faute : `mesure` qualifie un **nombre**,
#: `mesure_humaine` qualifie l'**origine** de ce nombre.
QUALIFICATION_PAR_ETAT_ECONOMIQUE: dict[str, str] = {
    "simule": "simulation",
    "estime": "estimation_interne",
    "declare": "declaration_de_tiers",
    "extrapole": "declaration_de_tiers",
    "mesure": "mesure_humaine",
    "valide": "valide_par_un_tiers",
}

#: La traduction du niveau de connaissance (`E4`/`E5`) vers la qualification.
QUALIFICATION_PAR_NIVEAU_DE_CONNAISSANCE: dict[str, str] = {
    "declare": "declaration_de_tiers",
    "derive": "constat_inspecte",
    "inspecte": "constat_inspecte",
    "mesure": "mesure_humaine",
}

#: 🔴 Les niveaux qu'**aucun mécanisme** du dépôt ne produit aujourd'hui.
#: ⚠ Les nommer vaut mieux que de laisser le domaine suggérer qu'ils sont
#: proches : le domaine décrit ce que le contrat sait **porter**, pas ce que le
#: dispositif sait **produire**.
NIVEAUX_HORS_PORTEE: tuple[str, ...] = ("mesure_humaine", "valide_par_un_tiers")


class RestitutionRefusee(ValueError):
    """La restitution ne peut pas s'assembler sans mentir."""


def _exiger(condition: bool, message: str) -> None:
    if not condition:
        raise RestitutionRefusee(message)


def niveau_de_qualification(
    *,
    etat_economique: str,
    niveau_de_connaissance: str,
    nature_de_campagne: str | None,
) -> tuple[str, dict[str, str]]:
    """Le niveau retenu, et **la contribution de chaque axe** qui l'a formé.

    🔴 Les trois axes sortent avec lui. Rendre le seul minimum ferait chercher
    la faiblesse au mauvais endroit : savoir que le résultat est une
    `simulation` ne dit pas si c'est le modèle, la déclaration ou l'absence de
    campagne qui le limite.
    """
    _exiger(
        etat_economique in QUALIFICATION_PAR_ETAT_ECONOMIQUE,
        f"etat economique {etat_economique!r} hors du domaine ferme "
        f"({', '.join(ETATS)}).",
    )
    _exiger(
        niveau_de_connaissance in QUALIFICATION_PAR_NIVEAU_DE_CONNAISSANCE,
        f"niveau de connaissance {niveau_de_connaissance!r} hors du domaine "
        f"ferme ({', '.join(QUALIFICATION_PAR_NIVEAU_DE_CONNAISSANCE)}).",
    )

    par_axe = {
        "economique": QUALIFICATION_PAR_ETAT_ECONOMIQUE[etat_economique],
        "connaissance": QUALIFICATION_PAR_NIVEAU_DE_CONNAISSANCE[
            niveau_de_connaissance
        ],
    }
    # ⚠ L'axe experimental ne s'applique QUE si une campagne existe. Sans
    # campagne, il n'abaisse rien — il est absent, pas nul. Lui donner un
    # plancher a `simulation` ferait tomber toute restitution au plus bas,
    # alors que l'axe economique porte deja cette information.
    if nature_de_campagne is not None:
        _exiger(
            nature_de_campagne in ("synthetique", "terrain"),
            f"nature de campagne {nature_de_campagne!r} hors du domaine ferme.",
        )
        par_axe["experimental"] = (
            "simulation" if nature_de_campagne == "synthetique" else "mesure_humaine"
        )

    retenu = min(par_axe.values(), key=NIVEAUX_DE_QUALIFICATION.index)
    limitants = sorted(k for k, v in par_axe.items() if v == retenu)
    return retenu, {
        **par_axe,
        "retenu": retenu,
        "axes_limitants": ", ".join(limitants),
        "pourquoi": (
            f"🔴 Le niveau retenu est le PLUS FAIBLE des axes, et il est limite "
            f"par : {', '.join(limitants)}. Un chiffre ne vaut pas mieux que le "
            f"plus faible maillon de ce qui le compose."
        ),
    }


@dataclass(frozen=True)
class Restitution:
    """Le contrat de sortie : six blocs, et aucun calcul.

    🔴 Les six que la mission nomme, et le contrôle est **exact** : un contrat
    qui vérifierait « au moins ces blocs » laisserait disparaître l'un d'eux
    sans rien dire.
    """

    #: Ce que NeoMundi peut documenter du référentiel, avec son dénominateur.
    couverture: dict[str, Any]
    #: Ce qui reste à la charge du client.
    travail_restant: dict[str, Any]
    #: Les heures potentiellement évitées, en fourchette et avec leur état.
    heures: dict[str, Any]
    #: Les fourchettes économiques — ou `non_calculable`, et pourquoi.
    economie: dict[str, Any]
    #: Les hypothèses et les limites, jamais repliées.
    hypotheses_et_limites: dict[str, Any]
    #: Le niveau de qualification, dérivé, avec ses trois axes.
    qualification: dict[str, Any]

    def pour_restitution(self) -> dict[str, Any]:
        return {
            "contrat": "neomundi.restitution",
            "version": 1,
            "couverture_technique": self.couverture,
            "travail_restant": self.travail_restant,
            "heures_potentiellement_evitees": self.heures,
            "economie": self.economie,
            "hypotheses_et_limites": self.hypotheses_et_limites,
            "niveau_de_qualification": self.qualification,
            "ce_que_ce_CONTRAT_N_AUTORISE_PAS": [
                "🔴 Aucun verdict de conformite juridique. Le contrat porte une "
                "contribution DOCUMENTAIRE a une obligation, jamais un "
                "`compliant`.",
                "🔴 Aucun pourcentage sans son DENOMINATEUR et son perimetre. "
                "Un taux nu est le plus trompeur des chiffres honnetes.",
                "🔴 Aucun nombre sans son etat. Un chiffre sorti d un modele a "
                "l air d une mesure quand rien ne le distingue.",
                "🔴 Aucune arithmetique sur les nombres transportes. Recalculer "
                "ici creerait un second moteur, et le jour ou les deux "
                "divergent, personne ne sait lequel a raison.",
                "⚠ Aucun prix invente. Les sorties economiques sortent "
                "`non_calculable` tant qu aucun prix n est declare.",
            ],
        }


def assembler(
    *,
    diagnostic: dict[str, Any],
    scenario: str,
    campagne: dict[str, Any] | None = None,
) -> Restitution:
    """Projeter **un** diagnostic déjà calculé vers le contrat de sortie.

    🔴 `diagnostic` est une entrée de `diagnostic/resultats/*/diagnostics.json`,
    produite par la chaîne complète. Ce module la **lit**.

    ⚠ Et il refuse une entrée incomplète plutôt que de combler : un bloc absent
    de la restitution serait lu comme « cette organisation n'a rien », et non
    comme « nous ne le savons pas ».
    """
    attendus = {
        "declaration",
        "profil",
        "potentiel_theorique",
        "situation_declaree",
        "inspection",
        "plancher",
        "plafond",
        "economie_par_scenario",
        "exigences",
        "taches_residuelles",
    }
    manquants = sorted(attendus - set(diagnostic))
    _exiger(
        not manquants,
        f"diagnostic incomplet : {manquants} manquant(s). 🔴 Un bloc absent "
        f"serait lu comme « cette organisation n a rien », et non comme « nous "
        f"ne le savons pas ».",
    )
    _exiger(
        scenario in diagnostic["economie_par_scenario"],
        f"scenario {scenario!r} absent du diagnostic "
        f"({', '.join(sorted(diagnostic['economie_par_scenario']))}).",
    )

    eco = diagnostic["economie_par_scenario"][scenario]
    profil = diagnostic["profil"]
    plancher, plafond = diagnostic["plancher"], diagnostic["plafond"]
    exigences = diagnostic["exigences"]

    # 🔴 L etat economique retenu : le plus faible des etats PUBLIES pour ce
    # scenario, et non celui des heures seules. Lire un seul etat laisserait
    # un maillon plus faible invisible.
    etats_publies = [
        str(valeur)
        for clef, valeur in eco.items()
        if clef.endswith("_etat") and valeur in ETATS
    ]
    _exiger(
        bool(etats_publies),
        f"scenario {scenario!r} : aucun etat economique publie. ⚠ Un nombre "
        f"sans etat ne peut pas etre qualifie.",
    )
    etat_economique = min(etats_publies, key=ETATS.index)

    niveau_connaissance = str(diagnostic["declaration"]["niveau_le_plus_faible"])
    nature = None if campagne is None else str(campagne.get("nature") or "")
    retenu, axes = niveau_de_qualification(
        etat_economique=etat_economique,
        niveau_de_connaissance=niveau_connaissance,
        nature_de_campagne=nature,
    )

    return Restitution(
        couverture={
            "referentiel": "eu-ai-act/2026-07-27",
            "profil": profil["libelle"],
            "exigences_applicables": profil["exigences_applicables"],
            "pourquoi_ce_denominateur": (
                "🔴 Les exigences APPLICABLES a ce profil, et non les 41 "
                "exigences atomiques du referentiel. Un pourcentage calcule "
                "sur le mauvais denominateur est plausible et faux."
            ),
            "exigences_mobilisables": {
                "plancher": plancher["exigences_mobilisables"],
                "plafond": plafond["exigences_mobilisables"],
                "sens": (
                    "le plancher compte toute source INCONNUE comme absente ; "
                    "le plafond la compte comme disponible. L ecart est "
                    "l information utile."
                ),
            },
            "couverture_par_exigence": plancher["couverture"],
            "potentiel_theorique": diagnostic["potentiel_theorique"],
            "sources_d_observation": diagnostic["situation_declaree"]["sources"],
            "constats_inspectes": diagnostic["inspection"]["surclassees"],
        },
        travail_restant={
            "exigences_non_couvertes": plancher["couverture"]["non_couvertes"],
            "exigences_hors_portee_technique": plancher["couverture"][
                "hors_portee_technique"
            ],
            "taches_residuelles": diagnostic["taches_residuelles"],
            "pourquoi_hors_portee_est_DISTINCT": (
                "🔴 « Non couverte » veut dire que NeoMundi pourrait contribuer "
                "et ne le fait pas encore ; « hors portee technique » veut dire "
                "qu aucun instrument ne peut y contribuer. Les confondre "
                "promettrait un travail impossible."
            ),
        },
        heures={
            "plancher": eco["plancher_heures_evitees"],
            "plafond": eco["plafond_heures_evitees"],
            "etat": eco["plancher_heures_evitees_etat"],
            "scenario": scenario,
            "reference_annuelle": {
                "plancher": eco["plancher_reference"],
                "plafond": eco["plafond_reference"],
                "etat": eco["plancher_reference_etat"],
            },
            "ce_que_ces_heures_NE_SONT_PAS": (
                "🔴 Elles ne sont pas mesurees. Elles viennent de durees "
                "`estime` combinees a des parametres de modele, et aucun "
                "resultat MACHINE n y est presente comme un gain de temps "
                "HUMAIN : le temps machine est un PLANCHER du residuel, jamais "
                "le residuel."
            ),
        },
        economie={
            "economies_brutes_eur": {
                "plancher": eco["plancher_economies_brutes_eur"],
                "plafond": eco["plafond_economies_brutes_eur"],
                "etat": eco["plancher_economies_brutes_eur_etat"],
            },
            "prix_neomundi_eur": {
                "valeur": eco["plancher_prix_neomundi_eur"],
                "etat": eco["plancher_prix_neomundi_eur_etat"],
            },
            "economies_nettes_eur": {
                "plancher": eco["plancher_economies_nettes_eur"],
                "plafond": eco["plafond_economies_nettes_eur"],
                "etat": eco["plancher_economies_nettes_eur_etat"],
            },
            "roi": {
                "plancher": eco["plancher_roi"],
                "plafond": eco["plafond_roi"],
                "etat": eco["plancher_roi_etat"],
            },
            "etp_libere": {
                "plancher": eco["plancher_etp_libere"],
                "plafond": eco["plafond_etp_libere"],
                "etat": eco["plancher_etp_libere_etat"],
            },
            "alertes": eco["plancher_alertes"],
        },
        hypotheses_et_limites={
            "scenario": scenario,
            "reserves_declaratives": diagnostic["declaration"]["reserves"],
            "contradictions_declaratives": diagnostic["declaration"][
                "contradictions"
            ],
            "desaccords_d_inspection": diagnostic["inspection"][
                "contradictions_declaration_constat"
            ],
            "constats_ecartes": diagnostic["inspection"]["constats_ecartes"],
            "campagne": campagne,
            # ⚠ `profil`, et non `exigences` : le bloc `exigences` de
            # l artefact est une LISTE d exigences, et le decompte des
            # applicabilites indeterminees vit dans le profil. Je l avais lu au
            # mauvais endroit, et un `.get` sur une liste l a dit tout de suite.
            "exigences_indeterminees": profil["applicabilite_indeterminee"],
            "exigences_detaillees": len(exigences),
        },
        qualification={
            "niveau": retenu,
            "ce_que_ce_niveau_veut_dire": POURQUOI_CHAQUE_NIVEAU[retenu],
            "par_axe": axes,
            "domaine_ferme": list(NIVEAUX_DE_QUALIFICATION),
            "niveaux_HORS_PORTEE_aujourd_hui": list(NIVEAUX_HORS_PORTEE),
            "pourquoi_hors_portee": (
                "🔴 `mesure_humaine` exige une campagne de TERRAIN recevable, et "
                "aucune n a eu lieu. `valide_par_un_tiers` l exige d abord, puis "
                "une relecture externe. ⚠ Le domaine decrit ce que le contrat "
                "sait PORTER, pas ce que le dispositif sait PRODUIRE — et le "
                "dire vaut mieux que de laisser croire que le plafond est "
                "proche."
            ),
        },
    )
