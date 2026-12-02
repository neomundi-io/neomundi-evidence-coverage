"""`E6` — déclarer une **campagne expérimentale**, et juger sa recevabilité.

## 🔴 Ce que ce module ajoute, et ce qu'il refuse d'ajouter

Le chemin d'acquisition existait déjà : `scripts/importer_grille_c06.py` lit une
grille remplie, refuse ce qui ne se tient pas, et agrège par tâche × bras. 🟢 Il
**fonctionne**, et il n'est pas reconstruit ici.

⚠ **Ce qui lui manquait est son enveloppe.** Une grille arrivait avec un
`--source` en texte libre : rien ne disait sur **quel périmètre** elle avait été
produite, dans **quelles conditions**, par des participants de **quelle
compétence**, ni **à quelles exclusions** la campagne s'était astreinte. Des
durées sans ces quatre choses ne sont pas un résultat expérimental — ce sont des
nombres.

## 🔴 La recevabilité est DÉRIVÉE, jamais déclarée

Une campagne se **déclare** ; sa recevabilité se **lit** dans ce qu'elle porte.

**`recevable`** — les conditions tiennent, et les résultats peuvent nourrir le
catalogue des durées.

**`degradee`** — elle se tient, mais une condition nommée l'affaiblit. Elle est
exploitable **en le disant**.

**`irrecevable`** — une condition indispensable manque, et rien n'en sort.

⚠ **`degradee` n'est pas une politesse.** Une campagne à bras non contrebalancés
mesure *aussi* un effet d'apprentissage ; la refuser gaspillerait une donnée
rare, et l'accepter en silence surévaluerait le gain. Elle entre donc, **et son
affaiblissement voyage avec elle**.

## 🔴 Et le garde-fou qui compte le plus : la **nature**

Une campagne déclare si elle est `synthetique` ou de `terrain`, et cette
déclaration **plafonne** l'état que ses résultats peuvent atteindre —
`simule` pour la première, `mesure` pour la seconde.

⚠ **Mesuré le 2026-12-02** : sans elle, l'import tamponnait `mesure` sur les
durées **inventées** de la grille d'épreuve, au seul vu du nombre de séances.
Trois séances inventées produisaient un état qui garantit *« chronométré, avec
protocole »*. 🔴 Le défaut était **antérieur à ce lot** : rien ne distinguait
une campagne d'épreuve d'une campagne de terrain.

## 🔴 Ce qu'aucun contrôle mécanique ne peut vérifier

Qu'une durée ait **réellement** été chronométrée. Une grille remplie de mémoire
produit exactement la même forme. C'est la limite propre à toute donnée
déclarative, et le protocole la nomme plutôt que de la masquer :
*une case vide est une information ; une case remplie de mémoire est une
**fausse mesure***.

⚠ Ce module ne la lève pas. Il rend seulement **attribuable** ce qui est
déclaré : un profil de participant, une date, un périmètre, un ordre de bras —
donc contestable auprès de quelqu'un.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

__all__ = [
    "CONDITIONS_INDISPENSABLES",
    "CRITERES_DE_QUALITE",
    "FACTEURS_DE_BIAIS",
    "NATURES",
    "NIVEAUX_DE_COMPETENCE",
    "ORDRES_DES_BRAS",
    "ORDRES_QUI_CONTREBALANCENT",
    "PARTICIPANTS_MINIMUM",
    "PLAFOND_PAR_NATURE",
    "PROFILS_DE_PARTICIPANT",
    "VERDICTS_DE_RECEVABILITE",
    "Campagne",
    "CampagneRefusee",
    "Participant",
    "charger",
    "depuis_declaration",
]

#: 🔴 Domaine **FERMÉ** de la nature d'une campagne, et c'est le garde-fou le
#: plus important de ce module.
#:
#: | nature | ce qu'elle produit, au MIEUX |
#: |---|---|
#: | `synthetique` | `simule` — une cohérence interne de modèle, rien de plus |
#: | `terrain` | `mesure`, si les répétitions suffisent |
#:
#: ⚠ **Mesuré le 2026-12-02** : sans cette distinction, l'import tamponnait
#: `mesure` sur les durées **inventées** de la grille d'épreuve, au seul vu du
#: nombre de séances. Trois séances inventées produisaient un état qui garantit
#: « chronométré, avec protocole et au moins trois répétitions ».
NATURES: tuple[str, ...] = ("synthetique", "terrain")

#: 🔴 Le plafond d'état par nature. Un plafond, et non une valeur : une
#: campagne de terrain **peut** rester sous `mesure` faute de répétitions.
#:
#: ⚠ `simule` et non `estime` pour une synthétique : `estime` est *« un dire
#: d'expert interne ; une personne en répond »*. Personne ne répond d'un nombre
#: inventé pour éprouver un chemin d'import.
PLAFOND_PAR_NATURE: dict[str, str] = {
    "synthetique": "simule",
    "terrain": "mesure",
}

#: 🔴 Domaine **FERMÉ** des profils que le protocole sait employer. Les quatre
#: que la mission nomme, et pas un cinquième improvisé : un profil inconnu ne
#: se rattacherait à aucun critère de compétence.
PROFILS_DE_PARTICIPANT: tuple[str, ...] = (
    "consultant_conformite",
    "juriste",
    "dpo",
    "ingenieur",
)

#: Domaine fermé des niveaux de compétence déclarés.
#:
#: ⚠ C'est une **déclaration**, pas une évaluation. Nous ne testons pas la
#: compétence d'un participant ; nous enregistrons ce qu'il déclare, et le
#: rendons donc contestable.
NIVEAUX_DE_COMPETENCE: tuple[str, ...] = ("junior", "confirme", "senior")

#: 🔴 Domaine fermé de l'ordre des bras — et c'est **la** défense contre le
#: biais le plus sûr de ce protocole.
#:
#: ⚠ La colonne `ordre_des_bras` existait déjà dans la grille d'import, **et
#: n'était jamais lue**. Une colonne exigée puis ignorée est pire qu'une colonne
#: absente : elle fait croire à l'opérateur que l'information sert.
ORDRES_DES_BRAS: tuple[str, ...] = (
    "manuel_d_abord",
    "assiste_d_abord",
    "contrebalance",
)

#: Le seul ordre qui **neutralise** l'effet d'apprentissage. Les deux autres le
#: laissent agir dans un sens connu, et la campagne sort donc `degradee`.
ORDRES_QUI_CONTREBALANCENT: tuple[str, ...] = ("contrebalance",)

#: 🔴 Le nombre de participants **distincts** sous lequel une campagne ne peut
#: pas prétendre mesurer autre chose qu'une personne.
#:
#: ⚠ À ne pas confondre avec `SEANCES_MINIMALES` de l'import, qui borne les
#: **répétitions** d'un même couple tâche × bras. Trois séances d'une seule
#: personne mesurent *cette* personne ; c'est une observation valable, et ce
#: n'est pas une mesure de la tâche.
PARTICIPANTS_MINIMUM = 2

#: Domaine fermé des verdicts, du plus fort au plus faible.
VERDICTS_DE_RECEVABILITE: tuple[str, ...] = (
    "recevable",
    "degradee",
    "irrecevable",
)

#: 🔴 Ce sans quoi une campagne n'a **rien** mesuré. Leur absence rend
#: `irrecevable`, et non `degradee` : un périmètre inconnu ne se compense pas.
CONDITIONS_INDISPENSABLES: tuple[str, ...] = (
    "referentiel",
    "taches",
    "participants",
    "criteres_de_qualite",
    "ouverte_le",
)

#: Les critères par lesquels on décide que les **deux bras ont produit
#: l'équivalent**. Sans eux, l'écart de durée ne mesure pas un gain : il mesure
#: deux travaux différents.
#:
#: ⚠ Ils sont **déclarés par la campagne** et contrôlés ligne à ligne par
#: l'import, qui compare `elements_produits` à `elements_attendus`.
CRITERES_DE_QUALITE: tuple[str, ...] = (
    "elements_de_preuve_tous_presents",
    "tracabilite_vers_la_source",
    "relecture_par_un_pair",
    "livrable_presentable_a_un_auditeur",
)

#: 🔴 Les facteurs susceptibles de **biaiser** le résultat, et le sens du biais.
#: Chacun doit être déclaré par la campagne — même pour dire qu'il n'est pas
#: maîtrisé.
#:
#: ⚠ Un facteur non déclaré est le pire des trois cas : déclaré maîtrisé il est
#: contestable, déclaré non maîtrisé il est visible, et absent il est invisible.
FACTEURS_DE_BIAIS: dict[str, str] = {
    "effet_d_apprentissage": (
        "le second bras profite de la familiarite acquise au premier. Sens du "
        "biais : SURESTIME le gain quand le bras assiste passe en second. "
        "Neutralise par `contrebalance`, et par lui seul."
    ),
    "familiarite_avec_l_outil": (
        "un participant qui connait deja NeoMundi va plus vite que le client "
        "median. Sens : SURESTIME le gain."
    ),
    "familiarite_avec_le_referentiel": (
        "un participant qui connait deja l exigence va vite dans les DEUX "
        "bras. Sens : SOUS-ESTIME le gain, le bras manuel etant anormalement "
        "rapide."
    ),
    "attente_de_resultat": (
        "un participant qui sait ce que la campagne cherche a demontrer peut "
        "l orienter, sans intention. Sens : SURESTIME le gain. Attenue en ne "
        "declarant PAS l hypothese aux participants."
    ),
    "selection_des_exigences": (
        "choisir les exigences que NeoMundi couvre le mieux. Sens : SURESTIME "
        "le gain. Attenue par un tirage declare sur le perimetre entier."
    ),
    "interruption_et_multitache": (
        "le temps ECOULE enfle sans que le temps HUMAIN ACTIF bouge. Sens : "
        "aucun sur l actif, fort sur l ecoule. C est la raison pour laquelle "
        "les deux sont collectes separement."
    ),
    "fatigue": (
        "deux bras dans la meme seance degradent le second. Sens : SOUS-ESTIME "
        "le gain quand l assiste passe en second. Attenue par un delai de "
        "latence declare entre les bras."
    ),
}


class CampagneRefusee(ValueError):
    """La déclaration de campagne ne se tient pas, ou porte une identité."""


def _exiger(condition: bool, message: str) -> None:
    if not condition:
        raise CampagneRefusee(message)


#: ⚠ Un identifiant de **rôle**, jamais un nom. Même règle que l'import : une
#: grille et une campagne peuvent circuler, une identité non.
LONGUEUR_PARTICIPANT_MAX = 24


@dataclass(frozen=True)
class Participant:
    """Un participant, par son **rôle** et sa compétence déclarée.

    🔴 Jamais par son identité. `identifiant` est un identifiant de rôle, borné
    en longueur et sans espace — un prénom suivi d'un nom est refusé.
    """

    identifiant: str
    profil: str
    competence: str
    #: Déclare si le participant connaissait déjà NeoMundi. ⚠ Obligatoire :
    #: c'est l'un des facteurs de biais, et son absence le rend invisible.
    connaissait_deja_neomundi: bool
    #: Déclare s'il connaissait déjà le référentiel visé.
    connaissait_deja_le_referentiel: bool

    def __post_init__(self) -> None:
        _exiger(
            bool(self.identifiant.strip()),
            "participant sans identifiant de role.",
        )
        _exiger(
            len(self.identifiant) <= LONGUEUR_PARTICIPANT_MAX,
            f"participant {self.identifiant!r} : {len(self.identifiant)} "
            f"caracteres. 🔴 Un identifiant de ROLE suffit — une campagne peut "
            f"circuler, une identite non.",
        )
        _exiger(
            " " not in self.identifiant,
            f"participant {self.identifiant!r} porte une espace. ⚠ Un prenom "
            f"suivi d un nom est une identite ; un identifiant de role n en "
            f"est pas une.",
        )
        _exiger(
            self.profil in PROFILS_DE_PARTICIPANT,
            f"profil {self.profil!r} hors du domaine ferme "
            f"({', '.join(PROFILS_DE_PARTICIPANT)}). 🔴 Un profil inconnu ne se "
            f"rattacherait a aucun critere de competence.",
        )
        _exiger(
            self.competence in NIVEAUX_DE_COMPETENCE,
            f"competence {self.competence!r} hors du domaine ferme "
            f"({', '.join(NIVEAUX_DE_COMPETENCE)}).",
        )

    def pour_restitution(self) -> dict[str, Any]:
        return {
            "role": self.identifiant,
            "profil": self.profil,
            "competence_declaree": self.competence,
            "connaissait_deja_neomundi": self.connaissait_deja_neomundi,
            "connaissait_deja_le_referentiel": (
                self.connaissait_deja_le_referentiel
            ),
        }


@dataclass(frozen=True)
class Campagne:
    """Une campagne expérimentale déclarée, et sa recevabilité **dérivée**."""

    identifiant: str
    #: 🔴 `synthetique` ou `terrain`. Déclarée, obligatoire, et **sans défaut** :
    #: un défaut à `terrain` ferait passer une épreuve pour une mesure, et un
    #: défaut à `synthetique` ferait perdre une mesure réelle en silence.
    nature: str
    referentiel: str
    #: Les tâches du catalogue que la campagne chronomètre.
    taches: tuple[str, ...]
    #: Les exigences du périmètre. ⚠ Vide est permis et **dégrade** : une
    #: campagne qui ne dit pas sur quelles exigences elle a porté ne permet pas
    #: de juger du biais de sélection.
    exigences: tuple[str, ...]
    participants: tuple[Participant, ...]
    ordre_des_bras: str
    criteres_de_qualite: tuple[str, ...]
    ouverte_le: str
    #: Les facteurs de biais déclarés : nom → maîtrisé ou non, avec la mesure
    #: prise. 🔴 Un facteur du domaine non déclaré **dégrade**.
    biais_declares: dict[str, str]
    #: Ce que la campagne s'interdit de mesurer, et pourquoi.
    exclusions: tuple[str, ...]
    #: Le délai déclaré entre les deux bras, en heures. ⚠ `None` = non déclaré.
    latence_entre_bras_h: float | None = None
    clos_le: str | None = None
    note: str = ""
    provenance: dict[str, Any] = field(default_factory=dict)

    # -- contrat de forme ------------------------------------------------
    def __post_init__(self) -> None:
        _exiger(
            bool(self.identifiant.strip()),
            "campagne sans identifiant.",
        )
        _exiger(
            self.nature in NATURES,
            f"campagne {self.identifiant!r} : nature {self.nature!r} hors du "
            f"domaine ferme ({', '.join(NATURES)}). 🔴 Sans elle, une grille "
            f"d epreuve produit des `mesure` — mesure le 2026-12-02.",
        )
        _exiger(
            bool(self.referentiel.strip()),
            f"campagne {self.identifiant!r} : aucun `referentiel`. 🔴 Des "
            f"durees sans referentiel ne se rattachent a aucune exigence.",
        )
        _exiger(
            bool(self.taches),
            f"campagne {self.identifiant!r} : aucune tache. 🔴 Le catalogue est "
            f"l unique point d entree des durees dans le moteur.",
        )
        _exiger(
            bool(self.participants),
            f"campagne {self.identifiant!r} : aucun participant.",
        )
        _exiger(
            self.ordre_des_bras in ORDRES_DES_BRAS,
            f"campagne {self.identifiant!r} : `ordre_des_bras` "
            f"{self.ordre_des_bras!r} hors du domaine ferme "
            f"({', '.join(ORDRES_DES_BRAS)}).",
        )
        inconnus = sorted(set(self.criteres_de_qualite) - set(CRITERES_DE_QUALITE))
        _exiger(
            not inconnus,
            f"campagne {self.identifiant!r} : critere(s) de qualite {inconnus} "
            f"hors du domaine ferme. 🔴 Un critere improvise ne serait pas "
            f"controlable ligne a ligne par l import.",
        )
        _exiger(
            bool(self.criteres_de_qualite),
            f"campagne {self.identifiant!r} : aucun critere de qualite. 🔴 Sans "
            f"eux, l ecart de duree entre les bras ne mesure pas un GAIN : il "
            f"mesure deux travaux differents.",
        )
        _exiger(
            _est_une_date(self.ouverte_le),
            f"campagne {self.identifiant!r} : `ouverte_le` "
            f"{self.ouverte_le!r} n est pas une date `AAAA-MM-JJ`.",
        )
        _exiger(
            self.clos_le is None or _est_une_date(self.clos_le),
            f"campagne {self.identifiant!r} : `clos_le` {self.clos_le!r} n est "
            f"pas une date `AAAA-MM-JJ`.",
        )
        if self.clos_le is not None:
            _exiger(
                self.clos_le >= self.ouverte_le,
                f"campagne {self.identifiant!r} : close le {self.clos_le} et "
                f"ouverte le {self.ouverte_le}. ⚠ Une campagne qui se ferme "
                f"avant de s ouvrir signale une saisie, pas une experience.",
            )
        biais_inconnus = sorted(set(self.biais_declares) - set(FACTEURS_DE_BIAIS))
        _exiger(
            not biais_inconnus,
            f"campagne {self.identifiant!r} : facteur(s) de biais "
            f"{biais_inconnus} hors du domaine ferme. ⚠ Le domaine se complete "
            f"dans `FACTEURS_DE_BIAIS`, avec le SENS du biais — un facteur sans "
            f"sens declare ne se corrige pas.",
        )
        _exiger(
            self.latence_entre_bras_h is None or self.latence_entre_bras_h >= 0,
            f"campagne {self.identifiant!r} : latence negative entre les bras.",
        )
        roles = [p.identifiant for p in self.participants]
        _exiger(
            len(roles) == len(set(roles)),
            f"campagne {self.identifiant!r} : deux participants portent le "
            f"meme identifiant de role. ⚠ Le decompte des participants "
            f"DISTINCTS en dependrait.",
        )

    def plafond_d_etat(self) -> str:
        """L'état le plus fort qu'un résultat de cette campagne puisse porter.

        🔴 Un **plafond**, pas une valeur. Une campagne de terrain dont un
        couple tâche × bras n'atteint pas les répétitions minimales reste sous
        ce plafond — le plafond ne promet rien, il interdit.
        """
        return PLAFOND_PAR_NATURE[self.nature]

    def pourquoi_ce_plafond(self) -> str:
        if self.nature == "synthetique":
            return (
                "🔴 Campagne SYNTHETIQUE : ses durees sont inventees pour "
                "eprouver le chemin d acquisition. Leur plafond est `simule` — "
                "une coherence interne de modele, et rien de plus. ⚠ Pas meme "
                "`estime` : `estime` est un dire d expert dont une personne "
                "repond, et personne ne repond d un nombre d epreuve."
            )
        return (
            "🟢 Campagne de TERRAIN : ses durees peuvent atteindre `mesure`, a "
            "condition d au moins trois repetitions par couple tache x bras. "
            "En deca, elles sortent `declare`."
        )

    # -- recevabilité, DÉRIVÉE -------------------------------------------
    def recevabilite(self) -> tuple[str, tuple[str, ...]]:
        """Le verdict, et **toutes** les raisons qui l'ont formé.

        🔴 Dérivé, jamais déclaré. Une campagne qui porterait son propre
        verdict pourrait se déclarer recevable — et la seule chose qu'un
        verdict déclaré mesure, c'est l'optimisme de celui qui le déclare.
        """
        refus: list[str] = []
        affaiblissements: list[str] = []

        distincts = len({p.identifiant for p in self.participants})
        if distincts < PARTICIPANTS_MINIMUM:
            refus.append(
                f"🔴 {distincts} participant(s) distinct(s) sur "
                f"{PARTICIPANTS_MINIMUM} requis. Les seances d une seule "
                f"personne mesurent CETTE personne — c est une observation "
                f"valable, et ce n est pas une mesure de la tache."
            )

        if self.clos_le is None:
            affaiblissements.append(
                "⚠ Campagne NON CLOSE : des seances peuvent encore s y "
                "ajouter, donc ses agregats peuvent changer. Exploitable, a "
                "condition de redater le resultat a chaque reprise."
            )

        if self.ordre_des_bras not in ORDRES_QUI_CONTREBALANCENT:
            sens = (
                "SURESTIME" if self.ordre_des_bras == "assiste_d_abord" else "SOUS-ESTIME"
            )
            affaiblissements.append(
                f"⚠ Ordre des bras `{self.ordre_des_bras}` : l effet "
                f"d apprentissage n est pas neutralise, et il {sens} le gain. "
                f"Seul `contrebalance` le neutralise."
            )

        if not self.exigences:
            affaiblissements.append(
                "⚠ Aucune exigence nommee : le biais de SELECTION ne peut pas "
                "etre juge. Rien ne dit si les exigences retenues sont celles "
                "que NeoMundi couvre le mieux."
            )

        non_declares = sorted(set(FACTEURS_DE_BIAIS) - set(self.biais_declares))
        if non_declares:
            affaiblissements.append(
                f"⚠ {len(non_declares)} facteur(s) de biais non declare(s) : "
                f"{', '.join(non_declares)}. Un facteur absent est INVISIBLE, "
                f"la ou un facteur declare non maitrise reste contestable."
            )

        if self.latence_entre_bras_h is None:
            affaiblissements.append(
                "⚠ Latence entre les bras non declaree : la FATIGUE ne peut "
                "pas etre ecartee, et elle sous-estime le gain quand le bras "
                "assiste passe en second."
            )

        tous_familiers = all(p.connaissait_deja_neomundi for p in self.participants)
        if tous_familiers:
            affaiblissements.append(
                "⚠ TOUS les participants connaissaient deja NeoMundi : le gain "
                "mesure est celui d un utilisateur forme, pas d un client "
                "median. Sens du biais : SURESTIME."
            )

        if refus:
            return "irrecevable", tuple(refus + affaiblissements)
        if affaiblissements:
            return "degradee", tuple(affaiblissements)
        return "recevable", ()

    def pour_restitution(self) -> dict[str, Any]:
        verdict, raisons = self.recevabilite()
        return {
            "campagne": self.identifiant,
            "nature": self.nature,
            "plafond_d_etat": self.plafond_d_etat(),
            "pourquoi_ce_plafond": self.pourquoi_ce_plafond(),
            "referentiel": self.referentiel,
            "taches": list(self.taches),
            "exigences": list(self.exigences),
            "participants": [p.pour_restitution() for p in self.participants],
            "participants_distincts": len(
                {p.identifiant for p in self.participants}
            ),
            "ordre_des_bras": self.ordre_des_bras,
            "contrebalance": self.ordre_des_bras in ORDRES_QUI_CONTREBALANCENT,
            "criteres_de_qualite": list(self.criteres_de_qualite),
            "ouverte_le": self.ouverte_le,
            "clos_le": self.clos_le,
            "latence_entre_bras_h": self.latence_entre_bras_h,
            "biais_declares": dict(self.biais_declares),
            "biais_NON_declares": sorted(
                set(FACTEURS_DE_BIAIS) - set(self.biais_declares)
            ),
            "exclusions": list(self.exclusions),
            "recevabilite": verdict,
            "pourquoi": list(raisons),
            "provenance": dict(self.provenance),
            "ce_que_cette_campagne_N_ETABLIT_PAS": [
                "🔴 Qu une duree ait REELLEMENT ete chronometree. Une grille "
                "remplie de memoire produit exactement la meme forme, et aucun "
                "controle mecanique ne les distingue. Le protocole le nomme : "
                "une case vide est une information ; une case remplie de "
                "memoire est une FAUSSE MESURE.",
                "🔴 Que la competence declaree d un participant soit exacte. "
                "Nous l enregistrons, nous ne l evaluons pas — et c est "
                "pourquoi elle est attribuable, donc contestable.",
                "⚠ Qu un gain mesure sur ces taches se transporte a d autres. "
                "Le catalogue porte sept taches ; une campagne n en couvre que "
                "celles qu elle nomme.",
            ],
            "note": self.note,
        }


def _est_une_date(valeur: str) -> bool:
    try:
        date.fromisoformat(valeur)
    except (TypeError, ValueError):
        return False
    return True


def depuis_declaration(brut: dict[str, Any]) -> Campagne:
    """Bâtir une campagne depuis sa déclaration, en refusant ce qui manque.

    🔴 Les clefs sont un domaine **fermé** : une clef inconnue est refusée et
    non ignorée. Une clef ignorée fait croire qu'elle agit — c'est exactement le
    défaut qu'avaient `ordre_des_bras`, `elements_attendus` et
    `elements_produits` dans la grille d'import avant ce lot.
    """
    _exiger(isinstance(brut, dict), "une declaration de campagne est un objet.")

    obligatoires = {
        "campagne",
        "nature",
        "referentiel",
        "taches",
        "participants",
        "ordre_des_bras",
        "criteres_de_qualite",
        "ouverte_le",
    }
    optionnelles = {
        "exigences",
        "biais_declares",
        "exclusions",
        "latence_entre_bras_h",
        "clos_le",
        "note",
        "provenance",
        # ⚠ Les clefs de prose du document, tolerees : elles declarent ce que
        # le fichier est, et aucune n alimente le moteur.
        "document",
        "schema_version",
        "ce_que_ce_fichier_est",
        "ce_que_ce_fichier_N_EST_PAS",
    }
    manquantes = sorted(obligatoires - set(brut))
    _exiger(
        not manquantes,
        f"declaration de campagne incomplete : {manquantes} manquant(s). 🔴 "
        f"Chacune est une CONDITION, pas un ornement — sans elles, des durees "
        f"ne sont pas un resultat experimental.",
    )
    inconnues = sorted(set(brut) - obligatoires - optionnelles)
    _exiger(
        not inconnues,
        f"declaration de campagne : clef(s) {inconnues} hors du domaine ferme. "
        f"⚠ Une clef inconnue serait ignoree en silence, et une clef ignoree "
        f"fait croire qu elle agit.",
    )

    participants = tuple(
        Participant(
            identifiant=str(p.get("role") or p.get("identifiant") or ""),
            profil=str(p.get("profil") or ""),
            competence=str(p.get("competence") or ""),
            connaissait_deja_neomundi=_booleen(
                p, "connaissait_deja_neomundi", obligatoire=True
            ),
            connaissait_deja_le_referentiel=_booleen(
                p, "connaissait_deja_le_referentiel", obligatoire=True
            ),
        )
        for p in brut["participants"]
    )

    latence = brut.get("latence_entre_bras_h")
    return Campagne(
        identifiant=str(brut["campagne"]),
        nature=str(brut["nature"]),
        referentiel=str(brut["referentiel"]),
        taches=tuple(str(x) for x in brut["taches"]),
        exigences=tuple(str(x) for x in (brut.get("exigences") or ())),
        participants=participants,
        ordre_des_bras=str(brut["ordre_des_bras"]),
        criteres_de_qualite=tuple(str(x) for x in brut["criteres_de_qualite"]),
        ouverte_le=str(brut["ouverte_le"]),
        biais_declares={
            str(k): str(v) for k, v in (brut.get("biais_declares") or {}).items()
        },
        exclusions=tuple(str(x) for x in (brut.get("exclusions") or ())),
        latence_entre_bras_h=None if latence is None else float(latence),
        clos_le=None if brut.get("clos_le") is None else str(brut["clos_le"]),
        note=str(brut.get("note") or ""),
        provenance=dict(brut.get("provenance") or {}),
    )


def _booleen(source: dict[str, Any], clef: str, *, obligatoire: bool) -> bool:
    """Lire un booléen **déclaré**, et refuser son absence.

    ⚠ Un défaut à `False` serait pire que le refus : il déclarerait, à la place
    du participant, qu'il ne connaissait pas NeoMundi — et ce défaut va dans le
    sens qui *flatte* la mesure.
    """
    if clef not in source:
        _exiger(
            not obligatoire,
            f"participant {source.get('role')!r} : `{clef}` non declare. 🔴 "
            f"Aucune valeur par defaut : un defaut a `false` declarerait a la "
            f"place du participant, et dans le sens qui flatte le resultat.",
        )
        return False
    valeur = source[clef]
    _exiger(
        isinstance(valeur, bool),
        f"participant {source.get('role')!r} : `{clef}` vaut {valeur!r}, et un "
        f"booleen est attendu.",
    )
    return bool(valeur)


def charger(chemin: Path) -> Campagne:
    """Charger une campagne depuis son fichier, avec son empreinte.

    🟢 L'empreinte du **fichier de déclaration** entre dans la provenance : un
    résultat cite la campagne, et la campagne peut être rejouée à l'octet.
    """
    _exiger(
        chemin.is_file(),
        f"{chemin} : aucune declaration de campagne. ⚠ L acquisition est alors "
        f"NON TESTEE, et ce n est pas l absence d une campagne.",
    )
    octets = chemin.read_bytes()
    brut = json.loads(octets.decode("utf-8"))
    campagne = depuis_declaration(brut)
    return Campagne(
        identifiant=campagne.identifiant,
        nature=campagne.nature,
        referentiel=campagne.referentiel,
        taches=campagne.taches,
        exigences=campagne.exigences,
        participants=campagne.participants,
        ordre_des_bras=campagne.ordre_des_bras,
        criteres_de_qualite=campagne.criteres_de_qualite,
        ouverte_le=campagne.ouverte_le,
        biais_declares=campagne.biais_declares,
        exclusions=campagne.exclusions,
        latence_entre_bras_h=campagne.latence_entre_bras_h,
        clos_le=campagne.clos_le,
        note=campagne.note,
        provenance={
            **campagne.provenance,
            "fichier": chemin.name,
            "sha256": hashlib.sha256(octets).hexdigest(),
        },
    )
