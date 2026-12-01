"""P7 — la jointure topologie × capacite × exigence, et son raccord economique.

## 🔴 La question a laquelle ce module repond, et aucune autre

> **Pour la topologie que mon client EXECUTE, quelles capacites documentaires
> sont mobilisables, et a quel titre ?**

Jusqu ici, deux artefacts repondaient a une moitie chacun, et **rien ne les
joignait** :

| artefact | ce qu il sait | ce qu il ignore |
|---|---|---|
| les correspondances | exigence → `CAP-…` candidates | **ou** elles sont demontrees |
| la matrice | topologie → `CAP-…`, avec son etat | quelle **exigence** cela concerne |

🟢 **La cle de jointure est le `CAP-…`**, et elle existait deja dans les deux.
Aucun identifiant n a ete cree pour ce lot.

## 🔴 L INCOMPATIBILITE DE GRANULARITE, mesuree avant d etre contournee

La premiere version de ce module prenait le **minimum sur toutes** les
capacites candidates d une exigence. Mesure : les trois topologies eprouvees
rendaient un resultat **identique**, et toutes les exigences tombaient a
`hors_jointure`.

🔴 **C est la contre-preuve du contrat de raccord qui echouait** : *« a
exigences couvertes egales, un client executant une topologie `non_supporte`
doit obtenir un taux DIFFERENT »*. Elle n etait pas satisfaite, et une regle qui
se declenche toujours **n est pas de la prudence : c est du code mort habille en
prudence**, qui sous-estime sans le dire.

La cause, mesuree : **les deux artefacts ne sont pas au meme grain.**

| | |
|---|---|
| capacites liees a une topologie par la matrice | **4** |
| capacites citees par les correspondances | **25** |
| exigences contributives dont la matrice lie TOUTES les capacites | **0** -- au mieux 2 sur 5 |
| exigences contributives dont la matrice ne lie AUCUNE capacite | **4** |

⚠ Et ces quatre-la ne sont pas un oubli : `AIA-ANNEXIV-2G`, `AIA-ART15-4` et
`AIA-ART55-1A` reposent sur les **campagnes Station**, `AIA-ART11` sur
l **assemblage d un dossier Evidence**. Aucune ne passe par un connecteur, donc
**aucune topologie de connecteur ne les gouverne**.

## 🔴 Ce que la topologie gouverne reellement : UN BIT

Elle ne gouverne pas l inventaire des capacites. Elle gouverne **l existence
d observations** :

> **`observations_possibles`** -- cette topologie produit-elle des observations
> soumises ? Derive de la matrice, et de rien d autre : role `exerce`, niveau
> `e2`, et au moins une phase citee.

Sans observation, il n y a rien a documenter pour une exigence qui en depend.
Avec observation, la couverture declaree s applique.

## ⚠ Et le PROXY, declare comme tel

Une exigence est dite **`sensible_a_la_topologie`** si et seulement si au moins
une de ses capacites candidates est liee a une topologie par la matrice.

🔴 **C est un PROXY, pas un fait.** Rien dans les correspondances ne declare de
quelle **voie d observation** une contribution depend -- connecteur, campagne
Station, ou assemblage de dossier. Cette donnee **manque**, et le proxy la
remplace en attendant. Il est declare ici pour etre conteste, et la limite
voyage avec chaque resultat.

## La ventilation sous topologie, et les deux lignes qui ne bougent JAMAIS

| cas | sous une topologie sans observation |
|---|---|
| exigence `sensible_a_la_topologie` | → `besoin_non_couvert` |
| exigence **insensible** (aucune capacite liee) | 🔴 **inchangee** |
| `besoin_hors_portee_technique` | 🔴 **inchangee, toujours** |

🔴 **`besoin_hors_portee_technique` traverse sans etre touche.** Cet element
attendu est organisationnel, procedural ou juridique : **aucune** mesure
runtime ne peut l etablir, quelle que soit la topologie. Le degrader dirait
*« nous ne le couvrons pas encore »* la ou la verite est *« rien de ce que nous
mesurons ne pourra l etablir »*. Deux phrases differentes, et une seule est
vraie.

## 🔴 Ce que ce module NE fait pas

- **il ne recalcule aucune heure.** Le moteur economique reste `economie.py`,
  inchange. La topologie entre dans les heures **par la ventilation de
  couverture**, qui est deja une entree du moteur -- et par nulle autre voie ;
- **il ne mappe PAS un palier sur un etat de valorisation.** Les deux axes ne
  mesurent pas la meme chose : un palier dit *si une capacite a ete exercee*,
  un etat dit *comment une duree a ete obtenue*. 🔴 Les confondre serait
  l erreur du §3.1 du raccord PVE -- *« un etat ne remonte que par les entrees
  QUI COMPOSENT la sortie »* -- et un palier ne compose aucune heure ;
- **il ne somme jamais sur les capacites.** `contribution.py` declare deja
  `par_capacite_mobilisee` comme NON disjointe, donc **diagnostic** ;
- **il ne rend aucun verdict de conformite.**

## Les huit paliers, et pourquoi le dernier est VIDE

| palier | condition | compte au minimum ? | apporte ? |
|---|---|---|---|
| `hors_perimetre_de_la_matrice` | liee a AUCUNE topologie | 🔴 **non** | non |
| `hors_jointure` | liee ailleurs, mais pas a CETTE topologie | oui | non |
| `protege` | la topologie REFUSE (role `protege`) | oui | non |
| `theorique` | role `viserait` | oui | non |
| `qualifie` | role `exerce`, niveau `e1` | oui | 🟢 oui |
| `observe` | role `exerce`, niveau `e2` | oui | 🟢 oui |
| `demontre_par_preuve` | `observe` + les trois facettes `demontre` | oui | 🟢 oui |
| `verifiable_par_un_tiers` | + `verification_autonome` | oui | 🔴 **INATTEIGNABLE** |

🔴 **Le premier est EXCLU du minimum**, et c est la correction centrale : une
capacite de plateforme que la matrice ne lie a aucune topologie ne doit pas
**affaiblir** le palier d une topologie. C est la lecon du §3.2 du raccord
PVE -- *« un parametre neutre ne doit pas affaiblir un etat »*.

🔴 **Le dernier est declare et VIDE, a dessein.** `EVPACK-040` gele l emission
du contrat RGC. ⚠ Ne pas l ecrire rendrait la chaine muette sur sa propre borne
superieure, et un lecteur prendrait `demontre_par_preuve` pour une
opposabilite.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .applicabilite import Perimetre
from .contribution import Contribution, contribution
from .correspondances import Ligne, Rapprochement
from .registre_capacites import RegistreConsomme
from .topologies import MatriceConsommee, Topologie

#: 🔴 Les huit paliers, du plus FAIBLE au plus FORT. L ORDRE compte : le palier
#: d une exigence est le MINIMUM sur ses capacites LIEES a une topologie.
PALIERS: tuple[str, ...] = (
    "hors_perimetre_de_la_matrice",
    "hors_jointure",
    "protege",
    "theorique",
    "qualifie",
    "observe",
    "demontre_par_preuve",
    "verifiable_par_un_tiers",
)

#: 🔴 Les paliers EXCLUS du minimum. Une capacite que la matrice ne lie a
#: aucune topologie est une lacune de la MATRICE, pas une faiblesse de la
#: topologie -- et un parametre neutre ne doit pas affaiblir un etat.
PALIERS_EXCLUS_DU_MINIMUM: tuple[str, ...] = ("hors_perimetre_de_la_matrice",)

#: Les paliers qui apportent effectivement de la couverture documentaire.
#:
#: ⚠ `protege` n y est PAS, et c est le `REFUS-REFUS-COMPTE-COMME-COUVERTURE` :
#: un refus demontre prouve que l instrument ne fabrique pas. C est precieux, et
#: ce n est pas de la couverture.
PALIERS_QUI_APPORTENT: tuple[str, ...] = (
    "qualifie",
    "observe",
    "demontre_par_preuve",
    "verifiable_par_un_tiers",
)

#: 🔴 Le palier gele par `EVPACK-040`. Declare pour que la borne superieure de
#: la chaine se VOIE ; un controle verifie qu il reste vide.
PALIER_GELE: str = "verifiable_par_un_tiers"

#: Les trois facettes qu une preuve doit toutes porter pour qu une observation
#: soit dite demontree par sa preuve.
FACETTES_DE_LA_PREUVE_PRODUITE: tuple[str, ...] = (
    "generation",
    "persistance",
    "relecture",
)

#: 🔴 La couverture qui ne se degrade JAMAIS sous une topologie.
COUVERTURE_INTOUCHABLE: str = "besoin_hors_portee_technique"

#: La couverture vers laquelle une exigence SENSIBLE degrade quand la topologie
#: ne produit aucune observation.
COUVERTURE_DEGRADEE: str = "besoin_non_couvert"


class JointureRefusee(Exception):
    """La jointure ne peut pas avoir lieu, et le refus nomme ce qui manque."""


def _exiger(condition: bool, message: str) -> None:
    if not condition:
        raise JointureRefusee(message)


def _comptent(paliers: list[str]) -> list[str]:
    return [p for p in paliers if p not in PALIERS_EXCLUS_DU_MINIMUM]


def _minimum(paliers: list[str]) -> str:
    return min(paliers, key=PALIERS.index)


def _maximum(paliers: list[str]) -> str:
    return max(paliers, key=PALIERS.index)


def observations_possibles(topologie: Topologie) -> tuple[bool, str]:
    """🔴 LE BIT que la topologie gouverne : produit-elle des observations ?

    Entierement DERIVE de ce que la matrice declare. Rien n est juge ici.

    ⚠ Une topologie `non_supporte` au niveau `e2` a un refus **eprouve sur un
    appel reel** -- c est un fait solide, et il rend `False` : un refus ne
    produit aucune observation.
    """
    if topologie.role != "exerce":
        return False, (
            f"La topologie porte le role {topologie.role!r} : elle ne met aucune "
            "capacite en oeuvre. Aucune observation n en sort."
        )
    if topologie.niveau_de_preuve != "e2":
        return False, (
            f"Role `exerce`, mais niveau {topologie.niveau_de_preuve!r} : tenue "
            "par des tests hors ligne, sans execution reelle contre la "
            "production. Aucune observation soumise."
        )
    if not topologie.phases_citees:
        return False, (
            "Role `exerce` au niveau `e2`, mais AUCUNE phase citee. ⚠ La matrice "
            "le refuserait au chargement ; si cela arrive ici, c est que la copie "
            "et le schema ont divergé."
        )
    return True, (
        f"Role `exerce`, niveau `e2`, {len(topologie.phases_citees)} phase(s) "
        "soumises citees et resolues a la source."
    )


@dataclass(frozen=True)
class Mobilisation:
    """Le palier d UNE capacite sous UNE topologie, et pourquoi."""

    capacite: str
    palier: str
    pourquoi: str
    #: Les topologies -- toutes integrations confondues -- qui citent cette
    #: capacite. ⚠ Informatif : le palier est celui de la topologie INTERROGEE.
    citee_par: tuple[str, ...]

    @property
    def apporte(self) -> bool:
        return self.palier in PALIERS_QUI_APPORTENT

    @property
    def compte_au_minimum(self) -> bool:
        return self.palier not in PALIERS_EXCLUS_DU_MINIMUM


@dataclass(frozen=True)
class LigneJointe:
    """Une exigence applicable, vue SOUS une topologie."""

    exigence: str
    couverture_declaree: str | None
    mobilisations: tuple[Mobilisation, ...]
    #: 🔴 Le PROXY, declare : au moins une capacite candidate est liee a une
    #: topologie par la matrice.
    sensible_a_la_topologie: bool
    #: Le MINIMUM sur les capacites LIEES. `hors_perimetre_de_la_matrice`
    #: lorsqu aucune ne l est.
    palier_atteint: str
    #: Le MAXIMUM sur les memes, comme diagnostic : ce que la topologie apporte.
    palier_le_plus_fort: str
    couverture_sous_topologie: str | None
    #: 🟢 Vrai quand la reventilation a change la couverture.
    degradee: bool
    pourquoi_la_ventilation: str
    ce_qui_manque: str

    @property
    def apporte(self) -> bool:
        return self.palier_atteint in PALIERS_QUI_APPORTENT


@dataclass(frozen=True)
class Jointure:
    """La jointure complete, pour un profil et une topologie."""

    topologie: Topologie
    profil: str
    corpus_id: str
    corpus_version: str
    correspondances_version: str
    matrice_version: str
    matrice_commit: str
    registre_commit: str
    observations: bool
    pourquoi_les_observations: str
    lignes: tuple[LigneJointe, ...]
    #: Le rapprochement REVENTILE, pret pour `contribution()`. 🔴 Il n est
    #: JAMAIS ecrit sur disque comme une correspondance : c est une VUE
    #: conditionnee par une topologie, pas un referentiel.
    rapprochement_sous_topologie: Rapprochement = field(repr=False)
    limites: tuple[str, ...] = ()

    def ligne(self, exigence: str) -> LigneJointe:
        for entree in self.lignes:
            if entree.exigence == exigence:
                return entree
        msg = f"exigence {exigence!r} absente de la jointure"
        raise JointureRefusee(msg)

    @property
    def palier_de_la_chaine(self) -> str:
        """Le palier le plus FORT atteint par une exigence qui apporte.

        ⚠ Il ne dit rien du NOMBRE d exigences concernees : une chaine dont une
        exigence atteint `observe` et trente restent sans capacite liee rendrait
        `observe` ici. C est pourquoi `decomptes()` rend toujours la ventilation
        a cote, et jamais ce palier seul.
        """
        apportees = [x.palier_atteint for x in self.lignes if x.apporte]
        return _maximum(apportees) if apportees else "hors_perimetre_de_la_matrice"

    def decomptes(self) -> dict[str, Any]:
        """Les effectifs, ventiles et jamais sommes entre axes."""
        par_palier: dict[str, int] = dict.fromkeys(PALIERS, 0)
        for ligne in self.lignes:
            par_palier[ligne.palier_atteint] += 1

        # ⚠ DIAGNOSTIC, et le nom le dit : une exigence tombe ici dans
        # PLUSIEURS cases, parce qu elle cite plusieurs capacites. 🔴 Ce
        # dictionnaire ne s additionne PAS avec `exigences_par_palier`, et un
        # total melangeant les deux compterait des exigences plusieurs fois.
        diagnostic: dict[str, int] = dict.fromkeys(PALIERS, 0)
        for ligne in self.lignes:
            for mobilisation in ligne.mobilisations:
                diagnostic[mobilisation.palier] += 1

        return {
            "topologie": self.topologie.identifiant,
            "integration": self.topologie.integration,
            "etat_de_la_topologie": self.topologie.etat,
            "niveau_de_preuve_de_la_topologie": self.topologie.niveau_de_preuve,
            "role_de_la_topologie": self.topologie.role,
            "observations_possibles": self.observations,
            "pourquoi": self.pourquoi_les_observations,
            "profil": self.profil,
            "exigences_applicables": len(self.lignes),
            "exigences_sensibles_a_la_topologie": sum(
                1 for x in self.lignes if x.sensible_a_la_topologie
            ),
            "exigences_qui_apportent": sum(1 for x in self.lignes if x.apporte),
            "exigences_par_palier": par_palier,
            "DIAGNOSTIC_couples_exigence_capacite_par_palier": diagnostic,
            "exigences_degradees_par_la_topologie": [
                x.exigence for x in self.lignes if x.degradee
            ],
            "palier_de_la_chaine": self.palier_de_la_chaine,
            "provenance": {
                "corpus": f"{self.corpus_id}/{self.corpus_version}",
                "correspondances": self.correspondances_version,
                "matrice": self.matrice_version,
                "matrice_commit": self.matrice_commit,
                "registre_commit": self.registre_commit,
            },
        }


def _palier_d_une_capacite(
    capacite: str,
    topologie: Topologie,
    matrice: MatriceConsommee,
) -> Mobilisation:
    """Le palier d une capacite SOUS une topologie. Rien n est juge ici."""
    citantes = tuple(sorted(t.identifiant for t in matrice.topologies_de(capacite)))

    if not citantes:
        return Mobilisation(
            capacite=capacite,
            palier="hors_perimetre_de_la_matrice",
            pourquoi=(
                "AUCUNE topologie de la matrice ne lie cette capacite. 🔴 Ce n est "
                "pas une absence de capacite -- le registre la porte, avec ses "
                "temoins. C est une lacune de la MATRICE : elle ne dit pas ou "
                "cette capacite a ete demontree. ⚠ Donc elle est EXCLUE du "
                "minimum : un parametre neutre ne doit pas affaiblir un etat."
            ),
            citee_par=(),
        )

    if capacite not in topologie.capacites:
        return Mobilisation(
            capacite=capacite,
            palier="hors_jointure",
            pourquoi=(
                f"La topologie {topologie.identifiant} ne cite pas cette capacite, "
                f"alors que {len(citantes)} autre(s) la cite(nt). ⚠ Une "
                "qualification obtenue sur une topologie voisine ne s etend pas a "
                "celle-ci -- c est le `REFUS-EXTRAPOLATION-DE-TOPOLOGIE`."
            ),
            citee_par=citantes,
        )

    if topologie.role == "protege":
        return Mobilisation(
            capacite=capacite,
            palier="protege",
            pourquoi=(
                f"La topologie REFUSE, et son refus est {topologie.etat} au niveau "
                f"{topologie.niveau_de_preuve}. ⚠ Un refus demontre prouve que "
                "l instrument ne fabrique pas ; ce n est pas de la couverture."
            ),
            citee_par=citantes,
        )
    if topologie.role == "viserait":
        return Mobilisation(
            capacite=capacite,
            palier="theorique",
            pourquoi=(
                "La topologie mettrait cette capacite en oeuvre si elle tournait. "
                f"Son etat est {topologie.etat} : rien ne l a exercee."
            ),
            citee_par=citantes,
        )

    if topologie.niveau_de_preuve != "e2":
        return Mobilisation(
            capacite=capacite,
            palier="qualifie",
            pourquoi=(
                "Exercee et tenue par des tests hors ligne (niveau "
                f"{topologie.niveau_de_preuve}). ⚠ Aucune execution reelle contre "
                "la production sur cette topologie."
            ),
            citee_par=citantes,
        )

    manquantes = [
        facette
        for facette in FACETTES_DE_LA_PREUVE_PRODUITE
        if topologie.preuves.get(facette) != "demontre"
    ]
    if manquantes:
        etats = ", ".join(f"{f}={topologie.preuves.get(f)}" for f in manquantes)
        return Mobilisation(
            capacite=capacite,
            palier="observe",
            pourquoi=(
                "Exercee lors d une execution reelle contre la production "
                f"({len(topologie.phases_citees)} phase(s) citees). 🔴 Mais la "
                f"preuve n est pas complete : {etats}. Une observation n est "
                "demontree par sa preuve que si elle est produite, persistee ET "
                "relue."
            ),
            citee_par=citantes,
        )

    if topologie.preuves.get("verification_autonome") == "demontre":
        return Mobilisation(
            capacite=capacite,
            palier=PALIER_GELE,
            pourquoi=(
                "Preuve produite, persistee, relue ET verifiable par un tiers sans "
                "cle. 🔴 Ce palier est gele par `EVPACK-040` : s il est atteint, "
                "c est que l emission du contrat RGC a reprise, et la chaine doit "
                "etre requalifiee de bout en bout."
            ),
            citee_par=citantes,
        )

    return Mobilisation(
        capacite=capacite,
        palier="demontre_par_preuve",
        pourquoi=(
            "Exercee lors d une execution reelle, et sa preuve est produite, "
            f"persistee et relue ({len(topologie.phases_citees)} phase(s) citees). "
            "🔴 Cela n etablit PAS qu un tiers puisse la verifier sans cle : "
            "`verification_autonome` vaut "
            f"{topologie.preuves.get('verification_autonome')!r} -- `EVPACK-040`."
        ),
        citee_par=citantes,
    )


def _reventiler(
    ligne: Ligne,
    *,
    sensible: bool,
    observations: bool,
) -> tuple[str | None, bool, str]:
    """La couverture d une exigence SOUS une topologie, et pourquoi."""
    declaree = ligne.couverture_du_besoin
    if declaree is None:
        return None, False, "aucune couverture declaree par les correspondances"
    if declaree == COUVERTURE_INTOUCHABLE:
        return declaree, False, (
            "🔴 INTOUCHABLE : l element attendu est organisationnel, procedural "
            "ou juridique. Aucune mesure runtime ne peut l etablir, quelle que "
            "soit la topologie."
        )
    if not sensible:
        return declaree, False, (
            "⚠ INSENSIBLE a la topologie : la matrice ne lie AUCUNE de ses "
            "capacites candidates a une topologie. Sa contribution repose sur une "
            "voie d observation que la matrice ne decrit pas -- campagne Station, "
            "assemblage de dossier. La jointure n en dit donc RIEN, ni en bien ni "
            "en mal."
        )
    if observations:
        return declaree, False, (
            "🟢 La topologie produit des observations soumises : la couverture "
            "declaree s applique, dans le perimetre que la topologie declare."
        )
    if declaree == COUVERTURE_DEGRADEE:
        return declaree, False, (
            "deja `besoin_non_couvert` : la topologie ne change rien"
        )
    return COUVERTURE_DEGRADEE, True, (
        "🔴 DEGRADEE : l exigence est sensible a la topologie, et cette topologie "
        "ne produit AUCUNE observation soumise. Sans observation, il n y a rien a "
        "documenter."
    )


def verifier_la_compatibilite(
    matrice: MatriceConsommee,
    registre: RegistreConsomme,
) -> tuple[str, ...]:
    """🔴 LA PORTE DE VERSION, et elle est plus subtile qu une egalite de commit.

    Les deux copies viennent du **meme depot prive**, et rien ne garantit
    qu elles viennent du **meme commit** : la matrice a ete ajoutee apres le
    registre, donc l ecart est normal.

    Ce qui n est PAS normal, et qui fait REFUSER :

    1. une capacite citee par la matrice et **absente** du registre copie -- la
       jointure porterait sur un identifiant qui n existe plus ;
    2. une capacite citee par la matrice et **sans temoin** au registre -- la
       matrice la presenterait comme exercee alors que le registre ne la
       comptabilise pas.

    Rend la liste des avertissements NON bloquants.
    """
    citees = matrice.capacites_citees
    inconnues = sorted(citees - registre.toutes)
    _exiger(
        not inconnues,
        f"la matrice cite des capacites ABSENTES du registre copie : {inconnues}. "
        f"🔴 Incompatibilite de versions -- matrice a {matrice.commit_source[:12]}, "
        f"registre a {registre.commit_source[:12]}. Reconcilier les deux copies "
        "avant toute jointure : joindre sur un identifiant qui n existe plus "
        "rendrait un resultat qui a l air d un resultat.",
    )
    sans_temoin = sorted(citees & registre.sans_temoin)
    _exiger(
        not sans_temoin,
        f"la matrice cite des capacites SANS TEMOIN au registre : {sans_temoin}. "
        "🔴 Le registre ne les comptabilise pas : la matrice les presenterait "
        "comme exercees alors que rien ne les temoigne.",
    )

    avertissements: list[str] = []
    if matrice.commit_source != registre.commit_source:
        avertissements.append(
            "⚠ Les deux copies viennent du MEME depot a des commits DIFFERENTS -- "
            f"matrice {matrice.commit_source[:12]}, registre "
            f"{registre.commit_source[:12]}. Verifie : toutes les capacites citees "
            "existent et portent un temoin. 🔴 Non verifiable d ici : que l un des "
            "deux commits soit encore la tete du depot."
        )
    non_liees = sorted(registre.comptabilisees - citees)
    if non_liees:
        avertissements.append(
            f"🔴 {len(non_liees)} capacites comptabilisees au registre ne sont liees "
            f"a AUCUNE topologie (sur {len(registre.comptabilisees)}). La matrice ne "
            "dit donc rien de l endroit ou elles ont ete demontrees. ⚠ C est la "
            "LACUNE CENTRALE de cette jointure, et elle est la raison pour laquelle "
            "le proxy `sensible_a_la_topologie` existe."
        )
    return tuple(avertissements)


def joindre(
    topologie_id: str,
    perimetre: Perimetre,
    rapprochement: Rapprochement,
    matrice: MatriceConsommee,
    registre: RegistreConsomme,
) -> Jointure:
    """Joindre un perimetre reglementaire a UNE topologie d execution.

    🔴 Rien n est recalcule : les paliers sont DERIVES de ce que la matrice
    declare, et la couverture reventilee est passee au moteur existant.
    """
    avertissements = verifier_la_compatibilite(matrice, registre)
    topologie = matrice.topologie(topologie_id)
    observations, pourquoi = observations_possibles(topologie)
    liees = matrice.capacites_citees

    _exiger(
        rapprochement.est_active,
        f"le rapprochement {rapprochement.version} n est pas actif "
        f"({rapprochement.statut_de_version!r}). Joindre sur une version "
        "superseded ferait lire un etat anterieur comme l etat courant.",
    )
    _exiger(
        perimetre.corpus_id == rapprochement.corpus_id
        and perimetre.corpus_version == rapprochement.corpus_version,
        f"le perimetre porte {perimetre.corpus_id}/{perimetre.corpus_version} et "
        f"le rapprochement {rapprochement.corpus_id}/"
        f"{rapprochement.corpus_version}. Deux corpus differents ne se joignent "
        "pas.",
    )

    lignes: list[LigneJointe] = []
    lignes_reventilees: list[Ligne] = []
    for ligne_applicable in perimetre.applicables:
        ligne = rapprochement.ligne(ligne_applicable.exigence)
        candidates = list(ligne.capacites_candidates)

        mobilisations = tuple(
            _palier_d_une_capacite(capacite, topologie, matrice)
            for capacite in candidates
        )
        sensible = bool(set(candidates) & liees)
        comptent = _comptent([m.palier for m in mobilisations])
        atteint = _minimum(comptent) if comptent else "hors_perimetre_de_la_matrice"
        plus_fort = _maximum(comptent) if comptent else "hors_perimetre_de_la_matrice"

        couverture, degradee, pourquoi_ventilation = _reventiler(
            ligne, sensible=sensible, observations=observations
        )
        lignes.append(
            LigneJointe(
                exigence=ligne.exigence,
                couverture_declaree=ligne.couverture_du_besoin,
                mobilisations=mobilisations,
                sensible_a_la_topologie=sensible,
                palier_atteint=atteint,
                palier_le_plus_fort=plus_fort,
                couverture_sous_topologie=couverture,
                degradee=degradee,
                pourquoi_la_ventilation=pourquoi_ventilation,
                ce_qui_manque=ligne.ce_qui_manque,
            )
        )
        lignes_reventilees.append(
            Ligne(
                exigence=ligne.exigence,
                statut=ligne.statut,
                couverture_du_besoin=couverture,
                capacites_candidates=ligne.capacites_candidates,
                ce_qui_manque=ligne.ce_qui_manque,
                limites=ligne.limites,
            )
        )

    # Les exigences NON applicables au profil restent telles quelles : la
    # topologie ne les concerne pas, et les toucher changerait le denominateur.
    applicables = {x.exigence for x in perimetre.applicables}
    autres = tuple(x for x in rapprochement.lignes if x.exigence not in applicables)

    sous_topologie = Rapprochement(
        corpus_id=rapprochement.corpus_id,
        corpus_version=rapprochement.corpus_version,
        version=f"{rapprochement.version}+topologie:{topologie.identifiant}",
        schema_version=rapprochement.schema_version,
        lignes=(*lignes_reventilees, *autres),
        statut_de_version=rapprochement.statut_de_version,
        referentiel_vise=dict(rapprochement.referentiel_vise),
    )

    limites = [
        "🔴 Aucun verdict de conformite. Une correspondance documente une "
        "CONTRIBUTION, et un palier dit ou cette contribution a ete demontree.",
        "🔴 `sensible_a_la_topologie` est un PROXY, pas un fait : rien dans les "
        "correspondances ne declare de quelle voie d observation une contribution "
        "depend -- connecteur, campagne Station, ou assemblage de dossier. Cette "
        "donnee MANQUE, et le proxy la remplace en attendant.",
        "⚠ `DIAGNOSTIC_couples_exigence_capacite_par_palier` ne s additionne PAS "
        "avec `exigences_par_palier` : une exigence y tombe dans plusieurs cases.",
        f"🔴 Le palier {PALIER_GELE!r} est gele par `EVPACK-040` et reste vide. La "
        "chaine ne peut donc pas depasser `demontre_par_preuve`.",
        "🔴 Un palier n est JAMAIS converti en etat de valorisation : un palier dit "
        "si une capacite a ete exercee, un etat dit comment une duree a ete "
        "obtenue. La topologie entre dans les heures par la VENTILATION, et par "
        "nulle autre voie.",
        *avertissements,
        *matrice.limites,
    ]

    return Jointure(
        topologie=topologie,
        profil=str(perimetre.profil),
        corpus_id=perimetre.corpus_id,
        corpus_version=perimetre.corpus_version,
        correspondances_version=rapprochement.version,
        matrice_version=matrice.matrice_version,
        matrice_commit=matrice.commit_source,
        registre_commit=registre.commit_source,
        observations=observations,
        pourquoi_les_observations=pourquoi,
        lignes=tuple(lignes),
        rapprochement_sous_topologie=sous_topologie,
        limites=tuple(limites),
    )


def contribution_sous_topologie(
    jointure: Jointure,
    perimetre: Perimetre,
) -> Contribution:
    """La contribution documentaire, REVENTILEE pour la topologie.

    🔴 C est le raccord au moteur existant, et il tient en une ligne : la
    jointure produit un rapprochement conditionne par la topologie, et
    `contribution()` -- inchange -- le ventile.

    ⚠ Aucun calcul n est refait ici. Si `contribution()` change, ce raccord en
    herite, et c est exactement ce qu on veut.
    """
    return contribution(perimetre, jointure.rapprochement_sous_topologie)


def topologies_qui_observent(
    matrice: MatriceConsommee,
    integration: str | None = None,
) -> tuple[Topologie, ...]:
    """Les topologies qui produisent effectivement des observations soumises.

    ⚠ Utile a la question qu un pilote pose vraiment : *« j execute n8n, qu est-ce
    qui est mesurable chez moi ? »* -- une integration porte plusieurs topologies,
    et l auteur en cable celles qu il veut.
    """
    candidates = (
        matrice.par_integration(integration) if integration else matrice.topologies
    )
    return tuple(t for t in candidates if observations_possibles(t)[0])
