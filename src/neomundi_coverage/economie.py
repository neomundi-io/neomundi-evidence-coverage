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

🔴 **Aucune sortie n est `mesure`.** Vingt-et-une durees et vingt-et-un
parametres, tous a l etat `hypothese`. L etat le plus faible de la chaine
remonte jusqu au resultat : c est la seule propagation honnete.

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

from .contribution import Contribution

#: 🔴 Les etats, du plus faible au plus fort. L ORDRE compte : le moteur prend
#: le MINIMUM des etats de la chaine, et un `hypothese` quelque part rend tout
#: le resultat `hypothese`.
ETATS: tuple[str, ...] = ("hypothese", "extrapole", "mesure", "valide")

#: Domaine FERME des unites de tache.
UNITES: tuple[str, ...] = ("par_exigence", "par_dossier")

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
        return Valeur(nombre=None, etat="hypothese", comment=raison)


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
    etat: str
    limites: tuple[str, ...]
    #: Pour une tache `par_dossier` : le perimetre pour lequel la duree a ete
    #: ESTIMEE. `None` pour une tache `par_exigence`, qui n en a pas besoin.
    #:
    #: 🔴 Une duree par dossier ne varie pas avec le perimetre -- c est sa
    #: definition -- mais elle a ete estimee POUR un perimetre. L appliquer a un
    #: perimetre dix fois plus petit la rend fausse par exces.
    calibrage_exigences: int | None = None


