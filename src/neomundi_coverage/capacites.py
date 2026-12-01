"""Le registre des capacites NeoMundi, et la porte du lot `C02`.

## 🔴 La porte, et pourquoi elle est dans le code

Le plan directeur l ecrit : **aucune capacite comptabilisee sans temoin
tracable**. Une porte declarative ne tient pas -- elle se contourne par une
ligne de prose. Celle-ci est donc tenue ici :

1. chaque temoin est **resolu** contre les artefacts copies sous `temoins/` ;
2. un temoin qui ne resout pas fait **refuser le chargement**, en le nommant ;
3. une capacite **sans aucun temoin** est chargee, **listee**, et **non
   comptabilisee**.

⚠ Le point 3 n est pas une tolerance : c est la raison d etre du registre. Une
capacite inexistante qu on n ecrit pas disparait du raisonnement, et l absence
cesse de se voir. `CAP-SERIE-TEMPORELLE-PAR-PERIODE` et
`CAP-ANALYSE-DES-DONNEES-DE-SURVEILLANCE` sont inscrites **pour** se voir.

## Ce qu un temoin etablit, et ce qu il n etablit pas

Chaque temoin porte les deux, et le chargeur l **exige**. La discipline vient
des adaptateurs de la couche 3, et la raison est la meme : un temoin etablit
toujours moins que ce qu on aimerait lui faire dire.

| type de temoin | etablit | n etablit jamais |
|---|---|---|
| `contrat_servi` | la surface existe au contrat **servi** | qu une observation la renseigne |
| `cas_de_conformite` | un comportement est specifie | que le paquet **distribue** le passe |
| `test` | une propriete est **nommee, surveillee** | que le test soit **vert** |

🔴 Il n existe PAS de type `document`. Un document qui affirme une capacite
n est pas un temoin de cette capacite -- c est exactement ce qu `EVPACK-028` a
fait payer : un module qui affirmait son independance dans sa propre
documentation, et qui ne l avait pas.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

#: Racine des temoins copies.
RACINE_TEMOINS: Path = Path(__file__).resolve().parents[2] / "temoins"

#: 🔴 Domaine FERME des types de temoin. Pas de `document`.
TYPES_DE_TEMOIN: tuple[str, ...] = (
    "contrat_servi",
    "cas_de_conformite",
    "test",
)

#: Domaine FERME de la maturite d une capacite.
STATUTS: tuple[str, ...] = ("operationnel", "experimental", "non_deploye")

#: Domaine FERME de la disponibilite reelle.
#:
#: ⚠ `non_verifiable_ici` n est pas un aveu d ignorance : c est un etat. Il dit
#: qu aucun temoin de CE depot n etablit la disponibilite, et il empeche de
#: lire `publie` la ou rien ne le demontre.
DISPONIBILITES: tuple[str, ...] = (
    "servi",
    "publie",
    "local_seulement",
    "non_verifiable_ici",
)


class RegistreRefuse(Exception):
    """Le registre est absent, incoherent, ou porte un temoin qui ne resout pas."""


@dataclass(frozen=True)
class Temoin:
    """Un temoin resolu, avec ce qu il etablit et ce qu il n etablit pas."""

    type: str
    reference: str
    etablit: str
    n_etablit_pas: str


@dataclass(frozen=True)
class Capacite:
    """Une capacite technique, et les temoins qui la tiennent."""

    identifiant: str
    libelle: str
    couche: int
    composant: str
    statut: str
    disponibilite: str
    temoins: tuple[Temoin, ...]
    limites: tuple[str, ...]
    brut: dict[str, Any] = field(repr=False, default_factory=dict)

    @property
    def comptabilisee(self) -> bool:
        """🔴 La porte du lot, en une ligne : pas de temoin, pas de comptage."""
        return bool(self.temoins)


@dataclass(frozen=True)
class Registre:
    """Le registre charge, separe en ce qui compte et ce qui ne compte pas."""

    registre_version: str
    comptabilisees: tuple[Capacite, ...]
    sans_temoin: tuple[Capacite, ...]
    provenance_des_temoins: dict[str, Any]

    @property
    def total_declare(self) -> int:
        return len(self.comptabilisees) + len(self.sans_temoin)

    def par_couche(self, couche: int) -> tuple[Capacite, ...]:
        return tuple(c for c in self.comptabilisees if c.couche == couche)

    def capacite(self, identifiant: str) -> Capacite:
        for entree in (*self.comptabilisees, *self.sans_temoin):
            if entree.identifiant == identifiant:
                return entree
        msg = f"capacite {identifiant!r} absente du registre"
        raise RegistreRefuse(msg)


def _exiger(condition: bool, message: str) -> None:
    if not condition:
        raise RegistreRefuse(message)


def _pointeur(document: Any, pointeur: str) -> Any:
    """Resoudre un pointeur JSON, ou rendre `None`.

    ⚠ L echappement RFC 6901 est applique : `~1` pour `/` et `~0` pour `~`.
    Sans lui, un pointeur vers une cle contenant une barre oblique ne
    resoudrait jamais, et l absence se lirait comme une faute du registre.
    """
    courant = document
    for segment in pointeur.lstrip("/").split("/"):
        cle = segment.replace("~1", "/").replace("~0", "~")
        if not isinstance(courant, dict) or cle not in courant:
            return None
        courant = courant[cle]
    return courant


class _Resolveur:
    """Charge les temoins copies, une fois, et resout une reference."""

    def __init__(self, racine: Path) -> None:
        fiche = racine / "PROVENANCE.json"
        _exiger(fiche.is_file(), f"provenance des temoins absente : {fiche}")
        self.provenance: dict[str, Any] = json.loads(
            fiche.read_text(encoding="utf-8")
        )

        # 🔴 Les empreintes declarees sont verifiees AVANT toute resolution.
        # Resoudre d abord, ce serait faire confiance a des octets dont on n a
        # pas encore etabli qu ils sont les bons.
        self._documents: dict[str, Any] = {}
        for source in self.provenance.get("sources") or []:
            for artefact in source.get("artefacts") or []:
                nom = str(artefact["fichier"])
                cible = racine / nom
                _exiger(cible.is_file(), f"temoin absent : {cible}")
                octets = cible.read_bytes()
                import hashlib

                obtenue = hashlib.sha256(octets).hexdigest()
                _exiger(
                    obtenue == str(artefact["sha256"]),
                    f"{nom} ne porte pas l empreinte declaree -- attendue "
                    f"{artefact['sha256']}, obtenue {obtenue}",
                )
                _exiger(
                    len(octets) == int(artefact["octets"]),
                    f"{nom} pese {len(octets)} octets, la provenance en declare "
                    f"{artefact['octets']}",
                )
                self._documents[nom] = json.loads(octets.decode("utf-8"))

        index = self._documents.get("conformance-index.json") or {}
        self._cas = {str(c["id"]) for c in index.get("cas") or []}
        tests = self._documents.get("tests-dossiers-index.json") or {}
        self._tests = {
            (str(c["fichier"]), str(c["nom"])) for c in tests.get("cas") or []
        }

    def resoudre(self, capacite: str, temoin: dict[str, Any]) -> Temoin:
        """Resoudre un temoin, ou refuser en nommant ce qui manque."""
        genre = str(temoin.get("type"))
        _exiger(
            genre in TYPES_DE_TEMOIN,
            f"{capacite} : type de temoin {genre!r} hors du domaine ferme "
            f"({', '.join(TYPES_DE_TEMOIN)}). 🔴 Il n existe PAS de type "
            "`document` : un document qui affirme une capacite n en est pas le "
            "temoin.",
        )
        for champ in ("etablit", "n_etablit_pas"):
            _exiger(
                bool(str(temoin.get(champ) or "").strip()),
                f"{capacite} : temoin {genre} sans {champ!r}. Un temoin qui ne "
                "dit pas ce qu il n etablit pas sera surlu.",
            )

        if genre == "contrat_servi":
            fichier = str(temoin.get("fichier"))
            pointeur = str(temoin.get("pointeur"))
            document = self._documents.get(fichier)
            _exiger(
                document is not None,
                f"{capacite} : le temoin cite {fichier!r}, qui n est pas un "
                "temoin collecte",
            )
            _exiger(
                _pointeur(document, pointeur) is not None,
                f"{capacite} : le pointeur {pointeur!r} ne resout pas dans "
                f"{fichier}. Le contrat servi a change, ou le registre pointe a "
                "cote -- dans les deux cas la capacite n est plus temoignee.",
            )
            return Temoin(genre, f"{fichier}#{pointeur}", str(temoin["etablit"]),
                          str(temoin["n_etablit_pas"]))

        if genre == "cas_de_conformite":
            identifiant = str(temoin.get("id"))
            _exiger(
                identifiant in self._cas,
                f"{capacite} : le cas de conformite {identifiant!r} est absent de "
                f"l index ({len(self._cas)} cas collectes)",
            )
            return Temoin(genre, identifiant, str(temoin["etablit"]),
                          str(temoin["n_etablit_pas"]))

        fichier = str(temoin.get("fichier"))
        nom = str(temoin.get("nom"))
        _exiger(
            (fichier, nom) in self._tests,
            f"{capacite} : le test {fichier}::{nom} est absent de l index "
            f"({len(self._tests)} cas collectes). Il a ete renomme ou supprime, "
            "et la capacite n est plus surveillee par lui.",
        )
        return Temoin(genre, f"{fichier}::{nom}", str(temoin["etablit"]),
                      str(temoin["n_etablit_pas"]))


def charger(racine: Path, temoins: Path | None = None) -> Registre:
    """Charger le registre, en resolvant TOUS les temoins.

    🔴 Le chargement refuse si un seul temoin ne resout pas. Il ne les ignore
    pas silencieusement : un registre qui laisserait tomber un temoin casse
    compterait la capacite comme temoignee alors qu elle ne l est plus.
    """
    cible = racine / "capacites.json"
    _exiger(cible.is_file(), f"registre de capacites absent : {cible}")
    brut = json.loads(cible.read_text(encoding="utf-8"))

    resolveur = _Resolveur(temoins or RACINE_TEMOINS)
    entrees = list(brut.get("capacites") or [])
    _exiger(bool(entrees), f"{cible.name} ne porte aucune capacite")

    identifiants: list[str] = []
    comptabilisees: list[Capacite] = []
    sans_temoin: list[Capacite] = []

    for entree in entrees:
        identifiant = str(entree.get("id") or "")
        _exiger(bool(identifiant), f"{cible.name} : une capacite sans identifiant")
        identifiants.append(identifiant)

        statut = str(entree.get("statut"))
        _exiger(
            statut in STATUTS,
            f"{identifiant} : statut {statut!r} hors du domaine ferme "
            f"({', '.join(STATUTS)})",
        )
        disponibilite = str(entree.get("disponibilite"))
        _exiger(
            disponibilite in DISPONIBILITES,
            f"{identifiant} : disponibilite {disponibilite!r} hors du domaine "
            f"ferme ({', '.join(DISPONIBILITES)})",
        )
        couche = entree.get("couche")
        _exiger(
            isinstance(couche, int) and 1 <= couche <= 3,
            f"{identifiant} : couche {couche!r} hors de 1..3 -- ce registre "
            "decrit les couches 1 a 3, et la couche 4 ne se decrit pas "
            "elle-meme comme une capacite mesuree",
        )

        resolus = tuple(
            resolveur.resoudre(identifiant, temoin)
            for temoin in (entree.get("temoins") or [])
        )

        # 🔴 Une capacite `non_deploye` qui porterait un temoin serait une
        # contradiction : le temoin etablirait l existence de ce que le statut
        # declare absent.
        if statut == "non_deploye":
            _exiger(
                not resolus,
                f"{identifiant} : declaree `non_deploye` mais porte "
                f"{len(resolus)} temoin(s). Le statut et les temoins se "
                "contredisent.",
            )
        else:
            _exiger(
                bool(resolus),
                f"{identifiant} : declaree {statut!r} sans aucun temoin. Un "
                "statut sans temoin est une affirmation, et la porte du lot "
                "C02 l interdit -- declarer `non_deploye` est la conduite "
                "juste quand rien ne la temoigne.",
            )

        capacite = Capacite(
            identifiant=identifiant,
            libelle=str(entree.get("libelle") or ""),
            couche=int(couche),
            composant=str(entree.get("composant") or ""),
            statut=statut,
            disponibilite=disponibilite,
            temoins=resolus,
            limites=tuple(str(x) for x in (entree.get("limites") or [])),
            brut=entree,
        )
        (comptabilisees if capacite.comptabilisee else sans_temoin).append(capacite)

    doublons = sorted({i for i in identifiants if identifiants.count(i) > 1})
    _exiger(
        not doublons,
        f"{cible.name} : identifiants de capacite en double -- {doublons}. Une "
        "capacite comptee deux fois gonflerait le registre.",
    )

    return Registre(
        registre_version=str(brut.get("registre_version") or ""),
        comptabilisees=tuple(comptabilisees),
        sans_temoin=tuple(sans_temoin),
        provenance_des_temoins=resolveur.provenance,
    )
