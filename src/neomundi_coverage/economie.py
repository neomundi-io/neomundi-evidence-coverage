"""L axe 3 — le modele economique. Neuf sorties, chacune avec son ETAT.

## 🔴 La regle qui structure tout ce module

**Ne JAMAIS deduire une economie de temps d un pourcentage de couverture.**

Les heures se calculent **tache par tache** et **exigence par exigence** :

    heures evitees = Σ_taches Σ_exigences (reference − residuel) × frequence

Le residuel depend du NIVEAU de couverture du besoin de preuve, et une exigence
non couverte n apporte **aucune** economie. ⚠ Un pourcentage d articles
multiplie par un forfait d heures donnerait un nombre du bon ordre de grandeur
et faux de construction -- c est pire qu un nombre visiblement absurde.

## Les neuf sorties, et celles qui sortent `non_calculable`

| # | sortie | etat aujourd hui |
|---|---|---|
| 1 | perimetre reglementaire applicable | 🟢 calcule |
| 2 | couverture documentaire effective | 🟢 calculee, **ventilee** |
| 3 | temps necessaire sans NeoMundi | 🟡 `hypothese` |
| 4 | temps residuel avec NeoMundi | 🟡 `hypothese` |
| 5 | heures economisees | 🟡 `hypothese` |
| 6 | ETP libere | 🟡 `hypothese`, sur une base **declaree** |
| 7 | economies brutes | 🟡 `hypothese` |
| 8 | prix NeoMundi | 🔴 `non_calculable` -- entree absente |
| 9 | economies nettes et ROI | 🔴 `non_calculable` -- depend de 8 |

🔴 **Aucune sortie n est `mesure`.** L etat le plus faible de la chaine
remonte jusqu au resultat : c est la seule propagation honnete. ⚠ Et depuis
la mise en simulation parametrique, l etat le plus faible possible est
`simule` -- qui ne garantit qu une coherence interne de modele.

## Les pieges nommes, et comment ils sont tenus

| piege | ce qui le tient |
|---|---|
| l **ETP** pris pour une unite universelle | la base est un parametre declare, cite |
| un **ROI** sur un cout suppose nul | `non_calculable` -- jamais un ROI infini |
| une **mutualisation** au-dela de 1,0 | refusee : elle compterait deux fois |
| un etat `mesure` sans mesure | le **minimum** des etats de la chaine remonte |
| `par_dossier` multiplie par les exigences | l unite est un domaine ferme |
| une regle de residuel **implicite** | declaree au jeu -- `REGLES_PAR_DOSSIER` |
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .contribution import GRANULARITES_DISJOINTES, Contribution

#: 🔴 Les SIX etats du contrat `neomundi.valorisation-2`, du plus FAIBLE au
#: plus FORT. L ORDRE compte : le moteur prend le MINIMUM des etats de la
#: chaine, et un `simule` quelque part rend tout le resultat `simule`.
#:
#: | etat | ce qu il garantit |
#: |---|---|
#: | `simule` | 🔴 rien qu une coherence INTERNE de modele -- aucune source exterieure |
#: | `estime` | un dire d expert INTERNE ; une personne en repond |
#: | `declare` | un TIERS NOMME l affirme -- attribuable, donc CONTESTABLE |
#: | `extrapole` | deduit d une mesure voisine, le lien declare |
#: | `mesure` | chronometre, avec protocole et au moins trois repetitions |
#: | `valide` | confirme par un tiers independant |
#:
#: ⚠ `declare` est AU-DESSUS de `estime` : une declaration attribuable peut
#: etre confrontee a son auteur, un dire interne ne peut l etre qu a nous-memes.
#: Ce n est pas une hierarchie de competence, c est une hierarchie de
#: CONTESTABILITE -- et elle est declaree pour etre contestee.
#:
#: 🔴 La v1 du contrat portait quatre etats et `hypothese` a la place de
#: `estime`. Un domaine ferme ne se modifie pas sans changer de version.
ETATS: tuple[str, ...] = (
    "simule",
    "estime",
    "declare",
    "extrapole",
    "mesure",
    "valide",
)

#: 🔴 L etat qu aucun rendu ne peut presenter comme un resultat experimental.
#:
#: ⚠ Le danger n est pas le modele : c est la PRESENTATION du modele. Un chiffre
#: sorti d un modele a l air d une mesure quand rien ne le distingue, et il a
#: l air d autant plus solide que le modele est soigne.
ETAT_SIMULE = "simule"

#: Domaine FERME des unites de tache.
UNITES: tuple[str, ...] = ("par_exigence", "par_dossier")

#: 🔴 Les TROIS durees d une tache, chacune portant son PROPRE etat.
#:
#: ⚠ Une seule etat par tache etait un defaut : C06 mesure le temps de
#: REFERENCE (manuel) et le temps RESIDUEL (assiste) separement, et
#: possiblement a des dates differentes. Un etat unique aurait force la mesure
#: d une des trois a attendre les deux autres.
DUREES: tuple[str, ...] = ("reference", "residuel_total", "residuel_partiel")

#: 🔴 Domaine FERME des regles de residuel pour une tache PAR DOSSIER.
#:
#: Une tache par dossier ne se fait qu une fois, pour un perimetre qui melange
#: des exigences couvertes et non couvertes. Il faut donc une regle, et elle ne
#: peut pas etre implicite.
#:
#: | regle | ce qu elle fait | ce qu elle vaut |
#: |---|---|---|
#: | `plus_defavorable` | retient le residuel du pire niveau present | 🔴 **ne se declenche JAMAIS** -- il reste toujours une exigence non couverte, donc l economie est toujours nulle |  # noqa: E501
#: | `pondere_par_couverture` | moyenne les residuels, ponderee par les effectifs | 🟢 rend un nombre, interpolation declaree |  # noqa: E501
#:
#: ⚠ La premiere version de ce module appliquait `plus_defavorable` **en dur**,
#: et les trois taches par dossier rendaient zero -- 288 h de reference
#: invisibles a toute economie, dans le scenario haut. Une regle qui ne peut pas
#: se declencher n est pas de la prudence : c est du code mort habille en
#: prudence, et elle sous-estimait sans le dire. La regle est donc **declaree
#: dans le jeu d hypotheses**, et l ecart entre les deux est mesure.
#:
#: 🔴 La ponderation porte sur les RESIDUELS D UNE TACHE, exigence par exigence.
#: Ce n est PAS un pourcentage de couverture converti en heures : chaque
#: exigence apporte le residuel de SON niveau, et une exigence non couverte
#: apporte le temps de reference entier.
REGLES_PAR_DOSSIER: tuple[str, ...] = (
    "plus_defavorable",
    "pondere_par_couverture",
)

#: Les couvertures qui ouvrent droit a un temps residuel.
#:
#: ⚠ Une exigence `besoin_non_couvert` ou `besoin_hors_portee_technique`
#: n apporte AUCUNE economie : la tache reste ENTIERE a la charge du client, et
#: elle garde donc son temps de reference.
COUVERTURES_AVEC_RESIDUEL: tuple[str, ...] = (
    "besoin_entierement_couvert",
    "besoin_partiellement_couvert",
)


class EconomieRefusee(Exception):
    """Le catalogue, les hypotheses, ou leur usage ne se tiennent pas."""


@dataclass(frozen=True)
class Valeur:
    """Un nombre, son etat, et ce dont il derive.

    🔴 L etat voyage AVEC le nombre, pas avec le document. Un tableau dont la
    legende dit « certaines valeurs sont estimees » ne dit pas lesquelles, et
    c est precisement l information qui compte.
    """

    nombre: float | None
    etat: str
    comment: str

    @property
    def calculable(self) -> bool:
        return self.nombre is not None

    @staticmethod
    def non_calculable(raison: str) -> Valeur:
        return Valeur(nombre=None, etat=ETATS[0], comment=raison)


@dataclass(frozen=True)
class Tache:
    """Une tache documentaire, avec ses durees et son unite."""

    identifiant: str
    libelle: str
    famille: str
    unite: str
    frequence_par_an: float
    reference_h: float
    residuel_total_h: float
    residuel_partiel_h: float
    #: 🔴 Un etat PAR DUREE, cle dans `DUREES`. Jamais un etat unique.
    etats: dict[str, str]
    limites: tuple[str, ...]
    #: Pour une tache `par_dossier` : le perimetre pour lequel la duree a ete
    #: ESTIMEE. `None` pour une tache `par_exigence`, qui n en a pas besoin.
    #:
    #: 🔴 Une duree par dossier ne varie pas avec le perimetre -- c est sa
    #: definition -- mais elle a ete estimee POUR un perimetre. L appliquer a un
    #: perimetre dix fois plus petit la rend fausse par exces.
    calibrage_exigences: int | None = None

    @property
    def etat_le_plus_faible(self) -> str:
        """L etat le plus faible des trois durees de CETTE tache."""
        return min(self.etats.values(), key=ETATS.index)

    def etat_de(self, duree: str) -> str:
        """L etat d UNE duree nommee."""
        return self.etats[duree]


@dataclass(frozen=True)
class Catalogue:
    """Le catalogue des taches, et l etat le plus faible qu il porte."""

    version: str
    taches: tuple[Tache, ...]
    #: Le schema lu -- 1 = un etat par tache, 2 = un etat par DUREE.
    schema_version: int = 2

    @property
    def etat_le_plus_faible(self) -> str:
        """L etat le plus faible de TOUT le catalogue.

        ⚠ Il sert d etat de TETE -- l annonce honnete -- et jamais a resumer
        la composition : celle-la se lit dans la ventilation par etat.
        """
        return min(
            (t.etat_le_plus_faible for t in self.taches), key=ETATS.index
        )

    def par_etat(self) -> dict[str, int]:
        """Combien de DUREES dans chaque etat. 🔴 Le compte qui ne ment pas."""
        compte = dict.fromkeys(ETATS, 0)
        for tache in self.taches:
            for duree in DUREES:
                compte[tache.etats[duree]] += 1
        return compte


@dataclass(frozen=True)
class Jeu:
    """Un jeu d hypotheses economiques, versionne et source."""

    identifiant: str
    libelle: str
    parametres: dict[str, dict[str, Any]] = field(repr=False, default_factory=dict)

    def valeur(self, nom: str) -> Valeur:
        entree = self.parametres.get(nom)
        if entree is None:
            msg = (
                f"le jeu {self.identifiant!r} ne porte pas le parametre {nom!r}. "
                "Le moteur ne comble aucun parametre : un defaut raisonnable "
                "finit par etre lu comme une mesure."
            )
            raise EconomieRefusee(msg)
        brut = entree.get("valeur")
        return Valeur(
            nombre=None if brut is None else float(brut),
            etat=str(entree.get("etat")),
            comment=str(entree.get("source") or ""),
        )


def _exiger(condition: bool, message: str) -> None:
    if not condition:
        raise EconomieRefusee(message)


def charger_catalogue(racine: Path) -> Catalogue:
    """Charger le catalogue des taches, et refuser s il ne se tient pas."""
    cible = racine / "taches.json"
    _exiger(cible.is_file(), f"catalogue des taches absent : {cible}")
    brut = json.loads(cible.read_text(encoding="utf-8"))
    schema = int(brut.get("schema_version") or 0)
    _exiger(
        schema in (1, 2),
        f"{cible.name} : schema_version {schema!r} inconnu. 1 = un etat par "
        "tache, 2 = un etat par DUREE.",
    )
    entrees = list(brut.get("taches") or [])
    _exiger(bool(entrees), f"{cible.name} ne porte aucune tache")

    taches: list[Tache] = []
    identifiants: list[str] = []
    for entree in entrees:
        identifiant = str(entree["id"])
        identifiants.append(identifiant)
        unite = str(entree["unite"])
        _exiger(
            unite in UNITES,
            f"{identifiant} : unite {unite!r} hors du domaine ferme "
            f"({', '.join(UNITES)}). Une tache `par_dossier` multipliee par le "
            "nombre d exigences serait fausse d un facteur vingt.",
        )
        # 🔴 Aiguillage sur le SCHEMA, jamais sur la presence d une cle : une
        # cle absente lue comme une valeur nulle est exactement le defaut que
        # le chargeur des correspondances avait deja eu a eviter.
        if schema == 1:
            # Schema 1 : un seul etat couvrait les trois durees. Conserve pour
            # que l artefact anterieur charge encore.
            unique = str(entree["etat_des_durees"])
            _exiger(
                unique in ETATS,
                f"{identifiant} : etat {unique!r} hors du domaine ferme "
                f"({', '.join(ETATS)})",
            )
            etats = dict.fromkeys(DUREES, unique)
        else:
            # 🔴 Une cle du schema 1 restee dans un fichier en schema 2 serait
            # IGNOREE EN SILENCE : elle declarerait un etat que personne ne
            # lit. C est la meme famille de defaut qu un drapeau accepte et
            # non branche, et elle se refuse au lieu de se tolerer.
            _exiger(
                "etat_des_durees" not in entree,
                f"{identifiant} : `etat_des_durees` est une cle du schema 1 et "
                "ce fichier declare le schema 2. Elle serait IGNOREE en "
                "silence, donc elle est refusee -- employer `etat_par_duree`.",
            )
            brut_etats = entree.get("etat_par_duree")
            _exiger(
                isinstance(brut_etats, dict),
                f"{identifiant} : schema 2 exige `etat_par_duree`, un etat PAR "
                "duree. 🔴 Un etat unique forcerait la mesure d une duree a "
                "attendre les deux autres.",
            )
            etats_declares: dict[str, Any] = dict(brut_etats or {})
            manquantes = [d for d in DUREES if d not in etats_declares]
            _exiger(
                not manquantes,
                f"{identifiant} : `etat_par_duree` ne porte pas {manquantes}. "
                "Les trois durees doivent declarer leur etat, meme identique.",
            )
            en_trop = sorted(set(etats_declares) - set(DUREES))
            _exiger(
                not en_trop,
                f"{identifiant} : `etat_par_duree` porte {en_trop}, hors du "
                f"domaine ferme ({', '.join(DUREES)})",
            )
            etats = {}
            for duree in DUREES:
                valeur = str(etats_declares[duree])
                _exiger(
                    valeur in ETATS,
                    f"{identifiant} : etat {valeur!r} de la duree {duree!r} hors "
                    f"du domaine ferme ({', '.join(ETATS)})",
                )
                etats[duree] = valeur
        reference = float(entree["temps_de_reference_h"])
        total = float(entree["temps_residuel_couverture_totale_h"])
        partiel = float(entree["temps_residuel_couverture_partielle_h"])
        # 🔴 Un residuel SUPERIEUR a la reference signifierait que NeoMundi
        # alourdit la tache. Ce n est pas impossible, mais ce serait une
        # affirmation forte : le moteur la refuse plutot que de rendre une
        # economie NEGATIVE qui se lirait comme un gain de signe oppose.
        _exiger(
            0 <= total <= reference and 0 <= partiel <= reference,
            f"{identifiant} : residuels {total} / {partiel} hors de [0, "
            f"{reference}]. Un residuel superieur a la reference rendrait une "
            "economie negative.",
        )
        # ⚠ Et le residuel PARTIEL doit etre au moins celui du TOTAL : une
        # couverture partielle ne peut pas economiser plus qu une totale.
        _exiger(
            partiel >= total,
            f"{identifiant} : le residuel partiel ({partiel}) est inferieur au "
            f"residuel total ({total}). Une couverture partielle ne peut pas "
            "economiser davantage qu une couverture totale.",
        )
        _exiger(
            float(entree["frequence_par_an"]) > 0,
            f"{identifiant} : frequence nulle ou negative",
        )
        calibrage = entree.get("calibre_pour_un_perimetre_de_exigences")
        _exiger(
            unite != "par_dossier" or isinstance(calibrage, int),
            f"{identifiant} : tache `par_dossier` sans calibrage declare. 🔴 Une "
            "duree par dossier a ete estimee POUR un perimetre donne ; sans le "
            "dire, elle s applique en silence a un perimetre vingt fois plus "
            "petit et surevalue l economie.",
        )
        taches.append(
            Tache(
                identifiant=identifiant,
                libelle=str(entree.get("libelle") or ""),
                famille=str(entree.get("famille") or ""),
                unite=unite,
                frequence_par_an=float(entree["frequence_par_an"]),
                reference_h=reference,
                residuel_total_h=total,
                residuel_partiel_h=partiel,
                etats=etats,
                limites=tuple(str(x) for x in (entree.get("limites") or [])),
                calibrage_exigences=int(calibrage) if isinstance(calibrage, int) else None,
            )
        )

    doublons = sorted({i for i in identifiants if identifiants.count(i) > 1})
    _exiger(not doublons, f"{cible.name} : taches en double -- {doublons}")
    return Catalogue(
        version=str(brut.get("catalogue_version") or ""),
        taches=tuple(taches),
        schema_version=schema,
    )


def charger_jeux(racine: Path) -> dict[str, Jeu]:
    """Charger les jeux d hypotheses, indexes par identifiant."""
    cible = racine / "hypotheses.json"
    _exiger(cible.is_file(), f"jeux d hypotheses absents : {cible}")
    brut = json.loads(cible.read_text(encoding="utf-8"))
    jeux: dict[str, Jeu] = {}
    for entree in brut.get("jeux") or []:
        identifiant = str(entree["id"])
        _exiger(
            identifiant not in jeux,
            f"{cible.name} : jeu {identifiant!r} en double",
        )
        jeux[identifiant] = Jeu(
            identifiant=identifiant,
            libelle=str(entree.get("libelle") or ""),
            parametres={str(k): dict(v) for k, v in entree["parametres"].items()},
        )
    _exiger(bool(jeux), f"{cible.name} ne porte aucun jeu")
    return jeux


@dataclass(frozen=True)
class Resultat:
    """Les neuf sorties, chacune avec son etat et sa derivation."""

    profil: str
    jeu: str
    catalogue: str
    #: La regle de residuel appliquee aux taches par dossier -- declaree.
    regle_par_dossier: str
    #: 1 — le perimetre applicable.
    exigences_applicables: int
    #: 2 — la couverture, VENTILEE et jamais sommee.
    entierement_couvertes: int
    partiellement_couvertes: int
    non_couvertes: int
    hors_portee_technique: int
    #: 3 a 7.
    temps_sans_neomundi: Valeur
    temps_residuel: Valeur
    heures_economisees: Valeur
    etp_libere: Valeur
    economies_brutes: Valeur
    #: 8 et 9.
    prix_neomundi: Valeur
    economies_nettes: Valeur
    roi: Valeur
    #: Le detail par tache, pour que le total soit relisible.
    par_tache: tuple[dict[str, Any], ...]
    limites: tuple[str, ...]
    #: 🔴 Les ecarts de calibrage constates. VIDE n est pas « aucune limite » :
    #: c est « le perimetre est dans l ordre de grandeur estime ».
    alertes: tuple[str, ...] = ()
    #: 🔴 LA VENTILATION PAR ETAT -- ce que le simulateur doit montrer.
    #:
    #: Les heures evitees, reparties selon l etat de la mesure qui les etablit.
    #: ⚠ Elles s additionnent au total, et c est la seule somme legitime ici :
    #: additionner des heures `hypothese` a des heures `mesure` pour n annoncer
    #: qu un chiffre serait exactement la confusion que ce champ empeche.
    heures_evitees_par_etat: dict[str, float] = field(default_factory=dict)
    temps_sans_neomundi_par_etat: dict[str, float] = field(default_factory=dict)
    temps_residuel_par_etat: dict[str, float] = field(default_factory=dict)
    #: Combien de DUREES du catalogue dans chaque etat.
    durees_par_etat: dict[str, int] = field(default_factory=dict)
    #: La granularite de preuve employee pour l imputation -- declaree.
    granularite_de_preuve: str = "par_signature_de_preuve"
    #: La part du gain accordee a une exigence qui CITE une preuve existante.
    part_incrementale: float = 1.0
    #: Combien d exigences ne sont pas la premiere de leur groupe de preuve.
    exigences_partageant_une_preuve: int = 0

    def decomptes(self) -> dict[str, Any]:
        def rendu(valeur: Valeur) -> dict[str, Any]:
            return {
                "valeur": valeur.nombre,
                "etat": valeur.etat if valeur.calculable else "non_calculable",
                "comment": valeur.comment,
            }

        return {
            "profil": self.profil,
            "jeu_d_hypotheses": self.jeu,
            "regle_residuel_par_dossier": self.regle_par_dossier,
            "granularite_de_preuve": self.granularite_de_preuve,
            "part_incrementale_sur_preuve_partagee": self.part_incrementale,
            "exigences_partageant_une_preuve": self.exigences_partageant_une_preuve,
            "catalogue_de_taches": self.catalogue,
            "1_exigences_applicables": self.exigences_applicables,
            "2_couverture_ventilee": {
                "entierement_couvertes": self.entierement_couvertes,
                "partiellement_couvertes": self.partiellement_couvertes,
                "non_couvertes": self.non_couvertes,
                "hors_portee_technique": self.hors_portee_technique,
            },
            "3_temps_sans_neomundi_h": rendu(self.temps_sans_neomundi),
            "4_temps_residuel_h": rendu(self.temps_residuel),
            "5_heures_economisees_h": rendu(self.heures_economisees),
            # 🔴 La ventilation accompagne TOUJOURS le total. Un lecteur qui ne
            # voit que le total ne sait pas ce qu il lit.
            "5_heures_economisees_PAR_ETAT": dict(self.heures_evitees_par_etat),
            "3_temps_sans_neomundi_PAR_ETAT": dict(self.temps_sans_neomundi_par_etat),
            "4_temps_residuel_PAR_ETAT": dict(self.temps_residuel_par_etat),
            "durees_du_catalogue_par_etat": dict(self.durees_par_etat),
            "6_etp_libere": rendu(self.etp_libere),
            "7_economies_brutes_eur": rendu(self.economies_brutes),
            "8_prix_neomundi_eur": rendu(self.prix_neomundi),
            "9_economies_nettes_eur": rendu(self.economies_nettes),
            "9_roi": rendu(self.roi),
            "alertes": list(self.alertes),
        }


def _minimum(*etats: str) -> str:
    return min(etats, key=ETATS.index)


def calculer(
    contribution_: Contribution,
    catalogue: Catalogue,
    jeu: Jeu,
) -> Resultat:
    """Les neuf sorties, pour un profil, un catalogue et un jeu d hypotheses.

    🔴 Le calcul est TACHE PAR TACHE et EXIGENCE PAR EXIGENCE. Aucun
    pourcentage de couverture n entre dans une heure.
    """
    compte = contribution_.par_couverture()
    dossiers = jeu.valeur("nombre_de_dossiers_par_an")
    _exiger(
        dossiers.calculable and dossiers.nombre is not None and dossiers.nombre > 0,
        f"le jeu {jeu.identifiant!r} declare un nombre de dossiers nul ou absent",
    )
    regle_brute = jeu.parametres.get("regle_residuel_par_dossier") or {}
    regle = str(regle_brute.get("valeur") or "")
    _exiger(
        regle in REGLES_PAR_DOSSIER,
        f"le jeu {jeu.identifiant!r} declare la regle par dossier {regle!r}, hors "
        f"du domaine ferme ({', '.join(REGLES_PAR_DOSSIER)}). 🔴 La regle ne peut "
        "pas etre implicite : appliquee en dur, `plus_defavorable` rendait zero "
        "sur les trois taches par dossier sans jamais le dire.",
    )
    # 🔴 LA DEDUPLICATION DE PREUVE. Deux parametres declares, et le second
    # borne a [0, 1].
    #
    # ⚠ Mon premier modele etait faux : j avais suppose que le partage se
    # traitait en changeant l UNITE de travail (par capacite au lieu de par
    # exigence). Mesure : 38 unites contre 26 -- une decomposition PLUS FINE,
    # qui aurait AUGMENTE la charge au lieu de dedupliquer l economie.
    #
    # 🔴 Le double comptage est dans l ECONOMIE : `CAP-MES-ABSENCE-PAR-SIGNAL`
    # sert SEPT exigences, et le gain de cette preuve-la etait compte sept fois.
    granularite_brute = jeu.parametres.get("granularite_de_preuve") or {}
    granularite = str(granularite_brute.get("valeur") or "")
    _exiger(
        granularite in GRANULARITES_DISJOINTES,
        f"le jeu {jeu.identifiant!r} declare la granularite de preuve "
        f"{granularite!r}, hors des granularites DISJOINTES "
        f"({', '.join(GRANULARITES_DISJOINTES)}). 🔴 Une granularite non "
        "disjointe place une exigence dans plusieurs groupes, et le facteur "
        "incremental la compterait plusieurs fois -- le defaut meme qu il doit "
        "corriger.",
    )
    part_incrementale = jeu.valeur("part_incrementale_sur_preuve_partagee")
    _exiger(
        part_incrementale.nombre is not None
        and 0.0 <= float(part_incrementale.nombre) <= 1.0,
        f"le jeu {jeu.identifiant!r} declare une part incrementale de "
        f"{part_incrementale.nombre!r}, hors de [0, 1]. 🔴 Au-dela de 1,0 une "
        "exigence qui CITE une preuve existante economiserait plus que celle "
        "qui l a fait PRODUIRE.",
    )
    rangs = contribution_.rang_dans_son_groupe(granularite)
    partagees = contribution_.exigences_partageant_une_preuve(granularite)
    facteur_incremental = (
        1.0
        if part_incrementale.nombre is None
        else float(part_incrementale.nombre)
    )

    mutualisation = jeu.valeur("mutualisation_entre_referentiels")
    _exiger(
        mutualisation.nombre is not None and 0 < mutualisation.nombre <= 1.0,
        f"le jeu {jeu.identifiant!r} declare une mutualisation de "
        f"{mutualisation.nombre!r}. 🔴 Au-dela de 1,0 elle ferait compter DEUX "
        "FOIS la meme tache entre deux produits.",
    )

    # 🔴 Les deux facteurs de duree. Ils varient en sens OPPOSE entre
    # scenarios : ce qui compte n est pas l echelle mais le RATIO -- de combien
    # NeoMundi reduit le travail. Les faire varier dans le meme sens ne
    # changerait que l echelle, et le ratio resterait identique.
    facteur_reference = jeu.valeur("facteur_duree_de_reference")
    facteur_residuel_duree = jeu.valeur("facteur_residuel")
    for nom, valeur in (
        ("facteur_duree_de_reference", facteur_reference),
        ("facteur_residuel", facteur_residuel_duree),
    ):
        _exiger(
            valeur.nombre is not None and float(valeur.nombre) > 0,
            f"le jeu {jeu.identifiant!r} declare {nom} = {valeur.nombre!r}. "
            "🔴 Un facteur nul ou negatif rendrait une duree nulle ou negative, "
            "et une duree negative se lirait comme un gain.",
        )
    coef_reference = (
        1.0 if facteur_reference.nombre is None else float(facteur_reference.nombre)
    )
    coef_residuel = (
        1.0
        if facteur_residuel_duree.nombre is None
        else float(facteur_residuel_duree.nombre)
    )

    reference_totale = 0.0
    residuel_total = 0.0
    detail: list[dict[str, Any]] = []
    alertes: list[str] = []
    # 🔴 La VENTILATION par etat. Elle existe pour que le simulateur puisse
    # dire « X heures mesurees, Y heures hypothetiques » -- jamais un total
    # indifferencie dont la legende dirait « certaines valeurs sont estimees ».
    reference_par_etat: dict[str, float] = dict.fromkeys(ETATS, 0.0)
    residuel_par_etat: dict[str, float] = dict.fromkeys(ETATS, 0.0)
    evitees_par_etat: dict[str, float] = dict.fromkeys(ETATS, 0.0)

    for tache in catalogue.taches:
        # 🔴 Les durees du catalogue, mises a l echelle par les facteurs du
        # scenario. ⚠ Le catalogue n est PAS modifie : il reste la source, et
        # les facteurs sont des parametres du jeu.
        reference_h = tache.reference_h * coef_reference
        residuel_total_h = tache.residuel_total_h * coef_residuel
        residuel_partiel_h = tache.residuel_partiel_h * coef_residuel
        # ⚠ Un residuel mis a l echelle peut DEPASSER sa reference quand les
        # deux facteurs divergent. Le moteur le BORNE, parce qu une economie
        # negative se lirait comme un gain de signe oppose.
        residuel_total_h = min(residuel_total_h, reference_h)
        residuel_partiel_h = min(residuel_partiel_h, reference_h)
        if tache.unite == "par_exigence":
            # 🔴 TOUTES les exigences applicables comptent au temps de
            # reference : le client les traite, couvertes ou non.
            unites_reference = float(contribution_.denominateur)
            # 🔴 LA DEDUPLICATION. Une exigence couverte qui n est PAS la
            # premiere de son groupe de preuve ne fait pas PRODUIRE la preuve :
            # elle la CITE. Son economie est donc reduite a la part
            # incrementale declaree.
            #
            # ⚠ Le residuel MONTE quand on deduplique -- l economie baisse. Et
            # c est la direction honnete : le gain d une preuve partagee ne se
            # compte qu une fois.
            # 🔴 `nombre or 1.0` traitait 0.0 comme FAUX : le reglage le plus
            # PRUDENT (aucune economie pour une exigence qui cite une preuve
            # existante) devenait silencieusement le plus GENEREUX. Mesure
            # avant correction : part 0,0 rendait 196,15 h, exactement comme
            # part 1,0.
            #
            # ⚠ C est le piege Python le plus courant sur un parametre dont
            # ZERO est une valeur legitime -- et ici zero est la borne la plus
            # defendable.
            facteur = facteur_incremental
            residuel = 0.0
            for ligne in contribution_.lignes:
                if ligne.couverture_du_besoin == "besoin_entierement_couvert":
                    residuel_de_la_ligne = residuel_total_h
                elif ligne.couverture_du_besoin == "besoin_partiellement_couvert":
                    residuel_de_la_ligne = residuel_partiel_h
                else:
                    continue
                if rangs.get(ligne.exigence, 0) > 0:
                    # L economie est reduite : residuel = reference moins la
                    # part incrementale du gain.
                    gain = reference_h - residuel_de_la_ligne
                    residuel_de_la_ligne = reference_h - gain * facteur
                residuel += residuel_de_la_ligne
            # ⚠ Les non couvertes et les hors portee gardent le temps de
            # REFERENCE : aucune economie, et c est la conduite juste.
            residuel += (
                compte["besoin_non_couvert"] + compte["besoin_hors_portee_technique"]
            ) * reference_h
        else:
            unites_reference = 1.0
            if contribution_.denominateur == 0:
                # Aucune exigence applicable : il n y a pas de dossier a faire.
                residuel = 0.0
                unites_reference = 0.0
            elif regle == "plus_defavorable":
                # ⚠ Choisir le plus favorable surevaluerait l economie de tout
                # dossier portant une seule exigence couverte. Mais choisir le
                # plus defavorable rend zero des qu UNE exigence n est pas
                # couverte -- ce qui est le cas de tout perimetre reel.
                if compte["besoin_non_couvert"] or compte["besoin_hors_portee_technique"]:
                    residuel = reference_h
                elif compte["besoin_partiellement_couvert"]:
                    residuel = residuel_partiel_h
                else:
                    residuel = residuel_total_h
            else:
                # 🔴 Ponderation par les EFFECTIFS, residuel par residuel. Une
                # exigence non couverte apporte le temps de REFERENCE entier :
                # c est ce qui empeche la moyenne de flatter la couverture.
                residuel = (
                    compte["besoin_entierement_couvert"] * residuel_total_h
                    + compte["besoin_partiellement_couvert"] * residuel_partiel_h
                    + (
                        compte["besoin_non_couvert"]
                        + compte["besoin_hors_portee_technique"]
                    )
                    * reference_h
                ) / contribution_.denominateur

        frequence = tache.frequence_par_an
        if tache.unite == "par_dossier":
            # ⚠ `dossiers` est garde `> 0` plus haut ; on lit quand meme
            # explicitement, parce qu un garde distant peut bouger.
            frequence *= 1.0 if dossiers.nombre is None else float(dossiers.nombre)
            # 🔴 L alerte de calibrage. Elle ne corrige RIEN -- le moteur ne met
            # aucune duree a l echelle, parce qu une loi d echelle inventee
            # serait une seconde hypothese cachee derriere la premiere. Elle
            # rend l ecart VISIBLE, pour qu un chiffre hors calibrage ne se
            # presente pas seul.
            calibre = tache.calibrage_exigences or 0
            reel = contribution_.denominateur
            if calibre and reel and (reel / calibre >= 2 or calibre / reel >= 2):
                alertes.append(
                    f"{tache.identifiant} : duree estimee pour {calibre} exigences, "
                    f"appliquee a un perimetre de {reel}. "
                    f"🔴 Ecart d un facteur {max(reel, calibre) / min(reel, calibre):.1f} "
                    "-- le chiffre ne doit pas etre presente sans cette alerte."
                )

        heures_reference = unites_reference * reference_h * frequence
        heures_residuelles = residuel * frequence
        reference_totale += heures_reference
        residuel_total += heures_residuelles

        # Quelles durees de residuel cette tache a-t-elle REELLEMENT employees ?
        # Une exigence non couverte consomme le temps de REFERENCE, pas un
        # residuel : son etat est celui de la reference.
        employees = {"reference"}
        if compte["besoin_entierement_couvert"] or tache.unite == "par_dossier":
            employees.add("residuel_total")
        if compte["besoin_partiellement_couvert"] or tache.unite == "par_dossier":
            employees.add("residuel_partiel")
        etat_de_la_tache = _minimum(*(tache.etat_de(d) for d in sorted(employees)))
        # 🔴 La ventilation doit suivre la MEME chaine que l annonce. Sans
        # cela, la tete disait `simule` et la ventilation attribuait tout a
        # `estime` -- deux affirmations contradictoires dans le meme rendu, et
        # la plus flatteuse etait la plus detaillee.
        #
        # ⚠ La deduplication ne touche que les taches PAR EXIGENCE : une tache
        # par dossier ne depend pas du partage de preuve entre exigences.
        if coef_reference != 1.0 or coef_residuel != 1.0:
            etat_de_la_tache = _minimum(
                etat_de_la_tache, facteur_reference.etat, facteur_residuel_duree.etat
            )
        if (
            tache.unite == "par_exigence"
            and partagees > 0
            and facteur_incremental != 1.0
        ):
            etat_de_la_tache = _minimum(
                etat_de_la_tache,
                str(granularite_brute.get("etat") or ETATS[0]),
                part_incrementale.etat,
            )

        evitees_de_la_tache = heures_reference - heures_residuelles
        reference_par_etat[tache.etat_de("reference")] += heures_reference
        residuel_par_etat[etat_de_la_tache] += heures_residuelles
        evitees_par_etat[etat_de_la_tache] += evitees_de_la_tache

        detail.append(
            {
                "tache": tache.identifiant,
                "famille": tache.famille,
                "unite": tache.unite,
                "frequence_par_an": frequence,
                "heures_de_reference": round(heures_reference, 2),
                "heures_residuelles": round(heures_residuelles, 2),
                "heures_evitees": round(evitees_de_la_tache, 2),
                "etat": etat_de_la_tache,
                "etat_par_duree": {d: tache.etat_de(d) for d in sorted(employees)},
            }
        )

    # 🔴 TROIS chaines d etat, et pas une. Chaque sortie porte l etat des
    # seules entrees qui la composent.
    #
    # ⚠ Le defaut corrige : une chaine unique faisait porter aux HEURES l etat
    # du taux horaire. Aucun taux n entre dans une heure -- et le jour ou C06
    # mesure les durees, une chaine unique aurait annonce `hypothese` sur des
    # heures mesurees, a cause d une hypothese sans rapport. La mesure aurait
    # ete CACHEE par un parametre etranger.
    #
    # | sortie | ce qui la compose | donc son etat |
    # |---|---|---|
    # | 3, 4, 5 -- les heures | les durees, la mutualisation | `etat_heures` |
    # | 6 -- l ETP | les heures / la base ETP | `etat_etp` |
    # | 7, 9 -- les euros | les heures x le taux | `etat_euros` |
    # 🔴 Un parametre n affaiblit l etat d un resultat que s il en CHANGE la
    # valeur. La mutualisation vaut 1,0 : c est l element neutre, elle ne
    # multiplie rien. L inclure quand meme rendrait `mesure` INATTEIGNABLE sur
    # les heures -- il aurait fallu « mesurer » une mutualisation, ce qui n a
    # pas de sens -- et une regle inatteignable est du vocabulaire decoratif.
    # ⚠ Des qu elle s ecarte de 1,0, elle entre dans la chaine : a 0,8 elle
    # change le nombre, donc son etat compte.
    etat_heures = catalogue.etat_le_plus_faible
    valeur_mutualisation = (
        1.0 if mutualisation.nombre is None else float(mutualisation.nombre)
    )
    if valeur_mutualisation != 1.0:
        etat_heures = _minimum(etat_heures, mutualisation.etat)
    # 🔴 LA DEDUPLICATION ENTRE DANS LA CHAINE quand elle change la valeur.
    #
    # ⚠ Defaut mesure : les deux parametres de deduplication sont a l etat
    # `simule`, ils reduisaient l economie de 53 % -- et le resultat
    # s annoncait `estime`. L entree la plus FAIBLE ne se propageait pas, et un
    # chiffre sorti d un choix de MODELE se presentait comme un dire d expert.
    #
    # 🟢 Regle de l element neutre : la deduplication est l identite quand
    # AUCUNE exigence ne partage de groupe, ou quand la part incrementale vaut
    # 1,0. Dans ces deux cas elle ne change rien, donc elle n affaiblit rien.
    if coef_reference != 1.0 or coef_residuel != 1.0:
        # 🔴 Les facteurs de duree sont `simule`. Quand ils ne valent pas 1,0
        # ils CHANGENT la valeur, donc ils affaiblissent l etat -- regle de
        # l element neutre.
        etat_heures = _minimum(
            etat_heures, facteur_reference.etat, facteur_residuel_duree.etat
        )
    if partagees > 0 and facteur_incremental != 1.0:
        etat_heures = _minimum(
            etat_heures,
            str(granularite_brute.get("etat") or ETATS[0]),
            part_incrementale.etat,
        )
    etat_etp = _minimum(etat_heures, jeu.valeur("base_etp_heures_par_an").etat)
    etat_euros = _minimum(etat_heures, jeu.valeur("taux_horaire_charge_eur").etat)
    etat_chaine = etat_euros

    evitees = (reference_totale - residuel_total) * valeur_mutualisation
    taux = jeu.valeur("taux_horaire_charge_eur")
    base = jeu.valeur("base_etp_heures_par_an")
    prix = jeu.valeur("prix_neomundi_annuel_eur")
    integration = jeu.valeur("cout_integration_premiere_annee_eur")
    exploitation = jeu.valeur("cout_exploitation_annuel_eur")

    brutes = (
        Valeur(
            nombre=round(evitees * float(taux.nombre), 2),
            etat=etat_euros,
            comment=f"heures evitees x taux horaire charge ({taux.nombre} EUR)",
        )
        if taux.nombre is not None
        else Valeur.non_calculable("taux horaire absent du jeu d hypotheses")
    )

    etp = (
        Valeur(
            nombre=round(evitees / float(base.nombre), 3),
            etat=etat_etp,
            comment=(
                f"heures evitees / base ETP declaree ({base.nombre} h/an). 🔴 La "
                "base est une hypothese : 1 607, 1 820 ou 2 080 h donnent trois "
                "resultats pour les memes heures."
            ),
        )
        if base.calculable and base.nombre
        else Valeur.non_calculable("base ETP absente du jeu d hypotheses")
    )

    if not prix.calculable:
        nettes = Valeur.non_calculable(
            "🔴 le prix de NeoMundi est absent du jeu d hypotheses. Il est une "
            "ENTREE, decision commerciale du porteur du projet, et le moteur ne "
            "l invente pas."
        )
        roi = Valeur.non_calculable(
            "🔴 non calculable sans le prix. Un cout suppose nul rendrait un ROI "
            "INFINI et faux."
        )
    else:
        couts = float(prix.nombre or 0) + float(exploitation.nombre or 0)
        nettes = Valeur(
            nombre=round(float(brutes.nombre or 0) - couts, 2),
            etat=etat_chaine,
            comment="economies brutes moins prix et cout d exploitation",
        )
        roi = (
            Valeur(
                nombre=round(float(nettes.nombre or 0) / couts, 3),
                etat=etat_chaine,
                comment="economies nettes / couts incrementaux",
            )
            if couts > 0
            else Valeur.non_calculable("couts incrementaux nuls : ROI non defini")
        )

    return Resultat(
        profil=contribution_.profil,
        jeu=jeu.identifiant,
        catalogue=catalogue.version,
        regle_par_dossier=regle,
        granularite_de_preuve=granularite,
        part_incrementale=(
            1.0 if part_incrementale.nombre is None
            else float(part_incrementale.nombre)
        ),
        exigences_partageant_une_preuve=partagees,
        exigences_applicables=contribution_.denominateur,
        entierement_couvertes=compte["besoin_entierement_couvert"],
        partiellement_couvertes=compte["besoin_partiellement_couvert"],
        non_couvertes=compte["besoin_non_couvert"],
        hors_portee_technique=compte["besoin_hors_portee_technique"],
        temps_sans_neomundi=Valeur(
            nombre=round(reference_totale, 2),
            etat=min(
                (t.etat_de("reference") for t in catalogue.taches), key=ETATS.index
            ),
            comment="somme, tache par tache, des durees de reference x frequence",
        ),
        temps_residuel=Valeur(
            nombre=round(residuel_total, 2),
            etat=catalogue.etat_le_plus_faible,
            comment=(
                "somme des durees residuelles, par niveau de couverture ; une "
                "exigence non couverte garde son temps de REFERENCE"
            ),
        ),
        heures_economisees=Valeur(
            nombre=round(evitees, 2),
            etat=etat_heures,
            comment=(
                "Σ (reference − residuel) × frequence, tache par tache. 🔴 Aucun "
                "pourcentage de couverture n entre dans ce nombre."
            ),
        ),
        etp_libere=etp,
        economies_brutes=brutes,
        prix_neomundi=prix
        if prix.calculable
        else Valeur.non_calculable(
            "🔴 ABSENT : decision commerciale du porteur du projet"
        ),
        economies_nettes=nettes,
        roi=roi,
        par_tache=tuple(detail),
        limites=(
            f"🔴 Etats : heures={etat_heures}, ETP={etat_etp}, euros={etat_euros}. "
            "Chaque sortie porte l etat des seules entrees qui la composent -- "
            "des heures mesurees multipliees par un taux suppose ne font PAS une "
            "economie mesuree.",
            "🔴 Les sorties 8 et 9 sont non calculables tant que le prix n est "
            "pas fourni. C est un etat legitime, pas une panne.",
            f"⚠ Le cout d integration de premiere annee ({integration.nombre} EUR) "
            "n est PAS soustrait des economies nettes : il ne vaut que la "
            "premiere annee, et le melanger a un calcul annuel recurrent "
            "fausserait les deux.",
            "⚠ Une couverture partielle garde un residuel eleve a dessein. "
            "Quatorze exigences sur trente sont dans ce cas.",
            f"🔴 Deduplication de preuve : granularite {granularite}, part "
            f"incrementale {part_incrementale.nombre}. "
            f"{partagees} exigence(s) ne sont PAS la premiere de leur groupe de "
            "preuve -- leur economie etait comptee en double avant cette "
            "correction.",
            f"⚠ Regle de residuel par dossier appliquee : {regle}. Sous "
            "`plus_defavorable`, les trois taches par dossier rendent zero des "
            "qu une seule exigence n est pas couverte -- donc toujours.",
        ),
        alertes=tuple(alertes),
        heures_evitees_par_etat={
            k: round(v * valeur_mutualisation, 2)
            for k, v in evitees_par_etat.items()
            if v
        },
        temps_sans_neomundi_par_etat={
            k: round(v, 2) for k, v in reference_par_etat.items() if v
        },
        temps_residuel_par_etat={
            k: round(v, 2) for k, v in residuel_par_etat.items() if v
        },
        durees_par_etat={k: v for k, v in catalogue.par_etat().items() if v},
    )