@dataclass(frozen=True)
class Catalogue:
    """Le catalogue des taches, et l etat le plus faible qu il porte."""

    version: str
    taches: tuple[Tache, ...]

    @property
    def etat_le_plus_faible(self) -> str:
        return min((t.etat for t in self.taches), key=ETATS.index)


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
        etat = str(entree["etat_des_durees"])
        _exiger(
            etat in ETATS,
            f"{identifiant} : etat {etat!r} hors du domaine ferme "
            f"({', '.join(ETATS)})",
        )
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
                etat=etat,
                limites=tuple(str(x) for x in (entree.get("limites") or [])),
                calibrage_exigences=int(calibrage) if isinstance(calibrage, int) else None,
            )
        )

    doublons = sorted({i for i in identifiants if identifiants.count(i) > 1})
    _exiger(not doublons, f"{cible.name} : taches en double -- {doublons}")
    return Catalogue(
        version=str(brut.get("catalogue_version") or ""), taches=tuple(taches)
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
    mutualisation = jeu.valeur("mutualisation_entre_referentiels")
    _exiger(
        mutualisation.nombre is not None and 0 < mutualisation.nombre <= 1.0,
        f"le jeu {jeu.identifiant!r} declare une mutualisation de "
        f"{mutualisation.nombre!r}. 🔴 Au-dela de 1,0 elle ferait compter DEUX "
        "FOIS la meme tache entre deux produits.",
    )

    reference_totale = 0.0
    residuel_total = 0.0
    detail: list[dict[str, Any]] = []
    alertes: list[str] = []

    for tache in catalogue.taches:
        if tache.unite == "par_exigence":
            # 🔴 TOUTES les exigences applicables comptent au temps de
            # reference : le client les traite, couvertes ou non.
            unites_reference = float(contribution_.denominateur)
            residuel = (
                compte["besoin_entierement_couvert"] * tache.residuel_total_h
                + compte["besoin_partiellement_couvert"] * tache.residuel_partiel_h
            )
            # ⚠ Les non couvertes et les hors portee gardent le temps de
            # REFERENCE : aucune economie, et c est la conduite juste.
            residuel += (
                compte["besoin_non_couvert"] + compte["besoin_hors_portee_technique"]
            ) * tache.reference_h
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
                    residuel = tache.reference_h
                elif compte["besoin_partiellement_couvert"]:
                    residuel = tache.residuel_partiel_h
                else:
                    residuel = tache.residuel_total_h
            else:
                # 🔴 Ponderation par les EFFECTIFS, residuel par residuel. Une
                # exigence non couverte apporte le temps de REFERENCE entier :
                # c est ce qui empeche la moyenne de flatter la couverture.
                residuel = (
                    compte["besoin_entierement_couvert"] * tache.residuel_total_h
                    + compte["besoin_partiellement_couvert"] * tache.residuel_partiel_h
                    + (
                        compte["besoin_non_couvert"]
                        + compte["besoin_hors_portee_technique"]
                    )
                    * tache.reference_h
                ) / contribution_.denominateur

        frequence = tache.frequence_par_an
        if tache.unite == "par_dossier":
            frequence *= float(dossiers.nombre or 1)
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

        heures_reference = unites_reference * tache.reference_h * frequence
        heures_residuelles = residuel * frequence
        reference_totale += heures_reference
        residuel_total += heures_residuelles
        detail.append(
            {
                "tache": tache.identifiant,
                "famille": tache.famille,
                "unite": tache.unite,
                "frequence_par_an": frequence,
                "heures_de_reference": round(heures_reference, 2),
                "heures_residuelles": round(heures_residuelles, 2),
                "heures_evitees": round(heures_reference - heures_residuelles, 2),
                "etat": tache.etat,
            }
        )

    etat_chaine = _minimum(
        catalogue.etat_le_plus_faible,
        jeu.valeur("taux_horaire_charge_eur").etat,
        jeu.valeur("base_etp_heures_par_an").etat,
    )

    evitees = (reference_totale - residuel_total) * float(mutualisation.nombre or 1.0)
    taux = jeu.valeur("taux_horaire_charge_eur")
    base = jeu.valeur("base_etp_heures_par_an")
    prix = jeu.valeur("prix_neomundi_annuel_eur")
    integration = jeu.valeur("cout_integration_premiere_annee_eur")
    exploitation = jeu.valeur("cout_exploitation_annuel_eur")

    brutes = (
        Valeur(
            nombre=round(evitees * float(taux.nombre), 2),
            etat=etat_chaine,
            comment=f"heures evitees x taux horaire charge ({taux.nombre} EUR)",
        )
        if taux.nombre is not None
        else Valeur.non_calculable("taux horaire absent du jeu d hypotheses")
    )

    etp = (
        Valeur(
            nombre=round(evitees / float(base.nombre), 3),
            etat=etat_chaine,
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
        exigences_applicables=contribution_.denominateur,
        entierement_couvertes=compte["besoin_entierement_couvert"],
        partiellement_couvertes=compte["besoin_partiellement_couvert"],
        non_couvertes=compte["besoin_non_couvert"],
        hors_portee_technique=compte["besoin_hors_portee_technique"],
        temps_sans_neomundi=Valeur(
            nombre=round(reference_totale, 2),
            etat=catalogue.etat_le_plus_faible,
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
            etat=etat_chaine,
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
            f"🔴 Etat de la chaine : {etat_chaine}. Aucune duree et aucun "
            "parametre n est mesure a ce jour.",
            "🔴 Les sorties 8 et 9 sont non calculables tant que le prix n est "
            "pas fourni. C est un etat legitime, pas une panne.",
            f"⚠ Le cout d integration de premiere annee ({integration.nombre} EUR) "
            "n est PAS soustrait des economies nettes : il ne vaut que la "
            "premiere annee, et le melanger a un calcul annuel recurrent "
            "fausserait les deux.",
            "⚠ Une couverture partielle garde un residuel eleve a dessein. "
            "Quatorze exigences sur trente sont dans ce cas.",
            f"⚠ Regle de residuel par dossier appliquee : {regle}. Sous "
            "`plus_defavorable`, les trois taches par dossier rendent zero des "
            "qu une seule exigence n est pas couverte -- donc toujours.",
        ),
        alertes=tuple(alertes),
    )
