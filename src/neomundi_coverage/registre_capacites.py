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
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

#: Racine de la copie du registre canonique.
RACINE: Path = Path(__file__).resolve().parents[2] / "registre-capacites"

#: 🔴 A partir de cette version du schema du registre, chaque capacite declare
#: sa `voie_de_production`. En dessous, le dictionnaire des voies est VIDE et
#: `voies_declarees` vaut `False` -- jamais un silence qui ressemble a « aucune
#: voie ».
SCHEMA_DECLARANT_LA_VOIE: int = 2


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
    #: La version du schema du registre copie.
    schema_version: int = 1
    #: 🔴 La VOIE DE PRODUCTION de chaque capacite -- ce qui doit EXISTER pour
    #: que son temoin soit producible chez un client.
    #:
    #: ⚠ Vide quand le registre copie est anterieur au schema qui la declare. Et
    #: un consommateur qui lirait « absente » comme « aucune voie » conclurait
    #: qu aucune capacite n est producible : `voies_declarees` doit etre lu
    #: AVANT d interpreter ce dictionnaire.
    voies: dict[str, str] = field(default_factory=dict)

    @property
    def toutes(self) -> frozenset[str]:
        return self.comptabilisees | self.sans_temoin

    @property
    def voies_declarees(self) -> bool:
        """🔴 Ce registre declare-t-il les voies de production ?

        ⚠ A lire AVANT d interpreter une voie. Avant la consolidation du
        2026-12-02, la jointure devinait a la place de cette donnee, et son
        proxy sous-estimait ONZE exigences contributives sur quinze.
        """
        return self.schema_version >= SCHEMA_DECLARANT_LA_VOIE

    def voie(self, capacite: str) -> str:
        """La voie d une capacite, ou un refus qui NOMME ce qui manque."""
        if not self.voies_declarees:
            msg = (
                f"le registre copie est au schema {self.schema_version} et ne "
                f"declare AUCUNE voie de production. 🔴 Le lire comme si une "
                f"capacite n en avait pas conclurait qu elle n est pas "
                f"producible. Recopier une version >= {SCHEMA_DECLARANT_LA_VOIE}."
            )
            raise RegistreRefuse(msg)
        if capacite not in self.voies:
            msg = (
                f"capacite {capacite!r} absente du registre copie "
                f"({len(self.voies)} connues). Soit un renommage, soit une "
                "invention."
            )
            raise RegistreRefuse(msg)
        return self.voies[capacite]

    def par_voie(self, voie: str) -> frozenset[str]:
        return frozenset(c for c, v in self.voies.items() if v == voie)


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

    schema_version = int(brut.get("schema_version") or 1)
    comptabilisees: set[str] = set()
    sans_temoin: set[str] = set()
    voies: dict[str, str] = {}
    for entree in entrees:
        identifiant = str(entree.get("id") or "")
        _exiger(bool(identifiant), f"{cible.name} : une capacite sans identifiant")
        # 🔴 La REGLE de comptabilisation est celle du registre, pas la notre :
        # une capacite est comptee si et seulement si elle porte au moins un
        # temoin. La redefinir ici ferait diverger les deux lectures.
        (comptabilisees if entree.get("temoins") else sans_temoin).add(identifiant)

        # 🔴 La voie de production, LUE et jamais deduite. Le domaine et le
        # composant ne repondent pas : `govern-v3` porte trois voies, et deux
        # capacites du meme domaine `evaluateurs` en ont deux differentes.
        if schema_version >= SCHEMA_DECLARANT_LA_VOIE:
            voie = entree.get("voie_de_production")
            _exiger(
                isinstance(voie, str) and bool(voie),
                f"{identifiant} : le registre copie est au schema "
                f"{schema_version} et ne declare pas sa voie de production. Un "
                "consommateur devrait alors deviner, et c est exactement le "
                "defaut que ce champ est venu corriger.",
            )
            voies[identifiant] = str(voie)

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
        schema_version=schema_version,
        voies=voies,
    )
