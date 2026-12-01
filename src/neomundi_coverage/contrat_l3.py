"""Le contrat de la couche 3, **lu** et jamais retape.

## 🔴 Pourquoi ce module existe

La couche 4 a besoin du **domaine ferme des niveaux de contribution
documentaire** pour agreger. Il existe deja, ferme deux fois dans
`neomundi-evidence-dossiers` : par le module de correspondances et par le
schema du dossier.

Il y avait trois facons de l obtenir ici, et deux sont mauvaises :

1. **le retaper** -- cinq chaines de caracteres, trente secondes. C est le
   defaut `EVPACK-028`, mot pour mot : un module qui AFFIRME son independance
   en prose tout en portant en dur le vocabulaire d un seul texte. La derive
   serait silencieuse, et elle se lirait comme un accord ;
2. **importer `neomundi_dossiers`** -- correct sur le principe, impossible en
   pratique : le depot source est PRIVE et l organisation ne porte aucun
   secret inter-depots (verifie le 2026-12-01). Une CI qui ne peut pas
   installer sa dependance ne l eprouve pas ;
3. 🟢 **lire l artefact du contrat**, copie a l octet sous `contrat-l3/` avec
   son empreinte et son commit source declares. C est ce que fait ce module.

La troisieme n est pas un pis-aller : le **schema** est le contrat, plus que la
constante Python qui le double. Le dossier est valide contre lui, et c est donc
lui qui decide ce qu un niveau peut valoir.

## 🔴 Ce que ce module garantit, et ce qu il ne peut pas garantir

| | |
|---|---|
| 🟢 garanti | la copie est **intacte** -- sha256 recalcule, compare a celui
  que `PROVENANCE.json` declare |
| 🟢 garanti | le domaine est **lu** a l emplacement que la provenance nomme, et pas ailleurs |
| 🔴 **non garanti** | que la source n a pas change depuis `af5a6330`. Aucune
  CI ne peut le savoir d ici : la reconciliation est humaine, et la limite est
  **ecrite** dans `PROVENANCE.json` |

Un controle qui pretendrait la seconde propriete serait un garde-fou qui crie
a tort -- et un garde-fou qui crie a tort finit desarme.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

#: Racine des artefacts copies. Remontee depuis `src/neomundi_coverage/`.
RACINE_CONTRAT: Path = Path(__file__).resolve().parents[2] / "contrat-l3"

#: Le seul niveau qui ne doit JAMAIS apparaitre dans le domaine. Il n est pas
#: ecrit ici comme une valeur attendue mais comme un **interdit** : le domaine
#: lui-meme est lu, celui-la est refuse.
NIVEAU_INTERDIT: str = "compliant"


class ContratRefuse(Exception):
    """La copie du contrat est absente, alteree, ou ne porte pas ce qu elle annonce.

    Un REFUS n est pas une erreur technique : c est la decision d un composant
    qui ne fabrique pas la donnee qui manque. Le nom le dit, et un suffixe
    `Error` plat la perdrait.
    """


@dataclass(frozen=True)
class ContratL3:
    """Ce que la couche 3 nous donne, et d ou cela vient."""

    #: Le domaine FERME des niveaux, dans l ordre du schema.
    niveaux: tuple[str, ...]
    #: Le commit de `neomundi-evidence-dossiers` dont la copie est issue.
    commit_source: str
    #: L empreinte declaree ET verifiee de l artefact de schema.
    empreinte_schema: str
    #: Le schema du dossier, charge. L objet numerique de reference (D-10).
    schema_dossier: dict[str, Any]

    def refuse_niveau_inconnu(self, niveau: str) -> None:
        """Lever si un niveau sort du domaine ferme.

        🔴 La pression pour ajouter un sixieme niveau sera reelle, et elle
        viendra du commercial. Elle devra passer par le schema de la couche 3,
        pas par ce depot.
        """
        if niveau not in self.niveaux:
            msg = (
                f"niveau {niveau!r} hors du domaine ferme lu dans le contrat L3 "
                f"({', '.join(self.niveaux)})"
            )
            raise ContratRefuse(msg)


def _empreinte(octets: bytes) -> str:
    return hashlib.sha256(octets).hexdigest()


def _lire_chemin(objet: Any, chemin: list[str], ou: str) -> Any:
    """Descendre un chemin declare, et nommer exactement ou cela casse."""
    courant = objet
    for i, cle in enumerate(chemin):
        if not isinstance(courant, dict) or cle not in courant:
            parcouru = "/".join(chemin[:i]) or "(racine)"
            msg = (
                f"{ou} : le chemin declare {'/'.join(chemin)!r} ne resout pas -- "
                f"{cle!r} absent sous {parcouru}"
            )
            raise ContratRefuse(msg)
        courant = courant[cle]
    return courant


def charger(racine: Path | None = None) -> ContratL3:
    """Charger le contrat L3 depuis sa copie, en verifiant qu elle est intacte.

    🔴 L ordre des controles compte. L empreinte est verifiee **avant** que le
    contenu ne soit interprete : interpreter d abord, ce serait faire confiance
    a des octets dont on n a pas encore etabli qu ils sont les bons.
    """
    racine = racine or RACINE_CONTRAT
    fiche = racine / "PROVENANCE.json"
    if not fiche.is_file():
        msg = f"provenance du contrat L3 absente : {fiche}"
        raise ContratRefuse(msg)

    provenance = json.loads(fiche.read_text(encoding="utf-8"))
    artefacts = provenance.get("artefacts") or []
    if not artefacts:
        msg = f"{fiche} ne declare aucun artefact"
        raise ContratRefuse(msg)

    # Un seul artefact aujourd hui : le schema du dossier. La boucle est la
    # pour que l ajout d un second (un contrat RGC, par exemple) n ait pas a
    # reecrire ce chemin.
    artefact = artefacts[0]
    cible = racine / str(artefact["chemin"])
    if not cible.is_file():
        msg = f"artefact du contrat L3 absent : {cible}"
        raise ContratRefuse(msg)

    octets = cible.read_bytes()
    attendue = str(artefact["sha256"])
    obtenue = _empreinte(octets)
    if obtenue != attendue:
        msg = (
            f"{cible.name} ne porte pas l empreinte declaree -- "
            f"attendue {attendue}, obtenue {obtenue}. "
            "La copie a ete alteree, ou la provenance n a pas suivi."
        )
        raise ContratRefuse(msg)

    declares = int(artefact.get("octets", len(octets)))
    if declares != len(octets):
        msg = (
            f"{cible.name} pese {len(octets)} octets, la provenance en declare "
            f"{declares}"
        )
        raise ContratRefuse(msg)

    schema = json.loads(octets.decode("utf-8"))
    chemin = [str(c) for c in artefact["chemin_du_domaine_ferme"]]
    domaine = _lire_chemin(schema, chemin, ou=cible.name)

    if not isinstance(domaine, list) or not domaine:
        msg = f"{cible.name} : le domaine ferme lu n est pas une liste non vide"
        raise ContratRefuse(msg)
    niveaux = tuple(str(n) for n in domaine)

    # 🔴 Le seul controle de CONTENU, et il porte sur un interdit, pas sur une
    # valeur attendue. Verifier que les cinq niveaux connus sont la reviendrait
    # a les retaper -- exactement ce que ce module existe pour eviter.
    if NIVEAU_INTERDIT in niveaux:
        msg = (
            f"le contrat L3 porte un niveau {NIVEAU_INTERDIT!r} : un niveau decrit "
            "NOTRE contribution de preuve, jamais l etat de conformite d un tiers"
        )
        raise ContratRefuse(msg)

    return ContratL3(
        niveaux=niveaux,
        commit_source=str(provenance["source"]["commit"]),
        empreinte_schema=obtenue,
        schema_dossier=schema,
    )
