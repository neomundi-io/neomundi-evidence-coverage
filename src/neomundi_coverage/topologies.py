"""La matrice des topologies, CONSOMMEE -- et jamais redefinie ici.

## 🔴 Ce que ce module est, et ce qu il refuse d etre

La matrice des topologies est un **actif transversal** qui vit dans
`neomundi-io/neomundi-capability-registry`, sans aucune dependance
d execution. Ce module la **consomme**.

| ou vit quoi | |
|---|---|
| les topologies, leurs etats, leurs preuves | le depot de la matrice |
| la resolution de CHAQUE phase | la CI **du depot de la matrice**, une fois |
| les **domaines fermes** | le **schema copie**, lu -- jamais retape ici |
| la verification que notre copie est intacte | **ici** |

🔴 **Ce module ne re-resout AUCUNE phase, et c est deliberé.** La porte est
tenue une fois, a la source. La re-tenir ici obligerait a recopier les releves
d execution de dix integrations dans un moteur de couverture reglementaire --
soit exactement le `REFUS-SECOND-CATALOGUE` du contrat de raccord.

## 🔴 Pourquoi les domaines sont LUS du schema

Il y avait trois facons d obtenir le domaine ferme des etats, et deux sont
mauvaises :

1. **le retaper** -- quatre chaines, dix secondes. C est `EVPACK-028` mot pour
   mot, et le contrat L3 a deja paye cette lecon dans ce meme depot ;
2. **importer `neomundi_capacites`** -- correct sur le principe, impossible en
   pratique : le depot source est PRIVE et l organisation ne porte aucun secret
   inter-depots. Une CI qui ne peut pas installer sa dependance ne l eprouve pas ;
3. 🟢 **lire le schema copie**, avec son empreinte et son commit source
   declares. C est ce que fait ce module.

⚠ Et un test le verrouille : aucun module de ce depot ne doit **rejouer** un
etat de topologie comme un litteral evalue.

## ⚠ Ce que ce module garantit, et ce qu il ne peut pas garantir

| | |
|---|---|
| 🟢 garanti | les trois copies sont **intactes** -- sha256 recalcule d abord |
| 🟢 garanti | les domaines sont **lus** la ou la provenance les nomme |
| 🔴 **non garanti** | que la source n a pas bouge depuis le commit declare |
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

#: Racine de la copie de la matrice.
RACINE: Path = Path(__file__).resolve().parents[2] / "matrice-topologies"

#: 🔴 Le seul etat qui ne doit JAMAIS etre atteignable, et il n est pas ecrit
#: ici comme une valeur attendue mais comme un **interdit**.
#:
#: 🔴 CE N EST PLUS UN INTERDIT depuis le 2026-12-03. `EVPACK-040` gelait
#: l EMISSION du contrat RGC, pas les contrats DEJA emis : les observations du
#: 2026-11-26 rendent toujours HTTP 200 sur la route publique de verification,
#: celles du 2026-12-01 rendent 404. Une topologie a ete qualifiee, et la
#: matrice -- qui en est l autorite -- le declare.
#:
#: ⚠ Le nom est conserve a dessein : il reste la facette que ce chargeur EXIGE
#: dans le schema copie, et c est elle qui distingue une relecture
#: authentifiee d une verification par un TIERS. Ce que ce depot n a pas le
#: droit de faire, c est de la redefinir : la matrice decide.
FACETTE_DE_VERIFICATION_AUTONOME: str = "verification_autonome"

#: ⚠ Conserve pour les appelants : le nom precedent disait un interdit, et
#: l interdit est leve. Un alias plutot qu un renommage de tous les appels,
#: parce qu un perimetre de correction plus large que le defaut est une
#: seconde erreur.
FACETTE_GELEE: str = FACETTE_DE_VERIFICATION_AUTONOME


class MatriceRefusee(Exception):
    """La copie de la matrice est absente, alteree, ou ne porte pas ce qu elle annonce."""


@dataclass(frozen=True)
class Domaines:
    """Les domaines fermes, LUS du schema copie."""

    etats: tuple[str, ...]
    niveaux_de_preuve: tuple[str, ...]
    roles: tuple[str, ...]
    etats_de_preuve: tuple[str, ...]
    facettes_de_preuve: tuple[str, ...]


@dataclass(frozen=True)
class Topologie:
    """Une topologie, telle que la matrice la declare. Rien n est recalcule."""

    identifiant: str
    libelle: str
    integration: str
    etat: str
    niveau_de_preuve: str
    perimetre: str
    role: str
    capacites: frozenset[str]
    preuves: dict[str, str]
    #: 🔴 Le nombre de phases SOUMISES citees par le temoin. Il n est pas
    #: re-resolu ici : il est COMPTE dans la matrice, qui l a deja resolu.
    phases_citees: tuple[str, ...]
    temoin: str | None
    limites: tuple[str, ...]
    extensions: tuple[dict[str, Any], ...]
    brut: dict[str, Any] = field(repr=False, default_factory=dict)


@dataclass(frozen=True)
class MatriceConsommee:
    """Ce que la matrice nous donne, et d ou cela vient."""

    matrice_version: str
    commit_source: str
    empreintes: dict[str, str]
    domaines: Domaines
    topologies: tuple[Topologie, ...]
    integrations: dict[str, dict[str, Any]]
    #: Le contrat de raccord, lu tel quel. Ses refus sont EPROUVES par le
    #: corpus de conformite, jamais retapes.
    raccord: dict[str, Any]
    limites: tuple[str, ...]

    def topologie(self, identifiant: str) -> Topologie:
        for entree in self.topologies:
            if entree.identifiant == identifiant:
                return entree
        connues = ", ".join(sorted(t.identifiant for t in self.topologies)[:4])
        msg = (
            f"topologie {identifiant!r} inconnue de la matrice "
            f"({len(self.topologies)} connues, dont {connues}...). 🔴 Une "
            "topologie inconnue n est pas une topologie sans couverture : c est "
            "une question sans objet, et les confondre rendrait un zero qui a "
            "l air d un resultat."
        )
        raise MatriceRefusee(msg)

    def par_integration(self, slug: str) -> tuple[Topologie, ...]:
        return tuple(t for t in self.topologies if t.integration == slug)

    def topologies_de(self, capacite: str) -> tuple[Topologie, ...]:
        """Les topologies qui CITENT cette capacite, tous roles confondus."""
        return tuple(t for t in self.topologies if capacite in t.capacites)

    @property
    def capacites_citees(self) -> frozenset[str]:
        return frozenset().union(*(t.capacites for t in self.topologies))


def _exiger(condition: bool, message: str) -> None:
    if not condition:
        raise MatriceRefusee(message)


def _empreinte(octets: bytes) -> str:
    return hashlib.sha256(octets).hexdigest()


def _chemin(objet: Any, chemin: list[str], ou: str) -> Any:
    """Descendre un chemin dans le schema, ou refuser en le nommant."""
    courant = objet
    for cle in chemin:
        _exiger(
            isinstance(courant, dict) and cle in courant,
            f"{ou} : le chemin {'/'.join(chemin)} ne resout pas dans le schema "
            f"copie -- bloque a {cle!r}. Le contrat de forme a change, et les "
            "domaines fermes ne se lisent plus la.",
        )
        courant = courant[cle]
    return courant


def _domaines(schema: dict[str, Any]) -> Domaines:
    """Lire les cinq domaines fermes dans le schema copie."""
    topologie = ["$defs", "topologie", "properties"]
    etats = _chemin(
        schema, [*topologie, "etat_de_qualification", "properties", "etat", "enum"], "etats"
    )
    niveaux = _chemin(
        schema,
        [*topologie, "etat_de_qualification", "properties", "niveau_de_preuve", "enum"],
        "niveaux_de_preuve",
    )
    roles = _chemin(
        schema, [*topologie, "references", "properties", "role", "enum"], "roles"
    )
    etats_de_preuve = _chemin(schema, ["$defs", "etat_de_preuve", "enum"], "etats_de_preuve")
    facettes = _chemin(schema, [*topologie, "preuves", "required"], "facettes_de_preuve")

    for intitule, valeurs in (
        ("etats", etats),
        ("niveaux_de_preuve", niveaux),
        ("roles", roles),
        ("etats_de_preuve", etats_de_preuve),
        ("facettes_de_preuve", facettes),
    ):
        _exiger(
            isinstance(valeurs, list) and bool(valeurs),
            f"le domaine {intitule} est vide dans le schema copie -- un domaine "
            "vide laisserait tout passer",
        )
    _exiger(
        FACETTE_GELEE in facettes,
        f"la facette {FACETTE_GELEE!r} a disparu du schema copie. 🔴 C est elle "
        "qui porte `EVPACK-040` : sans elle, rien ne distingue une relecture "
        "authentifiee d une verification par un tiers.",
    )
    return Domaines(
        etats=tuple(str(x) for x in etats),
        niveaux_de_preuve=tuple(str(x) for x in niveaux),
        roles=tuple(str(x) for x in roles),
        etats_de_preuve=tuple(str(x) for x in etats_de_preuve),
        facettes_de_preuve=tuple(str(x) for x in facettes),
    )


def charger(racine: Path | None = None) -> MatriceConsommee:
    """Charger la copie de la matrice, apres avoir etabli qu elle est intacte.

    🔴 L ordre des controles compte. Les empreintes sont verifiees **avant** que
    le contenu ne soit interprete : interpreter d abord, ce serait faire
    confiance a des octets dont on n a pas encore etabli qu ils sont les bons.
    """
    racine = racine or RACINE
    fiche_chemin = racine / "PROVENANCE.json"
    _exiger(fiche_chemin.is_file(), f"provenance de la matrice absente : {fiche_chemin}")
    provenance = json.loads(fiche_chemin.read_text(encoding="utf-8"))

    charges: dict[str, Any] = {}
    empreintes: dict[str, str] = {}
    for artefact in provenance.get("artefacts") or []:
        nom = str(artefact["fichier"])
        cible = racine / nom
        _exiger(cible.is_file(), f"copie absente : {cible}")
        octets = cible.read_bytes()
        obtenue = _empreinte(octets)
        attendue = str(artefact["sha256"])
        _exiger(
            obtenue == attendue,
            f"{nom} ne porte pas l empreinte declaree -- attendue {attendue}, "
            f"obtenue {obtenue}. La copie a ete alteree, ou la provenance n a pas "
            "suivi.",
        )
        declares = int(artefact["octets"])
        _exiger(
            declares == len(octets),
            f"{nom} pese {len(octets)} octets, la provenance en declare {declares}",
        )
        charges[nom] = json.loads(octets.decode("utf-8"))
        empreintes[nom] = obtenue

    for attendu in (
        "topologies.json",
        "neomundi.topologies-1.schema.json",
        "neomundi.topologies-raccord-1.contrat.json",
    ):
        _exiger(
            attendu in charges,
            f"{attendu} n est pas dans la provenance ({sorted(charges)}). 🔴 Les "
            "trois artefacts sont exiges : sans le schema les domaines seraient "
            "retapes, sans le contrat les refus ne seraient pas eprouves.",
        )

    domaines = _domaines(charges["neomundi.topologies-1.schema.json"])
    brut = charges["topologies.json"]

    integrations = {
        str(entree["slug"]): entree for entree in (brut.get("integrations") or [])
    }
    _exiger(
        bool(integrations),
        "la matrice copiee ne porte aucune integration -- une matrice vide "
        "passerait tous les controles en ne mesurant rien",
    )

    topologies: list[Topologie] = []
    for entree in brut.get("topologies") or []:
        identifiant = str(entree.get("id") or "")
        _exiger(bool(identifiant), "une topologie sans identifiant")
        qualification = entree.get("etat_de_qualification") or {}
        references = entree.get("references") or {}
        preuves_brutes = entree.get("preuves") or {}

        etat = str(qualification.get("etat"))
        _exiger(
            etat in domaines.etats,
            f"{identifiant} : etat {etat!r} hors du domaine LU dans le schema "
            f"({', '.join(domaines.etats)})",
        )
        niveau = str(qualification.get("niveau_de_preuve"))
        _exiger(
            niveau in domaines.niveaux_de_preuve,
            f"{identifiant} : niveau_de_preuve {niveau!r} hors du domaine LU "
            f"({', '.join(domaines.niveaux_de_preuve)})",
        )
        role = str(references.get("role"))
        _exiger(
            role in domaines.roles,
            f"{identifiant} : role {role!r} hors du domaine LU "
            f"({', '.join(domaines.roles)})",
        )
        preuves: dict[str, str] = {}
        for facette in domaines.facettes_de_preuve:
            valeur = str(preuves_brutes.get(facette))
            _exiger(
                valeur in domaines.etats_de_preuve,
                f"{identifiant} : facette {facette!r} = {valeur!r}, hors du "
                f"domaine LU ({', '.join(domaines.etats_de_preuve)})",
            )
            preuves[facette] = valeur

        temoin = references.get("temoin") or None
        topologies.append(
            Topologie(
                identifiant=identifiant,
                libelle=str(entree.get("libelle") or ""),
                integration=str(entree.get("integration") or ""),
                etat=etat,
                niveau_de_preuve=niveau,
                perimetre=str(qualification.get("perimetre") or ""),
                role=role,
                capacites=frozenset(str(c) for c in (references.get("capacites") or [])),
                preuves=preuves,
                phases_citees=tuple(str(p) for p in ((temoin or {}).get("phases") or [])),
                temoin=str(temoin["fichier"]) if temoin else None,
                limites=tuple(str(x) for x in (entree.get("limites") or [])),
                extensions=tuple(entree.get("extensions") or []),
                brut=entree,
            )
        )

    _exiger(
        bool(topologies),
        "la matrice copiee ne porte aucune topologie",
    )
    manquantes = sorted(set(integrations) - {t.integration for t in topologies})
    _exiger(
        not manquantes,
        f"integrations declarees sans topologie dans la copie : {manquantes}. "
        "Une lacune doit se voir.",
    )

    return MatriceConsommee(
        matrice_version=str(brut.get("matrice_version") or ""),
        commit_source=str(provenance["source"]["commit"]),
        empreintes=empreintes,
        domaines=domaines,
        topologies=tuple(topologies),
        integrations=integrations,
        raccord=charges["neomundi.topologies-raccord-1.contrat.json"],
        limites=tuple(str(x) for x in (brut.get("limites") or [])),
    )
