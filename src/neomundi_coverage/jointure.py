"""P7 — la jointure exigence × capacite × voie × situation, et sa fourchette.

## 🔴 La question, et elle a change de forme

La premiere version demandait : *« pour la TOPOLOGIE que mon client execute,
quelles capacites sont mobilisables ? »*. Elle a produit une mesure qui
l invalide.

> **Mesure du 2026-12-02 :** sur le profil de reference, **onze** exigences
> contributives sur quinze etaient degradees par le proxy
> `sensible_a_la_topologie`, alors qu **AUCUNE** exigence contributive ne depend
> de la voie `connecteur`.

🔴 **La topologie n etait donc pas la bonne variable.** Elle gouverne **une**
source d observations parmi plusieurs. La question juste est :

> **Pour la SITUATION de mon client -- quelles sources d observation existent
> chez lui -- quelles capacites documentaires sont mobilisables, et laquelle
> manque ?**

## Le proxy est SUPPRIME, et remplace par une donnee declaree

| | avant : `sensible_a_la_topologie` | apres : `voie_de_production` |
|---|---|---|
| d ou vient la valeur | **devinee** | **declaree** au registre |
| ce qu elle regarde | une capacite est liee a une topologie | ce qui PRODUIT la preuve |
| exigences degradees a tort | **11** | **0** |

⚠ **La donnee ne manquait pas : elle etait NON STRUCTUREE.** Le champ
`composant` du registre nomme le composant producteur des 41 capacites, en texte
libre. Le registre `2026-12-02` la rend **fermee**.

## Les cinq prerequis, et pourquoi deux sont DERIVES

Une voie dit *ce qui produit* la preuve. Un **prerequis** dit *ce qui doit
exister chez le client*.

| prerequis | satisfait quand | derive ? |
|---|---|---|
| `observation_par_connecteur` | la source `connecteur` est disponible | non |
| `observation_par_campagne` | la source `campagne` est disponible | non |
| `observation_quelconque` | `connecteur` **OU** `campagne` | 🟢 **oui** |
| `dossier_assemble` | source `dossier` **ET** une observation | 🟢 **oui** |
| `aucun` | toujours | -- |
| `impossible` | jamais -- la capacite est declaree sans temoin | -- |

🔴 **`observation_quelconque` est le coeur de la correction.** Dix-huit
capacites sur trente-sept en dependent, et elles se satisfont d une observation
**quelle que soit son origine**. Le proxy les degradait des que le connecteur
n observait pas, **meme avec une campagne Station en cours**.

## 🔴 L incertitude est une FOURCHETTE, jamais une decision cachee

La disponibilite d une source est un fait d **engagement**, pas de code. Deux
des trois ne sont pas derivables :

| source | d ou vient son etat |
|---|---|
| `connecteur` | 🟢 **DERIVE de la matrice** : une topologie qui observe suffit |
| `campagne` | 🔴 **DECLARE**. Rien dans le code ne sait si une campagne tourne |
| `dossier` | 🔴 **DECLARE**. Rien ne sait si un dossier est assemble |

Chacune porte donc trois etats : `disponible`, `indisponible`, **`inconnu`**.

Et `inconnu` ne se tranche pas en silence. Il produit **deux bornes**, toutes
deux rendues :

| borne | ce qu elle fait de l inconnu | ce qu elle vaut |
|---|---|---|
| **plancher** | le traite comme **indisponible** | ce qui est **acquis** |
| **plafond** | le traite comme **disponible** | ce qui est **au mieux** |

⚠ C est la discipline deja en service pour `file_de_travail` et
`file_de_travail_elargie` : *« publier la seule etroite ferait paraitre le
travail restant plus petit qu il n est »*. Ici, publier le seul plafond ferait
paraitre la couverture plus grande qu elle n est acquise, et publier le seul
plancher la ferait paraitre plus petite qu elle ne peut etre.

🔴 **Un resultat sans sa fourchette est donc refuse** : `decomptes()` rend
TOUJOURS les deux.

## Les deux lignes qui ne bougent JAMAIS

1. 🔴 **`besoin_hors_portee_technique`** -- l element attendu est
   organisationnel, procedural ou juridique. **Aucune** source ne l etablira, et
   le degrader dirait *« pas encore »* la ou la verite est *« jamais par la
   mesure »* ;
2. 🔴 l **etat** des durees du catalogue. Un prerequis ne compose aucune heure :
   c est le §3.1 du raccord PVE. La situation entre dans les heures par la
   **ventilation de couverture**, et par nulle autre voie.

## Ce que ce module NE fait pas

- **il ne recalcule aucune heure** -- `economie.py` reste inchange ;
- **il ne somme jamais sur les capacites** -- `contribution.py` declare deja
  `par_capacite_mobilisee` NON disjointe, donc diagnostic ;
- **il ne rend aucun verdict de conformite.**
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .applicabilite import Perimetre
from .contribution import Contribution, contribution
from .correspondances import Ligne, Rapprochement
from .registre_capacites import RegistreConsomme
from .topologies import MatriceConsommee, Topologie

# ---------------------------------------------------------------------------
# Les sources, et leur tri-etat
# ---------------------------------------------------------------------------

#: Les sources d observation d un client. Domaine FERME.
SOURCES: tuple[str, ...] = ("connecteur", "campagne", "dossier")

#: 🔴 TROIS etats, et le troisieme est le plus important.
#:
#: ⚠ Sans `inconnu`, une source non renseignee serait traitee comme
#: indisponible -- et un client dont on ignore les campagnes verrait sa
#: couverture annoncee a zero. Un zero se lit comme un resultat.
DISPONIBILITES: tuple[str, ...] = ("disponible", "indisponible", "inconnu")

#: 🔴 La seule source DERIVABLE. Les deux autres sont des faits d engagement.
SOURCE_DERIVEE: str = "connecteur"

# ---------------------------------------------------------------------------
# Les prerequis, et la table qui les relie aux voies du registre
# ---------------------------------------------------------------------------

#: Les prerequis, domaine FERME.
PREREQUIS: tuple[str, ...] = (
    "observation_par_connecteur",
    "observation_par_campagne",
    "observation_quelconque",
    "dossier_assemble",
    "aucun",
    "impossible",
)

#: 🔴 LA TABLE, declaree. Les CLEFS sont les voies du registre canonique, et un
#: controle exige qu elle les couvre TOUTES : une voie sans prerequis ferait
#: deviner le consommateur, et c est le defaut que ce lot vient corriger.
#:
#: ⚠ Elle est ici et non dans le registre, a dessein : « ce qui doit exister
#: chez un client » est une regle de ce moteur, pas un fait du registre. Le
#: registre dit ce qui PRODUIT ; ce moteur dit ce que cela EXIGE.
PREREQUIS_PAR_VOIE: dict[str, str] = {
    "moteur_de_mesure": "observation_quelconque",
    "connecteur": "observation_par_connecteur",
    "campagne": "observation_par_campagne",
    "assemblage_de_dossier": "dossier_assemble",
    "verification_de_dossier": "dossier_assemble",
    "surface_de_lecture": "observation_quelconque",
    "exploitation_de_plateforme": "aucun",
    "aucune": "impossible",
}

#: Les trois verdicts de satisfaction. 🔴 `inconnu` n est pas `non`.
VERDICTS: tuple[str, ...] = ("non", "inconnu", "oui")

#: Les deux bornes de la fourchette. 🔴 Les deux sont TOUJOURS rendues.
BORNES: tuple[str, ...] = ("plancher", "plafond")

#: 🔴 La couverture qui ne se degrade JAMAIS.
COUVERTURE_INTOUCHABLE: str = "besoin_hors_portee_technique"

#: La couverture vers laquelle une exigence degrade quand un prerequis manque.
COUVERTURE_DEGRADEE: str = "besoin_non_couvert"

# ---------------------------------------------------------------------------
# Les paliers : le DIAGNOSTIC de force de demonstration, conserve
# ---------------------------------------------------------------------------

#: Les huit paliers, du plus FAIBLE au plus FORT.
#:
#: ⚠ Ils ne decident plus de la couverture -- c est le role des prerequis. Ils
#: restent un DIAGNOSTIC : ils disent a quel point une capacite est demontree
#: **sur l hote**, la ou le prerequis dit si elle est mobilisable **chez le
#: client**. Deux questions, deux axes.
PALIERS: tuple[str, ...] = (
    # 🔴 Ajoute par `E4`, et c est la correction d un PLANTAGE. `_palier`
    # faisait `max()` sur une liste vide des qu un client ne cablait AUCUNE
    # topologie -- et c est l usage que la docstring de `depuis_topologies`
    # PRESCRIT : « pour un client qui ne cable AUCUNE integration, passer
    # `connecteur='indisponible'` explicitement plutot qu une liste vide ».
    # Le defaut etait donc atteignable par le chemin recommande, et seul le
    # fait que les cinq situations de qualification cablaient toutes une
    # topologie l avait cache.
    "aucune_topologie_cablee",
    # 🔴 Ajoute le 2026-12-03, et c est la scission d une CONFUSION.
    # `hors_perimetre_de_la_matrice` servait de repli a DEUX cas vides de
    # natures opposees : celui ou des capacites existent sans qu aucune
    # topologie ne les lie -- la matrice est en cause -- et celui ou AUCUNE
    # capacite n est rapprochee de l exigence, ou la matrice n a aucune part.
    #
    # ⚠ Le compte etait juste et la lecture fausse : un diagnostic a conclu
    # « 17 exigences n ont aucune capacite qui les documente » alors que 3 en
    # ont, et que les 14 autres relevent de la couche de CORRESPONDANCE.
    # Un nom qui recouvre deux causes ne garde rien.
    "aucune_capacite_rapprochee",
    "hors_perimetre_de_la_matrice",
    "hors_jointure",
    "protege",
    "theorique",
    "qualifie",
    "observe",
    "demontre_par_preuve",
    "verifiable_par_un_tiers",
)

#: 🔴 Exclu du minimum : une capacite que la matrice ne lie a aucune topologie
#: est une lacune de la MATRICE, pas une faiblesse de la topologie.
#:
#: ⚠ `aucune_topologie_cablee` n y est PAS ajoute, et c est deliberе. Quand un
#: client ne cable rien, « rien n est cable » est le diagnostic JUSTE, et
#: l exclure obligerait a inventer un palier de repli. Le contrat de raccord ne
#: justifie qu une seule exclusion, et l elargir sans fondement contractuel
#: aurait affaibli une garantie d `EVIDENCE-002`.
PALIERS_EXCLUS_DU_MINIMUM: tuple[str, ...] = ("hors_perimetre_de_la_matrice",)

#: Les paliers qui temoignent d une mise en oeuvre.
PALIERS_QUI_APPORTENT: tuple[str, ...] = (
    "qualifie",
    "observe",
    "demontre_par_preuve",
    "verifiable_par_un_tiers",
)

#: 🔴 ATTEIGNABLE depuis le 2026-12-03, et sous UNE condition stricte : la
#: matrice doit declarer `verification_autonome: demontre` pour la topologie.
#:
#: ⚠ Cette constante portait un autre nom, et ce nom portait une verite du
#: 2026-11 : `EVPACK-040` gelait l EMISSION du contrat RGC et aucune
#: topologie ne l etablissait. Le gel ne portait PAS sur les contrats DEJA
#: emis -- les observations du 2026-11-26 rendent toujours HTTP 200 sur la
#: route publique, celles du 2026-12-01 rendent 404. Un nom faux dans une
#: constante se propage partout ou elle est lue.
PALIER_DE_VERIFICATION_PAR_UN_TIERS: str = "verifiable_par_un_tiers"

#: Les trois facettes qu une preuve doit toutes porter.
#:
#: 🔴 Un controle les confronte au schema COPIE de la matrice. Sans lui, un
#: renommage de facette ferait lire `None` partout, toutes les topologies
#: s arreteraient a `observe`, et la suite resterait VERTE -- la degradation
#: silencieuse que ce depot a deja payee trois fois.
FACETTES_DE_LA_PREUVE_PRODUITE: tuple[str, ...] = (
    "generation",
    "persistance",
    "relecture",
)


class JointureRefusee(Exception):
    """La jointure ne peut pas avoir lieu, et le refus nomme ce qui manque."""


def _exiger(condition: bool, message: str) -> None:
    if not condition:
        raise JointureRefusee(message)


def _minimum_verdict(verdicts: list[str]) -> str:
    """🔴 Le maillon faible. Les capacites d une exigence documentent ENSEMBLE."""
    return min(verdicts, key=VERDICTS.index) if verdicts else "oui"


# ---------------------------------------------------------------------------
# La situation du client
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Situation:
    """Ce qui EXISTE chez un client -- derive pour une source, declare pour deux.

    🔴 Aucune valeur par defaut. Une situation implicite serait une hypothese
    cachee, et c est exactement ce que la fourchette existe pour empecher.
    """

    libelle: str
    sources: dict[str, str]
    pourquoi: dict[str, str]
    #: Les topologies dont la source `connecteur` a ete derivee, s il y en a.
    topologies: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        manquantes = sorted(set(SOURCES) - set(self.sources))
        _exiger(
            not manquantes,
            f"situation {self.libelle!r} : sources non renseignees {manquantes}. "
            "🔴 Les trois sont exigees, `inconnu` compris : une source omise "
            "serait traitee comme indisponible, et un client dont on ignore les "
            "campagnes verrait sa couverture annoncee a zero.",
        )
        for source, etat in self.sources.items():
            _exiger(
                source in SOURCES,
                f"source {source!r} hors du domaine ferme ({', '.join(SOURCES)})",
            )
            _exiger(
                etat in DISPONIBILITES,
                f"situation {self.libelle!r} : source {source!r} = {etat!r}, hors "
                f"du domaine ferme ({', '.join(DISPONIBILITES)})",
            )
            _exiger(
                bool(self.pourquoi.get(source, "").strip()),
                f"situation {self.libelle!r} : source {source!r} sans motif. "
                "⚠ Un etat d engagement sans motif ecrit ne se conteste pas.",
            )

    @property
    def a_des_inconnues(self) -> bool:
        return any(e == "inconnu" for e in self.sources.values())

    @property
    def inconnues(self) -> tuple[str, ...]:
        return tuple(s for s in SOURCES if self.sources[s] == "inconnu")

    def avec(self, borne: str) -> Situation:
        """La situation vue sous une borne : l inconnu tranche dans un sens.

        🔴 Ce n est PAS une decision sur le client : c est une borne de lecture,
        et les deux sont toujours rendues ensemble.
        """
        _exiger(
            borne in BORNES,
            f"borne {borne!r} hors du domaine ferme ({', '.join(BORNES)})",
        )
        tranche = "indisponible" if borne == "plancher" else "disponible"
        return Situation(
            libelle=f"{self.libelle} [{borne}]",
            sources={
                s: (tranche if e == "inconnu" else e) for s, e in self.sources.items()
            },
            pourquoi={
                s: (
                    f"{self.pourquoi[s]} ⚠ INCONNU tranche en {tranche!r} par la "
                    f"borne {borne!r}."
                    if self.sources[s] == "inconnu"
                    else self.pourquoi[s]
                )
                for s in self.sources
            },
            topologies=self.topologies,
        )

    @staticmethod
    def depuis_topologies(
        matrice: MatriceConsommee,
        topologies: tuple[str, ...],
        *,
        campagne: str,
        dossier: str,
        libelle: str,
        pourquoi_campagne: str,
        pourquoi_dossier: str,
    ) -> Situation:
        """Deriver la source `connecteur` des topologies que le client cable.

        🟢 **Plusieurs topologies**, et c est une correction : un client cable
        ce qu il veut, et UNE topologie qui observe suffit a produire des
        observations. La premiere version interrogeait une topologie a la fois,
        ce qui sous-estimait tout deploiement reel.
        """
        _exiger(
            bool(topologies),
            "aucune topologie donnee. ⚠ Pour un client qui ne cable AUCUNE "
            "integration, passer `connecteur='indisponible'` explicitement "
            "plutot qu une liste vide : l absence de liste ne dit pas si "
            "l integration manque ou si l information manque.",
        )
        retenues = tuple(matrice.topologie(t) for t in topologies)
        observantes = tuple(t for t in retenues if observations_possibles(t)[0])
        etat = "disponible" if observantes else "indisponible"
        if observantes:
            motif = (
                f"🟢 DERIVE de la matrice : {len(observantes)} topologie(s) sur "
                f"{len(retenues)} produisent des observations soumises -- "
                f"{', '.join(t.identifiant for t in observantes)}."
            )
        else:
            motif = (
                f"🔴 DERIVE de la matrice : AUCUNE des {len(retenues)} topologies "
                "cablees ne produit d observation soumise. "
                + " ".join(
                    f"{t.identifiant} : {observations_possibles(t)[1]}"
                    for t in retenues
                )
            )
        return Situation(
            libelle=libelle,
            sources={"connecteur": etat, "campagne": campagne, "dossier": dossier},
            pourquoi={
                "connecteur": motif,
                "campagne": pourquoi_campagne,
                "dossier": pourquoi_dossier,
            },
            topologies=tuple(t.identifiant for t in retenues),
        )


def satisfaction(prerequis: str, situation: Situation) -> tuple[str, str]:
    """Le prerequis est-il satisfait ? `oui`, `non`, ou **`inconnu`**.

    🔴 La propagation de `inconnu` est la regle centrale :

    - un **OU** rend `oui` des qu une branche est `oui`, `inconnu` si aucune ne
      l est et qu une au moins est `inconnu`, `non` sinon ;
    - un **ET** rend `non` des qu une branche est `non`, `inconnu` si aucune ne
      l est et qu une au moins est `inconnu`, `oui` sinon.

    ⚠ L ordre compte : un OU dont une branche est connue vraie est vrai, meme
    si l autre est inconnue. Traiter l inconnu comme bloquant aurait rendu
    `observation_quelconque` inatteignable des qu une source est non
    renseignee -- et une valeur inatteignable est du vocabulaire decoratif.
    """
    _exiger(
        prerequis in PREREQUIS,
        f"prerequis {prerequis!r} hors du domaine ferme ({', '.join(PREREQUIS)})",
    )

    def etat(source: str) -> str:
        brut = situation.sources[source]
        return {"disponible": "oui", "indisponible": "non", "inconnu": "inconnu"}[brut]

    if prerequis == "aucun":
        return "oui", "aucune source n est requise : la plateforme suffit"
    if prerequis == "impossible":
        return "non", (
            "🔴 La capacite est declaree SANS TEMOIN au registre : rien ne la "
            "produit, et aucune situation ne peut la rendre mobilisable."
        )
    if prerequis == "observation_par_connecteur":
        return etat("connecteur"), (
            f"source `connecteur` = {situation.sources['connecteur']!r}. "
            f"{situation.pourquoi['connecteur']}"
        )
    if prerequis == "observation_par_campagne":
        return etat("campagne"), (
            f"source `campagne` = {situation.sources['campagne']!r}. "
            f"{situation.pourquoi['campagne']}"
        )

    # observation_quelconque : connecteur OU campagne.
    branches = [etat("connecteur"), etat("campagne")]
    if "oui" in branches:
        quelconque = "oui"
    elif "inconnu" in branches:
        quelconque = "inconnu"
    else:
        quelconque = "non"
    motif_quelconque = (
        "une observation suffit, QUELLE QUE SOIT son origine -- "
        f"connecteur={situation.sources['connecteur']!r}, "
        f"campagne={situation.sources['campagne']!r}"
    )
    if prerequis == "observation_quelconque":
        return quelconque, motif_quelconque

    # dossier_assemble : la source `dossier` ET une observation quelconque.
    du_dossier = etat("dossier")
    if "non" in (du_dossier, quelconque):
        verdict = "non"
    elif "inconnu" in (du_dossier, quelconque):
        verdict = "inconnu"
    else:
        verdict = "oui"
    return verdict, (
        f"un dossier doit etre assemble (source `dossier` = "
        f"{situation.sources['dossier']!r}) ET reposer sur des observations : "
        f"{motif_quelconque}"
    )


# ---------------------------------------------------------------------------
# Le palier : diagnostic de force de demonstration sur l hote
# ---------------------------------------------------------------------------


def observations_possibles(topologie: Topologie) -> tuple[bool, str]:
    """Cette topologie produit-elle des observations soumises ?

    Entierement DERIVE de ce que la matrice declare. ⚠ C est desormais la
    derivation de la SOURCE `connecteur`, et plus un verdict sur la couverture.
    """
    if topologie.role != "exerce":
        return False, (
            f"role {topologie.role!r} : elle ne met aucune capacite en oeuvre."
        )
    if topologie.niveau_de_preuve != "e2":
        return False, (
            f"role `exerce` mais niveau {topologie.niveau_de_preuve!r} : tenue par "
            "des tests hors ligne, sans execution reelle contre la production."
        )
    if not topologie.phases_citees:
        return False, "role `exerce` au niveau `e2` mais AUCUNE phase citee."
    return True, (
        f"role `exerce`, niveau `e2`, {len(topologie.phases_citees)} phase(s) "
        "soumises resolues a la source."
    )


@dataclass(frozen=True)
class Mobilisation:
    """Une capacite d une exigence, sous une situation : voie, prerequis, verdict."""

    capacite: str
    voie: str
    prerequis: str
    verdict: str
    pourquoi: str
    #: Le palier de demonstration sur l hote -- DIAGNOSTIC, pas decideur.
    palier: str
    pourquoi_le_palier: str

    @property
    def mobilisable(self) -> bool:
        return self.verdict == "oui"


@dataclass(frozen=True)
class LigneJointe:
    """Une exigence applicable, vue sous une situation."""

    exigence: str
    couverture_declaree: str | None
    mobilisations: tuple[Mobilisation, ...]
    #: 🔴 Le MINIMUM des verdicts : les capacites documentent ENSEMBLE.
    verdict: str
    #: Les voies dont cette exigence depend -- DERIVE, jamais devine.
    voies_requises: tuple[str, ...]
    couverture_sous_situation: str | None
    degradee: bool
    pourquoi_la_ventilation: str
    #: Le palier atteint -- diagnostic conserve.
    palier_atteint: str
    ce_qui_manque: str

    @property
    def mobilisable(self) -> bool:
        return self.verdict == "oui"


@dataclass(frozen=True)
class Jointure:
    """La jointure sous UNE borne. 🔴 Jamais rendue seule -- voir `Fourchette`."""

    situation: Situation
    borne: str
    profil: str
    corpus_id: str
    corpus_version: str
    correspondances_version: str
    matrice_version: str
    matrice_commit: str
    registre_commit: str
    registre_version: str
    lignes: tuple[LigneJointe, ...]
    rapprochement_sous_situation: Rapprochement = field(repr=False)
    limites: tuple[str, ...] = ()

    def ligne(self, exigence: str) -> LigneJointe:
        for entree in self.lignes:
            if entree.exigence == exigence:
                return entree
        msg = f"exigence {exigence!r} absente de la jointure"
        raise JointureRefusee(msg)

    def decomptes(self) -> dict[str, Any]:
        par_verdict = dict.fromkeys(VERDICTS, 0)
        for ligne in self.lignes:
            par_verdict[ligne.verdict] += 1

        par_palier = dict.fromkeys(PALIERS, 0)
        for ligne in self.lignes:
            par_palier[ligne.palier_atteint] += 1

        # ⚠ DIAGNOSTIC : une exigence tombe dans PLUSIEURS cases, parce qu elle
        # cite plusieurs capacites. 🔴 Ne s additionne PAS avec les effectifs
        # d exigences.
        diagnostic_voies: dict[str, int] = {}
        for ligne in self.lignes:
            for mobilisation in ligne.mobilisations:
                diagnostic_voies[mobilisation.voie] = (
                    diagnostic_voies.get(mobilisation.voie, 0) + 1
                )

        return {
            "borne": self.borne,
            "situation": self.situation.libelle,
            "sources": dict(self.situation.sources),
            "topologies": list(self.situation.topologies),
            "profil": self.profil,
            "exigences_applicables": len(self.lignes),
            "exigences_par_verdict": par_verdict,
            "exigences_mobilisables": par_verdict["oui"],
            "exigences_degradees": [x.exigence for x in self.lignes if x.degradee],
            "DIAGNOSTIC_exigences_par_palier": par_palier,
            "DIAGNOSTIC_couples_exigence_capacite_par_voie": diagnostic_voies,
            "provenance": {
                "corpus": f"{self.corpus_id}/{self.corpus_version}",
                "correspondances": self.correspondances_version,
                "matrice": self.matrice_version,
                "matrice_commit": self.matrice_commit,
                "registre": self.registre_version,
                "registre_commit": self.registre_commit,
            },
        }


@dataclass(frozen=True)
class Fourchette:
    """🔴 LES DEUX BORNES, et elles ne se rendent jamais l une sans l autre.

    ⚠ Publier le seul plafond ferait paraitre la couverture plus grande qu elle
    n est **acquise** ; publier le seul plancher la ferait paraitre plus petite
    qu elle ne peut **etre**. Les deux seraient faux, en sens opposes -- c est
    la discipline deja en service pour `file_de_travail` et
    `file_de_travail_elargie`.
    """

    situation: Situation
    plancher: Jointure
    plafond: Jointure

    @property
    def serree(self) -> bool:
        """🟢 Vrai quand aucune source n est inconnue : les bornes coincident."""
        return not self.situation.a_des_inconnues

    def borne(self, nom: str) -> Jointure:
        _exiger(
            nom in BORNES,
            f"borne {nom!r} hors du domaine ferme ({', '.join(BORNES)})",
        )
        return self.plancher if nom == "plancher" else self.plafond

    def decomptes(self) -> dict[str, Any]:
        bas = self.plancher.decomptes()
        haut = self.plafond.decomptes()
        if self.serree:
            _exiger(
                bas["exigences_mobilisables"] == haut["exigences_mobilisables"],
                "les deux bornes divergent alors qu AUCUNE source n est inconnue : "
                "la fourchette est fausse.",
            )
        return {
            "situation": self.situation.libelle,
            "sources": dict(self.situation.sources),
            "sources_inconnues": list(self.situation.inconnues),
            "fourchette_serree": self.serree,
            "pourquoi": dict(self.situation.pourquoi),
            "plancher": bas,
            "plafond": haut,
            "ecart_exigences_mobilisables": (
                haut["exigences_mobilisables"] - bas["exigences_mobilisables"]
            ),
        }


# ---------------------------------------------------------------------------
# La porte de compatibilite
# ---------------------------------------------------------------------------


def verifier_la_compatibilite(
    matrice: MatriceConsommee,
    registre: RegistreConsomme,
) -> tuple[str, ...]:
    """🔴 LA PORTE. Trois refus, et chacun ferme une facon reelle de se tromper."""
    _exiger(
        registre.voies_declarees,
        f"le registre copie est au schema {registre.schema_version} et ne declare "
        "AUCUNE voie de production. 🔴 La jointure devrait alors DEVINER la "
        "dependance de chaque capacite -- c est le proxy qui degradait onze "
        "exigences contributives sur quinze. Recopier une version qui declare "
        "les voies.",
    )

    # 🔴 LA TABLE COUVRE TOUTES LES VOIES. Une voie ajoutee au registre et
    # absente d ici ferait lever au premier usage -- mieux qu un silence, mais
    # le dire AVANT vaut mieux que lever au milieu.
    orphelines = sorted(set(registre.voies.values()) - set(PREREQUIS_PAR_VOIE))
    _exiger(
        not orphelines,
        f"le registre declare des voies sans prerequis dans ce moteur : "
        f"{orphelines}. 🔴 Ajouter une ligne a `PREREQUIS_PAR_VOIE` est une "
        "DECISION -- ce que la voie exige chez un client -- et ce moteur refuse "
        "de la deviner.",
    )

    citees = matrice.capacites_citees
    inconnues = sorted(citees - registre.toutes)
    _exiger(
        not inconnues,
        f"la matrice cite des capacites ABSENTES du registre copie : {inconnues}. "
        f"🔴 Incompatibilite de versions -- matrice a {matrice.commit_source[:12]}, "
        f"registre a {registre.commit_source[:12]}.",
    )
    sans_temoin = sorted(citees & registre.sans_temoin)
    _exiger(
        not sans_temoin,
        f"la matrice cite des capacites SANS TEMOIN au registre : {sans_temoin}.",
    )

    # 🔴 Les trois facettes de preuve existent-elles au schema COPIE ?
    #
    # Sans ce controle, un renommage ferait lire `None` partout : toutes les
    # topologies s arreteraient a `observe`, et la suite resterait VERTE. C est
    # la degradation silencieuse que ce depot a deja payee trois fois.
    absentes = sorted(
        set(FACETTES_DE_LA_PREUVE_PRODUITE) - set(matrice.domaines.facettes_de_preuve)
    )
    _exiger(
        not absentes,
        f"facettes de preuve absentes du schema copie de la matrice : {absentes}. "
        "🔴 Un renommage ferait lire `None` partout, toutes les topologies "
        "s arreteraient a `observe`, et rien ne rougirait.",
    )

    avertissements: list[str] = []
    if matrice.commit_source != registre.commit_source:
        avertissements.append(
            "⚠ Les deux copies viennent du MEME depot a des commits DIFFERENTS -- "
            f"matrice {matrice.commit_source[:12]}, registre "
            f"{registre.commit_source[:12]}."
        )
    non_liees = sorted(registre.comptabilisees - citees)
    if non_liees:
        avertissements.append(
            f"⚠ {len(non_liees)} capacites comptabilisees ne sont liees a AUCUNE "
            f"topologie (sur {len(registre.comptabilisees)}). 🟢 Ce n est PLUS une "
            "lacune bloquante : leur voie de production dit desormais ce qu elles "
            "exigent, et la matrice n a a decrire que la voie `connecteur`."
        )
    return tuple(avertissements)


# ---------------------------------------------------------------------------
# Le palier, inchange dans son esprit
# ---------------------------------------------------------------------------


def _palier(
    capacite: str, topologies: tuple[Topologie, ...], matrice: MatriceConsommee
) -> tuple[str, str]:
    """Le palier le plus FORT atteint par cette capacite sur les topologies cablees.

    🟢 Le maximum, et non le minimum : le client cable plusieurs topologies, et
    la plus demontree des siennes est celle qui compte pour un diagnostic de
    force.
    """
    # 🔴 Le client ne cable RIEN sur la voie `connecteur`. Ce n est ni une
    # lacune de la matrice ni une faiblesse de la capacite : c est un fait sur
    # son infrastructure, et il se dit. ⚠ Sans ce retour, `max()` levait sur
    # une liste vide -- et l usage qui y menait est celui que
    # `depuis_topologies` recommande explicitement.
    if not topologies:
        return "aucune_topologie_cablee", (
            "le client ne cable AUCUNE topologie de la matrice. ⚠ La capacite "
            "peut rester mobilisable par une campagne ou un dossier : c est le "
            "PREREQUIS de sa voie de production qui en decide, pas ce palier."
        )

    citantes = tuple(sorted(t.identifiant for t in matrice.topologies_de(capacite)))
    if not citantes:
        return "hors_perimetre_de_la_matrice", (
            "AUCUNE topologie de la matrice ne lie cette capacite. ⚠ Ce n est pas "
            "une absence de capacite : sa voie de production dit ce qu elle "
            "exige, et la matrice ne decrit que la voie `connecteur`."
        )

    candidats: list[tuple[str, str]] = []
    for topologie in topologies:
        if capacite not in topologie.capacites:
            candidats.append(
                (
                    "hors_jointure",
                    f"{topologie.identifiant} ne cite pas cette capacite "
                    f"({len(citantes)} autre(s) la citent) -- "
                    "`REFUS-EXTRAPOLATION-DE-TOPOLOGIE`.",
                )
            )
        elif topologie.role == "protege":
            candidats.append(
                (
                    "protege",
                    f"{topologie.identifiant} REFUSE : un refus demontre prouve "
                    "que l instrument ne fabrique pas, ce n est pas de la "
                    "couverture.",
                )
            )
        elif topologie.role == "viserait":
            candidats.append(
                ("theorique", f"{topologie.identifiant} : rien ne l a exercee.")
            )
        elif topologie.niveau_de_preuve != "e2":
            candidats.append(
                (
                    "qualifie",
                    f"{topologie.identifiant} : tenue par des tests hors ligne "
                    f"(niveau {topologie.niveau_de_preuve}).",
                )
            )
        else:
            manquantes = [
                f
                for f in FACETTES_DE_LA_PREUVE_PRODUITE
                if topologie.preuves.get(f) != "demontre"
            ]
            if manquantes:
                etats = ", ".join(
                    f"{f}={topologie.preuves.get(f)}" for f in manquantes
                )
                candidats.append(
                    (
                        "observe",
                        f"{topologie.identifiant} : execution reelle, mais preuve "
                        f"incomplete -- {etats}.",
                    )
                )
            elif topologie.preuves.get("verification_autonome") == "demontre":
                candidats.append(
                    (
                        PALIER_DE_VERIFICATION_PAR_UN_TIERS,
                        f"{topologie.identifiant} : verifiable par un tiers. 🔴 Ce "
                        "palier est gele par `EVPACK-040`.",
                    )
                )
            else:
                candidats.append(
                    (
                        "demontre_par_preuve",
                        f"{topologie.identifiant} : execution reelle, preuve "
                        "produite, persistee et relue. 🔴 Pas verifiable par un "
                        "tiers sans cle -- `EVPACK-040`.",
                    )
                )

    retenu = max(candidats, key=lambda x: PALIERS.index(x[0]))
    return retenu


# ---------------------------------------------------------------------------
# La jointure
# ---------------------------------------------------------------------------


def _reventiler(
    ligne: Ligne, verdict: str, voies: tuple[str, ...]
) -> tuple[str | None, bool, str]:
    declaree = ligne.couverture_du_besoin
    if declaree is None:
        return None, False, "aucune couverture declaree par les correspondances"
    if declaree == COUVERTURE_INTOUCHABLE:
        return declaree, False, (
            "🔴 INTOUCHABLE : l element attendu est organisationnel, procedural "
            "ou juridique. Aucune source ne l etablira."
        )
    if verdict == "oui":
        return declaree, False, (
            "🟢 Toutes les voies requises sont satisfaites chez ce client : "
            f"{', '.join(voies) or 'aucune'}."
        )
    if declaree == COUVERTURE_DEGRADEE:
        return declaree, False, "deja `besoin_non_couvert` : la situation n y change rien"
    return COUVERTURE_DEGRADEE, True, (
        f"🔴 DEGRADEE : une voie requise n est pas satisfaite ({verdict}). Voies "
        f"requises : {', '.join(voies)}."
    )


def _joindre_une_borne(
    situation: Situation,
    borne: str,
    perimetre: Perimetre,
    rapprochement: Rapprochement,
    matrice: MatriceConsommee,
    registre: RegistreConsomme,
    topologies: tuple[Topologie, ...],
    avertissements: tuple[str, ...],
) -> Jointure:
    tranchee = situation.avec(borne)
    lignes: list[LigneJointe] = []
    reventilees: list[Ligne] = []

    for applicable in perimetre.applicables:
        ligne = rapprochement.ligne(applicable.exigence)
        mobilisations: list[Mobilisation] = []
        for capacite in ligne.capacites_candidates:
            voie = registre.voie(capacite)
            prerequis = PREREQUIS_PAR_VOIE[voie]
            verdict, pourquoi = satisfaction(prerequis, tranchee)
            palier, pourquoi_palier = _palier(capacite, topologies, matrice)
            mobilisations.append(
                Mobilisation(
                    capacite=capacite,
                    voie=voie,
                    prerequis=prerequis,
                    verdict=verdict,
                    pourquoi=pourquoi,
                    palier=palier,
                    pourquoi_le_palier=pourquoi_palier,
                )
            )

        verdict = _minimum_verdict([m.verdict for m in mobilisations])
        voies_requises = tuple(sorted({m.voie for m in mobilisations}))
        couverture, degradee, pourquoi_ventilation = _reventiler(
            ligne, verdict, voies_requises
        )

        comptent = [
            m.palier
            for m in mobilisations
            if m.palier not in PALIERS_EXCLUS_DU_MINIMUM
        ]
        # 🔴 DEUX replis, parce qu il y a deux absences.
        #
        # `mobilisations` vide -> aucune capacite n est rapprochee de cette
        # exigence : la couche de correspondance est muette, et la matrice
        # n est PAS en cause.
        # `comptent` vide alors que des mobilisations existent -> toutes ont
        # ete exclues, c est-a-dire qu aucune topologie ne lie leurs
        # capacites : la matrice EST en cause.
        if comptent:
            palier_atteint = min(comptent, key=PALIERS.index)
        elif mobilisations:
            palier_atteint = "hors_perimetre_de_la_matrice"
        else:
            palier_atteint = "aucune_capacite_rapprochee"

        lignes.append(
            LigneJointe(
                exigence=ligne.exigence,
                couverture_declaree=ligne.couverture_du_besoin,
                mobilisations=tuple(mobilisations),
                verdict=verdict,
                voies_requises=voies_requises,
                couverture_sous_situation=couverture,
                degradee=degradee,
                pourquoi_la_ventilation=pourquoi_ventilation,
                palier_atteint=palier_atteint,
                ce_qui_manque=ligne.ce_qui_manque,
            )
        )
        reventilees.append(
            Ligne(
                exigence=ligne.exigence,
                statut=ligne.statut,
                couverture_du_besoin=couverture,
                capacites_candidates=ligne.capacites_candidates,
                ce_qui_manque=ligne.ce_qui_manque,
                limites=ligne.limites,
            )
        )

    applicables = {x.exigence for x in perimetre.applicables}
    autres = tuple(x for x in rapprochement.lignes if x.exigence not in applicables)

    sous_situation = Rapprochement(
        corpus_id=rapprochement.corpus_id,
        corpus_version=rapprochement.corpus_version,
        version=f"{rapprochement.version}+situation:{situation.libelle}/{borne}",
        schema_version=rapprochement.schema_version,
        lignes=(*reventilees, *autres),
        statut_de_version=rapprochement.statut_de_version,
        referentiel_vise=dict(rapprochement.referentiel_vise),
    )

    limites = [
        "🔴 Aucun verdict de conformite. Une correspondance documente une "
        "CONTRIBUTION.",
        "🔴 Le verdict d une exigence est le MINIMUM sur ses capacites : elles "
        "documentent ENSEMBLE, et le maillon faible decide.",
        "🔴 Un prerequis ne compose AUCUNE heure. La situation entre dans les "
        "heures par la VENTILATION de couverture, et par nulle autre voie.",
        f"🔴 Le palier {PALIER_DE_VERIFICATION_PAR_UN_TIERS!r} n est atteint "
        "que par une topologie dont la MATRICE declare "
        "`verification_autonome: demontre`. Il ne dit NI l exactitude des "
        "mesures, NI leur validite juridique, NI l ancrage de la COMPOSITION "
        "du dossier -- une observation retiree laisserait les autres "
        "signatures valides.",
        "⚠ Les champs prefixes `DIAGNOSTIC_` ne s additionnent PAS avec les "
        "effectifs d exigences : une exigence y tombe dans plusieurs cases.",
        f"⚠ Cette borne ({borne}) ne se lit JAMAIS seule : voir la fourchette.",
        *avertissements,
        *matrice.limites,
    ]

    return Jointure(
        situation=tranchee,
        borne=borne,
        profil=str(perimetre.profil),
        corpus_id=perimetre.corpus_id,
        corpus_version=perimetre.corpus_version,
        correspondances_version=rapprochement.version,
        matrice_version=matrice.matrice_version,
        matrice_commit=matrice.commit_source,
        registre_commit=registre.commit_source,
        registre_version=registre.registre_version,
        lignes=tuple(lignes),
        rapprochement_sous_situation=sous_situation,
        limites=tuple(limites),
    )


def joindre(
    situation: Situation,
    perimetre: Perimetre,
    rapprochement: Rapprochement,
    matrice: MatriceConsommee,
    registre: RegistreConsomme,
) -> Fourchette:
    """Joindre un perimetre reglementaire a la SITUATION d un client.

    🔴 Rend une **fourchette**, jamais un nombre : si une source est inconnue,
    les deux bornes divergent, et les deux sont rendues.
    """
    avertissements = verifier_la_compatibilite(matrice, registre)
    _exiger(
        rapprochement.est_active,
        f"le rapprochement {rapprochement.version} n est pas actif "
        f"({rapprochement.statut_de_version!r}).",
    )
    _exiger(
        perimetre.corpus_id == rapprochement.corpus_id
        and perimetre.corpus_version == rapprochement.corpus_version,
        f"le perimetre porte {perimetre.corpus_id}/{perimetre.corpus_version} et "
        f"le rapprochement {rapprochement.corpus_id}/"
        f"{rapprochement.corpus_version}. Deux corpus differents ne se joignent "
        "pas.",
    )
    topologies = tuple(matrice.topologie(t) for t in situation.topologies)

    return Fourchette(
        situation=situation,
        plancher=_joindre_une_borne(
            situation,
            "plancher",
            perimetre,
            rapprochement,
            matrice,
            registre,
            topologies,
            avertissements,
        ),
        plafond=_joindre_une_borne(
            situation,
            "plafond",
            perimetre,
            rapprochement,
            matrice,
            registre,
            topologies,
            avertissements,
        ),
    )


def contribution_sous_situation(
    fourchette: Fourchette,
    perimetre: Perimetre,
    borne: str,
) -> Contribution:
    """La contribution documentaire, REVENTILEE pour une borne de la fourchette.

    🔴 Le raccord au moteur existant tient en une ligne : `contribution()` --
    inchange -- ventile le rapprochement conditionne par la situation.
    """
    return contribution(
        perimetre, fourchette.borne(borne).rapprochement_sous_situation
    )


def topologies_qui_observent(
    matrice: MatriceConsommee,
    integration: str | None = None,
) -> tuple[Topologie, ...]:
    """Les topologies qui produisent effectivement des observations soumises."""
    candidates = (
        matrice.par_integration(integration) if integration else matrice.topologies
    )
    return tuple(t for t in candidates if observations_possibles(t)[0])
