"""`E4` — le diagnostic DÉCLARATIF de l'infrastructure, et rien de plus.

## 🔴 Ce que ce module est, et ce qu'il n'est pas

Il **traduit** six réponses en deux objets que les moteurs existants savent
déjà consommer : un **profil** réglementaire et une **`Situation`**. Il ne
calcule aucune couverture, aucune heure, aucune capacité — tout cela existe, et
le refaire ici créerait un second moteur.

| il fait | il ne fait pas |
|---|---|
| lire des vocabulaires **fermés** dans les artefacts canoniques | en retaper un seul |
| refuser une réponse hors domaine, **en la nommant** | la corriger |
| porter le **niveau de connaissance** de chaque champ | le déduire |
| **nommer** une contradiction | la trancher |
| laisser `inconnu` produire une **fourchette** | lui donner une valeur par défaut |

## 🔴 Les deux axes d'état, et les mélanger serait la faute

Ce dépôt porte **deux** domaines fermés qui se ressemblent et ne disent pas la
même chose :

| domaine | ce qu'il qualifie |
|---|---|
| `NIVEAUX_DE_CONNAISSANCE` *(ici)* | **comment on sait** un fait sur |
| | l'infrastructure du client : `declare` · `derive` · `inspecte` · `mesure` |
| `economie.ETATS` | **comment on sait** un nombre : `simule` < `estime` < |
| | `declare` < `extrapole` < `mesure` < `valide` |

⚠ `declare` et `mesure` figurent dans les deux, et ils n'y portent **pas** le
même objet : qu'une intégration soit *déclarée présente* ne dit rien de l'état
d'une durée. Un test interdit qu'un niveau de ce module atteigne une sortie
économique.

## ⚠ `inspecte` et `mesure` sont dans le domaine, et inatteignables aujourd'hui

Les quatre valeurs sont déclarées **maintenant** pour que le vocabulaire n'ait
pas à changer en `E5`. Mais un champ qui s'en réclame est **refusé** : aucun
chemin d'inspection n'existe, et accepter l'étiquette sans le mécanisme
laisserait croire qu'une donnée a été constatée chez le client. 🔴 Un niveau
sans témoin est exactement la faute que le registre des capacités a fermée.

## 🔴 Trois absences qui ne se confondent pas

C'est le cœur de `E4`, et la raison pour laquelle une liste vide ne suffit pas :

| la réponse | ce qu'elle dit | ce que `connecteur` devient |
|---|---|---|
| `integrations = ()` | « je n'en ai **aucune** » | `indisponible` — une absence **constatée** |
| `integrations = None` | « je ne **sais pas** » | `inconnu` — une absence d'**information** |
| `integrations = ('n8n',)` | « j'ai n8n » | **dérivé de la matrice** : |
| | | disponible seulement si une topologie observe |

⚠ Confondre les deux premières annoncerait une couverture de zéro à un client
dont on ignore simplement l'infrastructure — et zéro se lit comme un résultat.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

from neomundi_coverage.jointure import (
    DISPONIBILITES,
    Situation,
    observations_possibles,
)

__all__ = [
    "CHAMPS_DE_SOURCE",
    "NIVEAUX_DE_CONNAISSANCE",
    "NIVEAUX_D_UN_CHAMP",
    "NIVEAUX_HORS_PERIMETRE",
    "NIVEAUX_INATTEIGNABLES",
    "NIVEAUX_QUI_EXIGENT_UN_TEMOIN",
    "POURQUOI_REFUSE",
    "Champ",
    "Declaration",
    "DiagnosticRefuse",
    "charger",
    "depuis_reponses",
    "vers_profil",
    "vers_situation",
]

#: 🔴 Fermé et ordonné du plus faible au plus fort. `derive` est **au-dessus**
#: de `declare` parce qu'il s'appuie sur un artefact à empreinte vérifiée, pas
#: sur un dire ; il reste **en dessous** d'`inspecte`, qui constate chez le
#: client.
NIVEAUX_DE_CONNAISSANCE: tuple[str, ...] = (
    "declare",
    "derive",
    "inspecte",
    "mesure",
)

#: 🔴 Ce qu'un CHAMP DÉCLARÉ peut porter aujourd'hui, et c'est une seule
#: valeur.
#:
#: ⚠ Le domaine complet ci-dessus est celui de la **chaîne**, pas celui d'une
#: réponse. La seule dérivation que la chaîne pratique porte sur la source
#: `connecteur`, et elle est faite par la **matrice** — pas par une réponse du
#: client. Accepter `derive` sur un champ tout en refusant `inspecte` aurait
#: été incohérent : ni l'un ni l'autre n'a de mécanisme côté déclaration.
NIVEAUX_D_UN_CHAMP: tuple[str, ...] = ("declare", "inspecte")

#: 🔴 Les niveaux qui exigent un TÉMOIN. `inspecte` est entré dans le domaine
#: d'un champ avec le lot `E5`, et il n'y entre pas seul : un champ qui s'en
#: réclame doit nommer le **constat** qui l'établit.
#:
#: ⚠ Le témoin ne prouve pas le périmètre. C'est `inspection.fusionner` qui
#: refuse d'appliquer un constat du banc NeoMundi à la situation d'un client —
#: un champ, seul, ne peut pas le savoir.
NIVEAUX_QUI_EXIGENT_UN_TEMOIN: tuple[str, ...] = ("inspecte", "mesure")

#: Pourquoi chacun des trois autres est refusé — et chacun dit **où** il vit ou
#: **quand** il arrive. 🔴 Un refus muet envoie chercher la faute partout.
POURQUOI_REFUSE: dict[str, str] = {
    "derive": (
        "aucun CHAMP declare n est derive. La seule derivation de la chaine "
        "porte sur la source `connecteur`, et elle est faite par la MATRICE "
        "des topologies -- pas par une reponse du client. Le niveau d un champ "
        "reste `declare`."
    ),
    "mesure": (
        "aucune mesure n est conduite chez le client : c est le lot `E6`. "
        "⚠ Et `mesure` figure aussi dans le domaine economique, ou il qualifie "
        "un NOMBRE -- les deux ne portent pas le meme objet."
    ),
}

#: Les niveaux qu'aucun **champ déclaré** ne peut porter. ⚠ `derive` en fait
#: partie, et il est pourtant **atteint** par la chaîne — sur la source
#: `connecteur`. Les deux notions ne se confondent pas.
NIVEAUX_INATTEIGNABLES: tuple[str, ...] = tuple(
    n for n in NIVEAUX_DE_CONNAISSANCE if n not in NIVEAUX_D_UN_CHAMP
)

#: 🔴 Les niveaux qu'**aucun mécanisme** du dépôt ne produit, nulle part. C'est
#: une affirmation plus forte que la précédente, et elle vaut pour la chaîne
#: entière.
#:
#: ⚠ `inspecte` en est **sorti** avec le lot `E5` : `inspection.inspecter_*`
#: le produit, sur des octets versés avec leur provenance. Il reste
#: inatteignable pour un champ *sans témoin*, ce qui n'est pas la même chose —
#: et c'est précisément pourquoi les deux constantes existent.
#:
#: ⚠ Distinguer les deux évite la faute symétrique : déclarer `derive`
#: inatteignable tout court serait FAUX — la matrice le produit — et le
#: déclarer atteignable pour un champ le serait aussi.
NIVEAUX_HORS_PERIMETRE: tuple[str, ...] = ("mesure",)

#: Les deux sources que le client **déclare**. `connecteur` n'en fait pas
#: partie : il est **dérivé** de la matrice, et le déclarer serait l'inventer.
CHAMPS_DE_SOURCE: tuple[str, ...] = ("campagne", "dossier")


class DiagnosticRefuse(ValueError):
    """Une réponse hors domaine, incomplète, ou qui s'arrogerait un niveau."""


