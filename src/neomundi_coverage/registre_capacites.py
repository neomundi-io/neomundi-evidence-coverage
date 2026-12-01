"""Le registre canonique des capacites, CONSOMME -- et jamais redefini ici.

## 🔴 La correction d architecture que ce module incarne

La premiere version de ce lot portait le registre des capacites **dans ce
depot**, avec son chargeur et ses temoins. C etait un defaut, et pas un detail
de rangement : un futur produit ISO, un agent DevRel ou un calculateur
commercial auraient du installer **le moteur de couverture EU AI Act** pour
savoir ce que NeoMundi sait faire. **La dependance allait a l envers.**

Le registre est donc devenu un **actif transversal** dans son propre depot,
`neomundi-io/neomundi-capability-registry`, sans aucune dependance
d execution. Ce module le **consomme**.

| ou vit quoi | |
|---|---|
| la liste des capacites, les temoins, la **porte** | le depot du registre |
| la resolution de CHAQUE temoin | la CI **du depot du registre**, une fois |
| la verification que notre copie est intacte | **ici** |

🔴 **Ce module ne re-resout AUCUN temoin, et c est deliberé.** La porte est
tenue une fois, a la source. La re-tenir ici obligerait a recopier les index de
temoins de dix composants dans un moteur de couverture reglementaire -- ce qui
serait exactement la duplication que la separation vient de defaire.

⚠ Ce qu il verifie donc : que la copie est **l octet pour l octet** celle du
commit declare. Ce qu il ne verifie pas : que ce commit soit encore la tete du
depot du registre. La reconciliation est humaine, et la limite est **ecrite**
dans `PROVENANCE.json`.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

#: Racine de la copie du registre canonique.
RACINE: Path = Path(__file__).resolve().parents[2] / "registre-capacites"


class RegistreRefuse(Exception):
    """La copie du registre est absente, alteree, ou ne porte pas ce qu elle annonce."""


@dataclass(frozen=True)
class RegistreConsomme:
    """Ce que le registre canonique nous donne, et d ou cela vient."""

    registre_version: str
    commit_source: str
    empreinte: str
    #: Les identifiants des capacites COMPTABILISEES par le registre, c est-a-dire
    #: celles dont au moins un temoin resout a la source.
    comptabilisees: frozenset[str]
    #: Les identifiants DECLARES et NON comptabilises -- les absences inscrites
    #: pour se voir. 🔴 Elles ne peuvent porter aucune correspondance.
    sans_temoin: frozenset[str]

    @property
    def toutes(self) -> frozenset[str]:
        return self.comptabilisees | self.sans_temoin


def _exiger(condition: bool, message: str) -> None:
    if not condition:
        raise RegistreRefuse(message)


def charger(racine: Path | None = None) -> RegistreConsomme:
    """Charger la copie du registre canonique, apres avoir etabli qu elle est intacte.

    🔴 L ordre des controles compte. L empreinte est verifiee **avant** que le
    contenu ne soit interprete : interpreter d abord, ce serait faire confiance
    a des octets dont on n a pas encore etabli qu ils sont les bons.
    """
    racine = racine or RACINE
    fiche = racine / "PROVENANCE.json"
    _exiger(fiche.is_file(), f"provenance du registre canonique absente : {fiche}")
    provenance = json.loads(fiche.read_text(encoding="utf-8"))

    cible = racine / str(provenance["artefact"]["fichier"])
    _exiger(cible.is_file(), f"copie du registre canonique absente : {cible}")

    octets = cible.read_bytes()
    attendue = str(provenance["artefact"]["sha256"])
    obtenue = hashlib.sha256(octets).hexdigest()
    _exiger(
        obtenue == attendue,
        f"{cible.name} ne porte pas l empreinte declaree -- attendue {attendue}, "
        f"obtenue {obtenue}. La copie a ete alteree, ou la provenance n a pas "
        "suivi.",
    )
    declares = int(provenance["artefact"]["octets"])
    _exiger(
        declares == len(octets),
        f"{cible.name} pese {len(octets)} octets, la provenance en declare "
        f"{declares}",
    )

    brut: dict[str, Any] = json.loads(octets.decode("utf-8"))
    entrees = list(brut.get("capacites") or [])
    _exiger(bool(entrees), f"{cible.name} ne porte aucune capacite")

    comptabilisees: set[str] = set()
    sans_temoin: set[str] = set()
    for entree in entrees:
        identifiant = str(entree.get("id") or "")
        _exiger(bool(identifiant), f"{cible.name} : une capacite sans identifiant")
        # 🔴 La REGLE de comptabilisation est celle du registre, pas la notre :
        # une capacite est comptee si et seulement si elle porte au moins un
        # temoin. La redefinir ici ferait diverger les deux lectures.
        (comptabilisees if entree.get("temoins") else sans_temoin).add(identifiant)

    _exiger(
        bool(comptabilisees),
        f"{cible.name} ne porte aucune capacite comptabilisee -- un registre "
        "vide passerait tous les controles en ne mesurant rien",
    )

    return RegistreConsomme(
        registre_version=str(brut.get("registre_version") or ""),
        commit_source=str(provenance["source"]["commit"]),
        empreinte=obtenue,
        comptabilisees=frozenset(comptabilisees),
        sans_temoin=frozenset(sans_temoin),
    )
