"""Le rapprochement exigence ↔ capacite : CANDIDAT, jamais valide.

## 🔴 Deux versions, et le chargeur les distingue par leur schema

| version | ce qu elle porte | `schema_version` |
|---|---|---|
| `v0` | le squelette, toutes lignes `non_evalue`, zero candidate | `1` |
| `v1` | les correspondances **candidates**, avec la couverture du besoin | `2` |

⚠ `v0` n est pas supprimee : elle est l etat anterieur, et un artefact
versionne se conserve. Le chargeur aiguille sur `schema_version` plutot que de
deviner la forme -- deviner fait lire un champ absent comme une valeur nulle.

## 🔴 Trois echelles qui ne se confondent jamais

| echelle | ou elle vit | sur quoi elle porte |
|---|---|---|
| **couverture du besoin** | ici, `v1` | ce que les capacites POURRAIENT documenter |
| **niveau de contribution** | couche 3 | ce que la mesure **a** documente |
| **conformite** | nulle part | personne ne la produit |

Les deux premieres sont des domaines fermes **disjoints**, et un test le
verifie en lisant celui de la couche 3 dans son contrat. ⚠ Si un mot passait
d un domaine a l autre, un lecteur croirait lire une couverture reelle la ou il
ne lit qu un potentiel.

## 🔴 Ce que le chargeur refuse

1. un **niveau de la couche 3** n importe ou dans une ligne -- le controle lit
   la **ligne entiere**, pas une cle attendue ;
2. une exigence **inconnue**, **manquante**, ou **en double** ;
3. une capacite **inconnue** du registre canonique, ou **sans temoin** -- ce que
   le registre ne compte pas ne peut rien porter ;
4. un **statut** hors du domaine declare, qui ne porte qu une valeur :
   `candidate`. 🔴 Il n existe **aucune** valeur signifiant « valide
   juridiquement », donc aucune ligne ne peut le pretendre ;
5. une couverture **sans part manquante nommee** -- une couverture dont on ne
   dit pas ce qui reste a la charge du client se lit comme une couverture
   totale ;
6. une couverture **etablie sans capacite citee** (une affirmation sans appui),
   et une **absence** de couverture **avec** des capacites citees (un appui sans
   conclusion).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .registre_capacites import RegistreConsomme

#: 🔴 Le domaine des statuts, et il ne porte qu UNE valeur.
#:
#: Aucune valeur ne signifie « valide juridiquement ». C est volontaire : tant
#: qu aucun juriste ne s est prononce, le vocabulaire ne doit pas offrir le mot.
STATUTS: tuple[str, ...] = ("candidate",)

#: Le domaine des etats de `v0`, conserve pour que l artefact anterieur charge.
ETATS_V0: tuple[str, ...] = ("non_evalue",)

#: 🔴 Domaine FERME de l etat d une VERSION de rapprochement.
#:
#: ⚠ Defaut mesure le 2026-12-01 : `v0` couvrait les 30 exigences de son
#: epoque. Le referentiel de la couche 3 en porte 41 depuis, et `v0` n en
#: couvrait plus la totalite -- il a cesse de charger, avec un message parlant
#: d exigences manquantes alors que le probleme etait tout autre.
#:
#: 🔴 Le defaut n etait PAS dans `v0` : un rapprochement VERSIONNE avait perdu
#: son vis-a-vis en silence, parce que l extraction des exigences se regenere
#: EN PLACE. Un artefact versionne doit donc declarer s il est encore ACTIF,
#: parce que son vis-a-vis bouge sans lui.
STATUTS_DE_VERSION: tuple[str, ...] = ("active", "supersede")

#: 🔴 Domaine FERME de la couverture du BESOIN DE PREUVE -- potentielle.
#:
#: ⚠ Tous les libelles sont prefixes `besoin_`, a dessein : ils doivent etre
#: lexicalement INCONFONDABLES avec les cinq niveaux de la couche 3, qui se
#: calculent sur des observations reelles.
COUVERTURES: tuple[str, ...] = (
    "besoin_entierement_couvert",
    "besoin_partiellement_couvert",
    "besoin_non_couvert",
    "besoin_hors_portee_technique",
)

#: Les couvertures qui valent une CONTRIBUTION etablie au sens de l axe 2.
#:
#: ⚠ Elles ne s additionnent pas dans un chiffre unique : la ventilation est
#: rendue separement. « Sans addition abusive » est une regle du plan directeur.
COUVERTURES_CONTRIBUTIVES: tuple[str, ...] = (
    "besoin_entierement_couvert",
    "besoin_partiellement_couvert",
)


class CorrespondancesRefusees(Exception):
    """Le fichier est absent, incoherent, ou presume une couverture."""


def _niveaux_de_la_couche_3() -> frozenset[str]:
    """Les cinq niveaux, LUS du contrat L3 -- jamais retapes ici."""
    from .contrat_l3 import charger as charger_contrat

    return frozenset(charger_contrat().niveaux)


@dataclass(frozen=True)
class Ligne:
    """Une ligne de rapprochement."""

    exigence: str
    statut: str
    #: `None` pour `v0`, qui ne portait aucune couverture.
    couverture_du_besoin: str | None
    capacites_candidates: tuple[str, ...]
    ce_qui_manque: str
    limites: tuple[str, ...]

    @property
    def contribue(self) -> bool:
        """Une contribution ETABLIE : entierement ou partiellement."""
        return self.couverture_du_besoin in COUVERTURES_CONTRIBUTIVES


@dataclass(frozen=True)
class Rapprochement:
    """Le rapprochement charge, et sa version."""

    corpus_id: str
    corpus_version: str
    version: str
    schema_version: int
    lignes: tuple[Ligne, ...]
    #: 🔴 `supersede` = etat anterieur conserve. Il ne peut alimenter AUCUN axe.
    statut_de_version: str = "active"
    #: La version de referentiel que ce rapprochement VISE.
    referentiel_vise: dict[str, Any] = field(default_factory=dict)

    @property
    def est_active(self) -> bool:
        return self.statut_de_version == "active"

    def ligne(self, exigence: str) -> Ligne:
        for entree in self.lignes:
            if entree.exigence == exigence:
                return entree
        msg = f"exigence {exigence!r} absente du rapprochement"
        raise CorrespondancesRefusees(msg)

    def decomptes(self) -> dict[str, Any]:
        """Les effectifs, SANS addition entre couvertures."""
        par_couverture: dict[str, int] = dict.fromkeys(COUVERTURES, 0)
        for entree in self.lignes:
            if entree.couverture_du_besoin:
                par_couverture[entree.couverture_du_besoin] += 1
        return {
            "version": self.version,
            "schema_version": self.schema_version,
            "lignes": len(self.lignes),
            "par_couverture": par_couverture,
            "capacites_candidates_citees": sum(
                len(x.capacites_candidates) for x in self.lignes
            ),
            "capacites_distinctes_citees": len(
                {c for x in self.lignes for c in x.capacites_candidates}
            ),
        }


def _exiger(condition: bool, message: str) -> None:
    if not condition:
        raise CorrespondancesRefusees(message)


def charger(
    racine: Path, exigences: Path, registre: RegistreConsomme
) -> Rapprochement:
    """Charger un rapprochement, et refuser toute presomption."""
    cible = racine / "correspondances.json"
    _exiger(cible.is_file(), f"rapprochement absent : {cible}")
    brut = json.loads(cible.read_text(encoding="utf-8"))
    schema = int(brut.get("schema_version") or 0)
    _exiger(
        schema in (1, 2),
        f"{cible.name} : schema_version {schema!r} inconnu. Le chargeur aiguille "
        "sur le schema plutot que de deviner la forme -- deviner ferait lire un "
        "champ absent comme une valeur nulle.",
    )

    statut_de_version = str(brut.get("statut_de_version") or "active")
    _exiger(
        statut_de_version in STATUTS_DE_VERSION,
        f"{cible.name} : statut de version {statut_de_version!r} hors du "
        f"domaine ferme ({', '.join(STATUTS_DE_VERSION)})",
    )

    source = json.loads((exigences / "exigences.json").read_text(encoding="utf-8"))
    connues = {str(x["exigence"]) for x in source["exigences"]}
    _exiger(bool(connues), "l extraction des exigences est vide")

    comptabilisees = registre.comptabilisees
    toutes = registre.toutes
    interdits = _niveaux_de_la_couche_3()

    lignes: list[Ligne] = []
    vues: list[str] = []
    for entree in brut.get("correspondances") or []:
        exigence = str(entree.get("exigence") or "")
        _exiger(bool(exigence), f"{cible.name} : une ligne sans exigence")
        vues.append(exigence)
        _exiger(
            exigence in connues,
            f"{cible.name} : l exigence {exigence!r} est inconnue de l extraction "
            f"({len(connues)} exigences). Le rapprochement et l extraction "
            "parleraient de deux choses.",
        )

        # 🔴 LA PORTE : aucun niveau de la couche 3, sous aucune cle. Le
        # controle lit la ligne ENTIERE.
        texte = json.dumps(entree, ensure_ascii=False)
        for niveau in interdits:
            _exiger(
                niveau not in texte,
                f"{cible.name} : la ligne {exigence} porte le niveau {niveau!r} de "
                "la couche 3. Celle-la se calcule sur des OBSERVATIONS ; l ecrire "
                "ici ferait lire un potentiel comme une couverture reelle.",
            )

        if schema == 1:
            etat = str(entree.get("etat"))
            _exiger(
                etat in ETATS_V0,
                f"{cible.name} : etat {etat!r} hors du domaine de v0 "
                f"({', '.join(ETATS_V0)}) pour {exigence}",
            )
            statut: str = "candidate"
            couverture: str | None = None
            manque = ""
        else:
            statut = str(entree.get("statut"))
            _exiger(
                statut in STATUTS,
                f"{cible.name} : statut {statut!r} hors du domaine declare "
                f"({', '.join(STATUTS)}) pour {exigence}. 🔴 Aucune valeur ne "
                "signifie « valide juridiquement » : tant qu aucun juriste ne s est "
                "prononce, le vocabulaire ne doit pas offrir le mot.",
            )
            couverture = str(entree.get("couverture_du_besoin"))
            _exiger(
                couverture in COUVERTURES,
                f"{cible.name} : couverture {couverture!r} hors du domaine ferme "
                f"({', '.join(COUVERTURES)}) pour {exigence}",
            )
            manque = str(entree.get("ce_qui_manque") or "").strip()
            _exiger(
                bool(manque),
                f"{cible.name} : {exigence} declare {couverture!r} sans nommer ce "
                "qui manque. Une couverture dont on ne dit pas ce qui reste a la "
                "charge du client se lit comme une couverture totale.",
            )

        candidates = tuple(str(x) for x in (entree.get("capacites_candidates") or []))
        for capacite in candidates:
            _exiger(
                capacite in toutes,
                f"{cible.name} : {exigence} cite la capacite {capacite!r}, "
                "inconnue du registre canonique",
            )
            _exiger(
                capacite in comptabilisees,
                f"{cible.name} : {exigence} cite la capacite {capacite!r}, "
                "DECLAREE mais SANS TEMOIN. Ce que le registre ne compte pas ne "
                "peut rien porter -- c est exactement la tentation sur l article "
                "72(2), dont le troisieme verbe est « analyser ».",
            )

        if schema == 2:
            if couverture in COUVERTURES_CONTRIBUTIVES:
                _exiger(
                    bool(candidates),
                    f"{cible.name} : {exigence} declare {couverture!r} sans citer "
                    "aucune capacite. Une couverture sans appui est une "
                    "affirmation.",
                )
            else:
                _exiger(
                    not candidates,
                    f"{cible.name} : {exigence} declare {couverture!r} et cite "
                    f"pourtant {len(candidates)} capacite(s). Un appui sans "
                    "conclusion laisse croire a une couverture.",
                )

        lignes.append(
            Ligne(
                exigence=exigence,
                statut=statut,
                couverture_du_besoin=couverture,
                capacites_candidates=candidates,
                ce_qui_manque=manque,
                limites=tuple(str(x) for x in (entree.get("limites") or [])),
            )
        )

    _exiger(bool(lignes), f"{cible.name} ne porte aucune ligne")
    doublons = sorted({x for x in vues if vues.count(x) > 1})
    _exiger(
        not doublons,
        f"{cible.name} : exigences en double -- {doublons}. Une exigence "
        "rapprochee deux fois gonflerait tout effectif au-dessus.",
    )
    # 🔴 L exhaustivite n est exigee que d une version ACTIVE. Une version
    # SUPERSEDE est un etat anterieur : elle couvrait le referentiel de SON
    # epoque, et le lui reprocher serait reprocher au passe d etre passe.
    manquantes = sorted(connues - set(vues))
    if statut_de_version == "active":
        _exiger(
            not manquantes,
            f"{cible.name} ne couvre pas toutes les exigences extraites -- "
            f"{manquantes}. Une exigence absente du rapprochement disparaitrait "
            "du denominateur.",
        )
    else:
        _exiger(
            bool(brut.get("pourquoi_supersede")),
            f"{cible.name} se declare `supersede` sans dire POURQUOI. Un "
            "artefact ecarte sans raison se lit comme un oubli.",
        )

    return Rapprochement(
        corpus_id=str(brut["corpus_id"]),
        corpus_version=str(brut["corpus_version"]),
        version=str(brut.get("correspondances_version") or ""),
        schema_version=schema,
        lignes=tuple(lignes),
        statut_de_version=statut_de_version,
        referentiel_vise=dict(brut.get("referentiel_vise") or {}),
    )