def _exiger(condition: bool, message: str) -> None:
    if not condition:
        raise DiagnosticRefuse(message)


@dataclass(frozen=True)
class Champ:
    """Une réponse, avec **comment on la sait** et **qui l'a dite**.

    🔴 `source` est obligatoire et non vide. Un fait d'engagement sans motif
    écrit ne se conteste pas — c'est la même exigence que celle que
    `Situation` impose déjà à ses trois sources.
    """

    valeur: Any
    niveau: str = "declare"
    source: str = ""
    #: Requis pour `inspecte` et `mesure`, et inutile autrement.
    temoin: str | None = None

    def __post_init__(self) -> None:
        _exiger(
            self.niveau in NIVEAUX_DE_CONNAISSANCE,
            f"niveau {self.niveau!r} hors du domaine ferme "
            f"({', '.join(NIVEAUX_DE_CONNAISSANCE)})",
        )
        _exiger(
            bool(self.source.strip()),
            "champ sans `source`. 🔴 Un fait sur l infrastructure d un client "
            "sans origine ecrite ne se conteste pas, et il finit par se lire "
            "comme une mesure.",
        )
        _exiger(
            self.niveau in NIVEAUX_D_UN_CHAMP,
            f"niveau {self.niveau!r} revendique pour un champ declare : "
            f"{POURQUOI_REFUSE.get(self.niveau, 'aucun mecanisme ne le produit')}",
        )
        # 🔴 `E5`. `inspecte` est entre dans le domaine, et il n y entre pas
        # seul : un champ qui s en reclame NOMME le constat qui l etablit.
        # ⚠ Sans cela, l etiquette redeviendrait une affirmation -- exactement
        # ce que son refus empechait jusqu ici.
        if self.niveau in NIVEAUX_QUI_EXIGENT_UN_TEMOIN:
            _exiger(
                bool((self.temoin or "").strip()),
                f"niveau {self.niveau!r} sans `temoin`. 🔴 Un niveau de "
                f"connaissance sans temoin tracable est une affirmation : c est "
                f"la porte que le registre des capacites a fermee apres avoir "
                f"pris QUATRE temoins faux ecrits de memoire.",
            )


def _champ(brut: Any, nom: str) -> Champ:
    _exiger(
        isinstance(brut, dict),
        f"reponse {nom!r} : un objet est attendu, portant `valeur`, `niveau` "
        f"et `source`.",
    )
    inconnues = sorted(set(brut) - {"valeur", "niveau", "source", "temoin"})
    _exiger(
        not inconnues,
        f"reponse {nom!r} : cle(s) inconnue(s) {inconnues}. ⚠ Une faute de "
        f"frappe ne doit pas devenir un champ silencieusement ignore.",
    )
    return Champ(
        valeur=brut.get("valeur"),
        niveau=str(brut.get("niveau", "declare")),
        source=str(brut.get("source", "")),
        temoin=brut.get("temoin"),
    )


@dataclass(frozen=True)
class Declaration:
    """Les six réponses, et rien d'autre.

    ⚠ Six, et pas davantage : un questionnaire interminable n'est pas un
    diagnostic, c'est un formulaire qu'on abandonne. L'affinement progressif
    appartient aux lots suivants.
    """

    libelle: str
    note: str
    #: Quels artefacts sont CEUX de ce client. ⚠ Vide par defaut.
    artefacts_du_client: dict[str, str]
    role: Champ
    categorie: Champ
    date_d_evaluation: Champ
    integrations: Champ
    campagne: Champ
    dossier: Champ
    #: Les réserves et contradictions **nommées**, jamais tranchées.
    reserves: tuple[str, ...] = field(default_factory=tuple)
    contradictions: tuple[str, ...] = field(default_factory=tuple)

    @property
    def niveau_le_plus_faible(self) -> str:
        """Le minimum des niveaux des six champs.

        🔴 Le minimum, et non la moyenne : une restitution vaut ce que vaut sa
        pire entrée, exactement comme un résultat économique porte le minimum
        des états de ses composantes.
        """
        rangs = [
            NIVEAUX_DE_CONNAISSANCE.index(c.niveau)
            for c in (
                self.role,
                self.categorie,
                self.date_d_evaluation,
                self.integrations,
                self.campagne,
                self.dossier,
            )
        ]
        return NIVEAUX_DE_CONNAISSANCE[min(rangs)]

    def pour_restitution(self) -> dict[str, Any]:
        """Ce que la surface affiche : chaque champ **avec** son niveau."""
        return {
            "libelle": self.libelle,
            "note": self.note,
            "artefacts_du_client": dict(self.artefacts_du_client),
            "niveau_le_plus_faible": self.niveau_le_plus_faible,
            "champs": {
                nom: {
                    "valeur": c.valeur,
                    "niveau": c.niveau,
                    "source": c.source,
                }
                for nom, c in (
                    ("role", self.role),
                    ("categorie", self.categorie),
                    ("date_d_evaluation", self.date_d_evaluation),
                    ("integrations", self.integrations),
                    ("campagne", self.campagne),
                    ("dossier", self.dossier),
                )
            },
            "reserves": list(self.reserves),
            "contradictions": list(self.contradictions),
        }


def _date(brut: Any) -> date:
    _exiger(
        bool(isinstance(brut, str) and brut.strip()),
        "`date_d_evaluation` absente. 🔴 Sans elle, aucune echeance ne se "
        "compare : un profil hors de sa date d applicabilite rend ZERO "
        "exigence, et l omettre ferait choisir cette date au moteur.",
    )
    try:
        return date.fromisoformat(str(brut).strip())
    except ValueError as erreur:
        msg = (
            f"`date_d_evaluation` = {brut!r} : format attendu `AAAA-MM-JJ`. "
            f"⚠ Une date mal formee ne doit pas devenir aujourd hui."
        )
        raise DiagnosticRefuse(msg) from erreur


def depuis_reponses(
    reponses: dict[str, Any],
    *,
    exigences: Any,
    matrice: Any,
) -> Declaration:
    """Valider les six réponses contre les vocabulaires **canoniques**.

    🔴 Les domaines sont **lus** : les rôles et catégories viennent du
    référentiel de la couche 3, les intégrations de la matrice des topologies.
    En retaper un seul rouvrirait `EVPACK-028` — un module qui affirmait son
    indépendance en prose tout en portant en dur le vocabulaire d'un texte.
    """
    _exiger(
        isinstance(reponses, dict),
        "la declaration n est pas un objet",
    )
    attendues = {
        "libelle",
        "role",
        "categorie",
        "date_d_evaluation",
        "integrations",
        "campagne",
        "dossier",
    }
    # ⚠ Une seule cle optionnelle, et NOMMEE : une note libre sur la
    # declaration. Tout le reste est refuse, pour qu une faute de frappe ne
    # devienne pas un champ silencieusement ignore.
    # ⚠ Deux cles optionnelles, et NOMMEES.
    #
    # `artefacts_du_client` n est PAS une septieme question posee au prospect :
    # c est une liaison d operateur, qui dit QUELS artefacts sont les siens --
    # l identifiant de son dossier, celui de sa campagne. 🔴 Sans elle, aucun
    # constat n est applique, et c est le bon defaut : supposer qu un dossier
    # trouve est le sien serait exactement l approximation que le perimetre
    # d un constat existe pour empecher.
    optionnelles = {"note", "artefacts_du_client"}
    manquantes = sorted(attendues - set(reponses))
    _exiger(
        not manquantes,
        f"reponse(s) manquante(s) : {manquantes}. 🔴 Les six sont exigees. Une "
        f"reponse omise n est pas un `inconnu` : `inconnu` se DECLARE, et il "
        f"produit une fourchette ; une omission ne produit rien du tout.",
    )
    surplus = sorted(set(reponses) - attendues - optionnelles)
    _exiger(not surplus, f"cle(s) inattendue(s) : {surplus}")

    note = str(reponses.get("note", "")).strip()
    artefacts = reponses.get("artefacts_du_client") or {}
    _exiger(
        isinstance(artefacts, dict),
        "`artefacts_du_client` : un objet source -> identifiant est attendu.",
    )
    inconnues_sources = sorted(set(artefacts) - set(CHAMPS_DE_SOURCE))
    _exiger(
        not inconnues_sources,
        f"`artefacts_du_client` : source(s) {inconnues_sources} hors du "
        f"domaine ferme ({', '.join(CHAMPS_DE_SOURCE)}). 🔴 `connecteur` n y "
        f"figure pas : aucun constat ne le surclasse, l attribution d une "
        f"observation a une integration n existant pas dans un dossier.",
    )
    libelle = str(reponses["libelle"]).strip()
    _exiger(bool(libelle), "`libelle` vide : un diagnostic se designe")

    role = _champ(reponses["role"], "role")
    categorie = _champ(reponses["categorie"], "categorie")
    jour = _champ(reponses["date_d_evaluation"], "date_d_evaluation")
    integrations = _champ(reponses["integrations"], "integrations")
    campagne = _champ(reponses["campagne"], "campagne")
    dossier = _champ(reponses["dossier"], "dossier")

    _exiger(
        role.valeur in exigences.roles,
        f"role {role.valeur!r} hors du vocabulaire du referentiel "
        f"({', '.join(exigences.roles)})",
    )
    _exiger(
        categorie.valeur in exigences.categories,
        f"categorie {categorie.valeur!r} hors du vocabulaire du referentiel "
        f"({', '.join(exigences.categories)})",
    )
    _date(jour.valeur)

    for nom, champ in (("campagne", campagne), ("dossier", dossier)):
        _exiger(
            champ.valeur in DISPONIBILITES,
            f"{nom} = {champ.valeur!r}, hors du domaine ferme "
            f"({', '.join(DISPONIBILITES)}). ⚠ `inconnu` est une reponse "
            f"LEGITIME, et elle produit une fourchette.",
        )
        # 🔴 Il y avait ici un second controle exigeant `niveau == "declare"`
        # sur ces deux champs. Il est RETIRE : depuis que la porte du `Champ`
        # n accepte plus que `declare`, il ne pouvait PLUS se declencher.
        #
        # ⚠ Une regle qui ne peut pas se declencher n est pas de la prudence :
        # c est du code mort habille en prudence, et elle laisse croire qu une
        # propriete est gardee alors que personne ne sait si elle l est. La
        # raison PROPRE a ces deux champs -- un fait d ENGAGEMENT client, que
        # rien ne derive -- est desormais ecrite la ou elle se tient, dans
        # `POURQUOI_REFUSE["derive"]`.

    reserves: list[str] = []
    if integrations.valeur is None:
        pass
    else:
        _exiger(
            isinstance(integrations.valeur, (list, tuple)),
            "`integrations.valeur` : une liste de slugs est attendue, `[]` "
            "pour « aucune », ou `null` pour « je ne sais pas ». 🔴 Les deux "
            "ne disent pas la meme chose.",
        )
        connues = sorted(matrice.integrations)
        inconnues = sorted(
            {str(x) for x in integrations.valeur} - set(connues)
        )
        _exiger(
            not inconnues,
            f"integration(s) inconnue(s) de la matrice : {inconnues}. "
            f"Connues : {', '.join(connues)}. 🔴 Une integration absente de la "
            f"matrice n a aucune topologie qualifiee : la supposer compatible "
            f"serait exactement le proxy supprime le 2026-12-02.",
        )
        # 🔴 « Declaree presente » n est PAS « operationnelle ». La reserve est
        # ecrite ici, et elle voyage jusqu a la restitution.
        for slug in sorted({str(x) for x in integrations.valeur}):
            topologies = matrice.par_integration(slug)
            observantes = [
                t for t in topologies if observations_possibles(t)[0]
            ]
            if not observantes:
                reserves.append(
                    f"`{slug}` est DECLAREE presente, et aucune de ses "
                    f"{len(topologies)} topologies qualifiees ne produit "
                    f"d observation soumise. Elle est donc presente SANS etre "
                    f"operationnelle pour la mesure : "
                    + observations_possibles(topologies[0])[1]
                )

    # 🔴 Les contradictions sont NOMMEES, jamais tranchees.
    contradictions: list[str] = []
    aucune_observation_possible = (
        integrations.valeur is not None
        and len(integrations.valeur) == 0
        and campagne.valeur == "indisponible"
    )
    if aucune_observation_possible and dossier.valeur == "disponible":
        contradictions.append(
            "un dossier de preuves est declare ASSEMBLE, alors qu aucune "
            "source d observation n est declaree -- ni integration, ni "
            "campagne. 🔴 Un dossier s assemble A PARTIR d observations : les "
            "deux declarations ne peuvent pas etre vraies ensemble. ⚠ Elles "
            "sont CONSERVEES telles quelles : trancher a la place du client "
            "fabriquerait une infrastructure qu il n a pas decrite."
        )

    return Declaration(
        libelle=libelle,
        note=note,
        artefacts_du_client={str(k): str(v) for k, v in artefacts.items()},
        role=role,
        categorie=categorie,
        date_d_evaluation=jour,
        integrations=integrations,
        campagne=campagne,
        dossier=dossier,
        reserves=tuple(reserves),
        contradictions=tuple(contradictions),
    )


def charger(chemin: Path, *, exigences: Any, matrice: Any) -> Declaration:
    """Charger une déclaration depuis un fichier JSON."""
    _exiger(chemin.is_file(), f"{chemin} : declaration absente")
    return depuis_reponses(
        json.loads(chemin.read_text(encoding="utf-8")),
        exigences=exigences,
        matrice=matrice,
    )


def vers_profil(declaration: Declaration, exigences: Any) -> Any:
    """Le profil réglementaire, construit par le moteur **existant**."""
    return exigences.profil(
        str(declaration.role.valeur),
        str(declaration.categorie.valeur),
        _date(declaration.date_d_evaluation.valeur),
    )


def vers_situation(declaration: Declaration, matrice: Any) -> Situation:
    """La `Situation` que la jointure consomme déjà.

    🔴 Trois chemins, et chacun dit une chose différente — c'est tout l'objet
    de `E4`. Le troisième est celui que `Situation.depuis_topologies` sait
    faire ; les deux premiers ne peuvent pas passer par lui, et son propre
    message de refus le dit : *« l'absence de liste ne dit pas si
    l'intégration manque ou si l'information manque »*.
    """
    campagne = str(declaration.campagne.valeur)
    dossier = str(declaration.dossier.valeur)
    # 🔴 `E5`. Le motif suit le NIVEAU du champ : un champ monte a `inspecte`
    # par un constat ne doit pas se relire « DECLARE par le client ». Sans
    # cela, la surface afficherait un constat sous l etiquette d un dire.
    # 🔴 TROIS cas, et ils se lisent sur des champs REELS -- le niveau et la
    # presence d un temoin. Aucun reniflage de chaine : une troisieme
    # situation existe, et elle a droit a son mot.
    def _motif(champ: Champ) -> str:
        if champ.niveau == "inspecte":
            return f"🟢 INSPECTE -- temoin `{champ.temoin}` : {champ.source}"
        if champ.temoin:
            # Un champ `declare` QUI PORTE un temoin ne peut venir que d un
            # desaccord : un constat s y oppose, et aucun des deux n a ete
            # prefere.
            return f"🔴 DESACCORD -- temoin `{champ.temoin}` : {champ.source}"
        return f"DECLARE par le client : {champ.source}"

    pourquoi_campagne = _motif(declaration.campagne)
    pourquoi_dossier = _motif(declaration.dossier)

    if declaration.integrations.valeur is None:
        # « je ne sais pas » — et surtout pas « aucune ».
        return Situation(
            libelle=declaration.libelle,
            sources={
                "connecteur": "inconnu",
                "campagne": campagne,
                "dossier": dossier,
            },
            pourquoi={
                "connecteur": (
                    "🔴 NON RENSEIGNE : le client n a pas declare ses "
                    "integrations. ⚠ Ce n est PAS « aucune » -- une absence "
                    "d information n est pas une absence d integration, et la "
                    "confondre annoncerait une couverture de zero. Le "
                    "resultat sort donc en FOURCHETTE. "
                    f"Origine : {declaration.integrations.source}"
                ),
                "campagne": pourquoi_campagne,
                "dossier": pourquoi_dossier,
            },
        )

    if len(declaration.integrations.valeur) == 0:
        # « aucune », et c est une absence CONSTATEE.
        return Situation(
            libelle=declaration.libelle,
            sources={
                "connecteur": "indisponible",
                "campagne": campagne,
                "dossier": dossier,
            },
            pourquoi={
                "connecteur": (
                    "DECLARE : le client declare n avoir AUCUNE des "
                    f"integrations qualifiees. Origine : "
                    f"{declaration.integrations.source}"
                ),
                "campagne": pourquoi_campagne,
                "dossier": pourquoi_dossier,
            },
        )

    topologies: list[str] = []
    for slug in sorted({str(x) for x in declaration.integrations.valeur}):
        topologies.extend(t.identifiant for t in matrice.par_integration(slug))
    return Situation.depuis_topologies(
        matrice,
        tuple(topologies),
        campagne=campagne,
        dossier=dossier,
        libelle=declaration.libelle,
        pourquoi_campagne=pourquoi_campagne,
        pourquoi_dossier=pourquoi_dossier,
    )


def topologies_compatibles(
    declaration: Declaration, matrice: Any
) -> dict[str, Any]:
    """Les intégrations **potentiellement** compatibles, et leur réserve.

    ⚠ « Potentiellement » n'est pas une prudence de langage : une topologie
    `demontre` l'est sur **notre** banc, pas chez le client. La restitution
    rend donc l'état de chaque topologie, et jamais un verdict.
    """
    if declaration.integrations.valeur is None:
        return {
            "renseigne": False,
            "pourquoi": (
                "🔴 Les integrations ne sont pas renseignees. Les 10 "
                "integrations qualifiees restent CANDIDATES, et aucune n est "
                "ecartee : une absence d information n ecarte rien."
            ),
            "candidates": sorted(matrice.integrations),
            "declarees": [],
        }
    declarees = sorted({str(x) for x in declaration.integrations.valeur})
    detail = []
    for slug in declarees:
        topologies = matrice.par_integration(slug)
        detail.append(
            {
                "integration": slug,
                "topologies_qualifiees": len(topologies),
                "topologies_qui_observent": sum(
                    1 for t in topologies if observations_possibles(t)[0]
                ),
                "etats": sorted({t.etat for t in topologies}),
            }
        )
    return {
        "renseigne": True,
        "pourquoi": (
            "DECLARE par le client, puis rapproche de la matrice. 🔴 Une "
            "topologie `demontre` l est sur NOTRE banc : cela n etablit pas "
            "qu elle tourne chez ce client."
        ),
        "candidates": sorted(matrice.integrations),
        "declarees": detail,
    }
