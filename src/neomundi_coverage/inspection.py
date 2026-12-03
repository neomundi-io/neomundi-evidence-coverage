"""`E5` — le chemin d'INSPECTION, et le périmètre qui décide de tout.

## 🔴 Ce que l'audit a trouvé, et qui dicte toute la conception

`E5` devait remplacer des déclarations par des constats. L'audit des mécanismes
existants a établi **où** c'est possible, et le résultat est plus étroit que
prévu — et c'est lui qu'il faut respecter plutôt que contourner.

**20 relevés d'exécution** du registre canonique

- *établissent* : une intégration a été **exercée pour de vrai** contre la
  production, à une date, avec N observations **soumises et relues** et M
  phases **refusées avec leur raison** ;
- *périmètre* : 🔴 le **banc NeoMundi** — compte de service,
  `role: devrel-verify*`, `excluded_from` une analyse.

**Un dossier assemblé**

- *établit* : des observations **existent** — leur nombre, leur version de
  mesure, leur étendue, leur émission RGC ;
- *périmètre* : 🟢 **ce dossier-là**, et aucun autre.

### 🔴 Le périmètre décide, et c'est LU dans l'artefact

Les relevés **portent eux-mêmes** leur marqueur de périmètre :
`metadata_applied.role = devrel-verify*`, `excluded_from`, et un
`account.note` qui dit « service verification account ». Ce n'est donc pas une
prudence que ce module ajoute — c'est un fait que les artefacts déclarent.

**Conséquence, et elle est dure** : un constat du banc NeoMundi **ne peut pas**
faire monter une source d'un client au niveau `inspecte`. Il établit ce que
**nous** savons faire, jamais ce qui tourne **chez lui**. Le module le refuse
par construction, et le refus le dit.

### 🔴 Et une attribution qui n'existe pas

Mesuré sur les **248** observations d'un dossier réel : **aucune** ne porte de
champ `integration` — 0 sur 248. L'attribution existe dans nos relevés de
vérification, où nous la posons en métadonnée ; elle n'est **pas reprojetée**
dans le dossier.

⚠ **La source `connecteur` n'est donc PAS inspectable depuis un dossier.** Un
dossier prouve que des observations existent ; il ne dit pas **quelle
intégration** les a produites. Déduire l'une de l'autre serait exactement le
proxy supprimé le 2026-12-02.

## Les trois non-implications, et chacune est mesurée

**présente ⇒ active** — non. Un `dry_run` soumet **zéro** observation. Neuf
intégrations ont un relevé réel ; `crewai` n'en a **aucun**, et c'est un fait
sur *nous*, pas sur `crewai`.

**active ⇒ observante** — non. Un relevé peut soumettre et voir ses phases
**refusées** : 4 soumises et 4 refusées sur le même relevé n8n.

**observante ⇒ toutes ses capacités démontrées** — non. Le palier retient la
**plus démontrée** des topologies câblées, facette par facette : une
observation ne démontre ni une signature, ni une relecture.

## `EVPACK-004`, et où il mord exactement

Le schéma du dossier porte une clef `exhaustivite` à deux valeurs :
`declaree_par_la_route` et `non_etablie`. 🔴 La **projection** d'un dossier,
elle, ne la porte pas — mesuré sur le dossier réel.

⚠ **Un constat tiré d'une projection est donc un ÉCHANTILLON**, et ce module
**refuse** d'en tirer une affirmation de **période**. « Au moins 248
observations existent entre T1 et T2 » est permis ; « le périmètre est couvert
sur la période » ne l'est pas.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

from neomundi_coverage.diagnostic import Champ, Declaration, vers_situation
from neomundi_coverage.jointure import SOURCES, Situation

__all__ = [
    "ETENDUES",
    "PERIMETRES",
    "PERIMETRES_QUI_SURCLASSENT",
    "SUJET_DU_BANC",
    "VERDICTS",
    "Constat",
    "Fusion",
    "InspectionRefusee",
    "fusionner",
    "inspecter_dossier",
    "inspecter_releves",
]

#: 🔴 Fermé. Le périmètre d'un constat dit **de quoi** il parle, et c'est lui
#: qui décide s'il peut surclasser une déclaration de client.
PERIMETRES: tuple[str, ...] = (
    "banc_neomundi",
    "dossier_client",
    "campagne_client",
)

#: 🔴 Les seuls périmètres qui peuvent faire monter une source au niveau
#: `inspecte`. ⚠ `banc_neomundi` n'en fait PAS partie : il établit ce que
#: NeoMundi sait faire, jamais ce qui tourne chez un client. Les relevés le
#: déclarent eux-mêmes — `role: devrel-verify*`, `excluded_from`.
PERIMETRES_QUI_SURCLASSENT: tuple[str, ...] = (
    "dossier_client",
    "campagne_client",
)

#: Ce qu'un constat peut établir. Fermé, et aucune valeur ne dit « conforme ».
VERDICTS: tuple[str, ...] = (
    "absence_constatee",
    "exercee_en_blanc",
    "exercee_pour_de_vrai",
    "observations_presentes",
    "indetermine",
)

#: 🔴 L'étendue d'un constat. `echantillon` est le défaut, et c'est
#: `EVPACK-004` : sans énumération déclarée par la route, rien n'établit qu'un
#: ensemble d'observations couvre une période.
ETENDUES: tuple[str, ...] = ("echantillon", "periode_declaree_par_la_route")


class InspectionRefusee(ValueError):
    """Un constat hors domaine, sans provenance, ou qui surclasserait à tort."""


def _exiger(condition: bool, message: str) -> None:
    if not condition:
        raise InspectionRefusee(message)


def _empreinte(chemin: Path) -> str:
    return hashlib.sha256(chemin.read_bytes()).hexdigest()


@dataclass(frozen=True)
class Constat:
    """Un fait technique relevé sur un artefact, avec tout ce qui le borne.

    🔴 Les cinq champs de bornage sont **obligatoires**. Un constat sans
    provenance, sans périmètre, sans date ou sans limites n'est pas un constat :
    c'est une affirmation, et elle finit par se lire comme une mesure.
    """

    identifiant: str
    source_visee: str
    verdict: str
    perimetre: str
    #: 🔴 DE QUI ce constat parle. Le périmètre dit la *nature* du sujet —
    #: notre banc, un dossier client — et ne suffit pas : `dossier_client`
    #: n'indique pas **lequel**. Sans ce champ, le constat d'un dossier
    #: s'appliquait à n'importe quelle déclaration, ce qui est exactement
    #: l'approximation que le périmètre existe pour empêcher, un cran plus bas.
    sujet: str
    date_du_constat: str
    #: Fichier relevé, et son empreinte — jamais un dire.
    provenance: dict[str, Any]
    etendue: str
    #: Ce que ce constat n'établit pas. 🔴 Obligatoire et non vide.
    n_etablit_pas: tuple[str, ...]
    detail: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        _exiger(
            bool(self.sujet.strip()),
            f"constat {self.identifiant!r} : aucun `sujet`. 🔴 Un constat qui "
            f"ne dit pas DE QUI il parle finit par parler de tout le monde.",
        )
        _exiger(
            self.source_visee in SOURCES,
            f"source visee {self.source_visee!r} hors du domaine ferme ({', '.join(SOURCES)})",
        )
        _exiger(
            self.verdict in VERDICTS,
            f"verdict {self.verdict!r} hors du domaine ferme ({', '.join(VERDICTS)})",
        )
        _exiger(
            self.perimetre in PERIMETRES,
            f"perimetre {self.perimetre!r} hors du domaine ferme ({', '.join(PERIMETRES)})",
        )
        _exiger(
            self.etendue in ETENDUES,
            f"etendue {self.etendue!r} hors du domaine ferme ({', '.join(ETENDUES)})",
        )
        try:
            date.fromisoformat(self.date_du_constat[:10])
        except ValueError as erreur:
            msg = (
                f"constat {self.identifiant!r} : date {self.date_du_constat!r} "
                f"illisible. 🔴 Un constat sans date ne peut pas perimer, et un "
                f"constat qui ne perime jamais finit par etre cru."
            )
            raise InspectionRefusee(msg) from erreur
        for champ, valeur in (
            ("fichier", self.provenance.get("fichier")),
            ("sha256", self.provenance.get("sha256")),
        ):
            _exiger(
                bool(valeur),
                f"constat {self.identifiant!r} : provenance sans {champ!r}. "
                f"🔴 Un constat se verifie sur des octets, pas sur un dire.",
            )
        _exiger(
            bool(self.n_etablit_pas),
            f"constat {self.identifiant!r} : aucune limite declaree. ⚠ Un "
            f"constat etablit toujours MOINS que ce qu on aimerait lui faire "
            f"dire, et l ecrire est la moitie de son interet.",
        )

    @property
    def peut_surclasser(self) -> bool:
        """🔴 Ce constat peut-il faire monter une source à `inspecte` ?

        ⚠ Non pour `banc_neomundi`, et c'est la propriété centrale du lot : nos
        propres relevés de vérification ne disent **rien** d'un client.
        """
        return self.perimetre in PERIMETRES_QUI_SURCLASSENT

    def age_en_jours(self, aujourd_hui: date) -> int:
        return (aujourd_hui - date.fromisoformat(self.date_du_constat[:10])).days

    def pour_restitution(self) -> dict[str, Any]:
        return {
            "constat": self.identifiant,
            "source_visee": self.source_visee,
            "verdict": self.verdict,
            "perimetre": self.perimetre,
            "sujet": self.sujet,
            "peut_surclasser_une_declaration": self.peut_surclasser,
            "date_du_constat": self.date_du_constat,
            "etendue": self.etendue,
            "provenance": dict(self.provenance),
            "n_etablit_pas": list(self.n_etablit_pas),
            "detail": dict(self.detail),
        }


# ---------------------------------------------------------------------------
# Inspecter les relevés d'exécution — périmètre `banc_neomundi`
# ---------------------------------------------------------------------------

#: Le sujet des constats du banc. ⚠ Il n'est pas un identifiant de client, et
#: c'est le point : aucun client ne s'appelle ainsi, donc aucun constat du banc
#: ne peut jamais correspondre au sujet d'une déclaration.
SUJET_DU_BANC = "banc_neomundi"

#: Les marqueurs par lesquels un relevé déclare qu'il n'est PAS un client.
#: 🔴 Lus dans l'artefact, jamais supposés.
MARQUEURS_DE_BANC: tuple[str, ...] = ("devrel-verify", "service")


def inspecter_releves(
    dossier: Path, *, integrations: tuple[str, ...], date_declaree: str
) -> tuple[Constat, ...]:
    """Les constats tirés des relevés d'exécution.

    🔴 `date_declaree` est EXIGÉE, et elle remplace trois `date.today()`.
    Ce module en portait trois en repli, et `scripts/diagnostiquer.py` disait
    pourtant, dans son propre commentaire : « `date.today()` : un artefact qui
    lit l horloge n est pas reproductible ». Son auteur avait épinglé sa date ;
    le module lisait l horloge quand la source n en portait pas.

    ⚠ Le 2026-12-02 le repli coïncidait avec la date épinglée, et la barrière de
    reproductibilité était verte. Elle est devenue ROUGE à minuit, sans qu une
    ligne ne change. **La date d un constat est une propriété du constat, pas du
    moment où on le régénère** : elle se déclare, et un appelant qui ne peut pas
    la déclarer doit être arrêté, jamais servi par l horloge.

    🔴 Tous au périmètre `banc_neomundi`, et le module le **lit** sur
    l'artefact : chaque relevé porte `metadata_applied.role: devrel-verify*`
    et un `excluded_from`, donc son propre marqueur de périmètre.

    ⚠ `dossier` est le **répertoire** des relevés, et non une racine de dépôt.
    La première version y supposait la disposition du dépôt source — ce qui
    l'empêchait de lire la copie versée, donc d'être exercée en CI.
    """
    _exiger(
        dossier.is_dir(),
        f"{dossier} : aucun releve d execution. ⚠ L inspection des releves est "
        f"alors NON TESTEE, et ce n est pas une absence d activite.",
    )

    par_integration: dict[str, list[dict[str, Any]]] = {s: [] for s in integrations}
    constats: list[Constat] = []

    # 🔴 Trier sur `p.name`, et non sur le `Path`. `sorted()` sur des `Path`
    # compare par `_str_normcase` -- MINUSCULE sous Windows, sensible a la casse
    # sous POSIX -- et l ordre decide ici quel releve est retenu comme le
    # DERNIER d une integration. Un verdict dependant de la plateforme n est pas
    # un constat. Mesure le 2026-12-02 : la porte etait verte en local et rouge
    # sur Linux.
    for chemin in sorted(dossier.glob("*.json"), key=lambda c: c.as_posix()):
        brut = json.loads(chemin.read_text(encoding="utf-8"))
        slug = chemin.stem.split(".", 1)[0]
        if slug not in par_integration:
            continue
        meta = brut.get("metadata_applied") or {}
        role = str(meta.get("role") or "")
        compte = str((brut.get("account") or {}).get("note") or "")
        if not any(m in role or m in compte for m in MARQUEURS_DE_BANC):
            # ⚠ Un releve sans marqueur de banc n est pas refuse ici : il est
            # IGNORE et compte a part. Le refuser ferait echouer l inspection
            # entiere sur un artefact de forme differente -- et deux des vingt
            # en sont (une sonde de version, une relecture Langfuse).
            par_integration[slug].append({"chemin": chemin, "forme": "autre"})
            continue
        enregistrements = brut.get("records") or []
        relus = brut.get("readback") or []
        par_integration[slug].append(
            {
                "chemin": chemin,
                "forme": "releve",
                "date": str(brut.get("started_utc") or "")[:19],
                "soumises": sum(1 for r in enregistrements if r.get("submitted") is True),
                "refusees": sum(1 for r in enregistrements if r.get("submitted") is False),
                "persistees": sum(1 for r in relus if r.get("persisted") is True),
                "versions": sorted(
                    {
                        str(r.get("measurement_version"))
                        for r in relus
                        if r.get("measurement_version")
                    }
                ),
                "role": role,
                "exclu_de": str(meta.get("excluded_from") or ""),
                "raisons_de_refus": [
                    str(r.get("expectation") or "")[:160]
                    for r in enregistrements
                    if r.get("submitted") is False
                ],
            }
        )

    for slug in integrations:
        releves = [x for x in par_integration[slug] if x.get("forme") == "releve"]
        autres = [x for x in par_integration[slug] if x.get("forme") == "autre"]
        if not releves:
            # 🔴 Une absence CONSTATEE, et non une absence d information : le
            # repertoire a bien ete lu, et il ne porte aucun releve pour cette
            # integration.
            constats.append(
                Constat(
                    identifiant=f"RELEVE-{slug}-aucun",
                    source_visee="connecteur",
                    verdict="absence_constatee",
                    perimetre="banc_neomundi",
                    sujet=SUJET_DU_BANC,
                    date_du_constat=date_declaree,
                    provenance={
                        "fichier": dossier.name,
                        "sha256": hashlib.sha256(
                            b"|".join(sorted(p.name.encode() for p in dossier.glob("*.json")))
                        ).hexdigest(),
                        "quoi": (
                            "l inventaire du repertoire des releves, empreinte "
                            "des NOMS de fichiers"
                        ),
                    },
                    etendue="echantillon",
                    n_etablit_pas=(
                        "🔴 Que cette integration ne fonctionne pas. Elle n a "
                        "pas ete EXERCEE sur notre banc, ce qui est un fait sur "
                        "NOUS, pas sur elle.",
                        "⚠ Que ses topologies soient fausses : la matrice peut "
                        "les decrire sans qu un relevé les ait exercees.",
                    ),
                    detail={
                        "releves_trouves": 0,
                        "autres_formes_trouvees": len(autres),
                    },
                )
            )
            continue

        soumises = sum(x["soumises"] for x in releves)
        persistees = sum(x["persistees"] for x in releves)
        refusees = sum(x["refusees"] for x in releves)
        dernier = max(releves, key=lambda x: x["date"])
        verdict = "exercee_pour_de_vrai" if persistees else "exercee_en_blanc"
        constats.append(
            Constat(
                identifiant=f"RELEVE-{slug}",
                source_visee="connecteur",
                verdict=verdict,
                perimetre="banc_neomundi",
                sujet=SUJET_DU_BANC,
                date_du_constat=dernier["date"] or date_declaree,
                provenance={
                    "fichier": dernier["chemin"].name,
                    "sha256": _empreinte(dernier["chemin"]),
                    "quoi": "le relevé d exécution le plus récent",
                    "releves_agreges": len(releves),
                },
                etendue="echantillon",
                n_etablit_pas=(
                    "🔴 Que cette intégration tourne CHEZ UN CLIENT. Le relevé "
                    f"porte `role: {dernier['role']}` et "
                    f"`excluded_from: {dernier['exclu_de'] or '—'}` : c est "
                    "notre compte de vérification, et il est exclu de toute "
                    "analyse.",
                    "⚠ Que toutes ses capacités soient démontrées. Le palier "
                    "retient la plus démontrée des topologies câblées, facette "
                    "par facette.",
                    "⚠ Que ce qui a été soumis couvre une période : un relevé "
                    "est un échantillon borné par son autorisation.",
                ),
                detail={
                    "observations_soumises": soumises,
                    "observations_persistees": persistees,
                    "phases_refusees": refusees,
                    "versions_de_mesure": sorted({v for x in releves for v in x["versions"]}),
                    "raisons_de_refus": [r for x in releves for r in x["raisons_de_refus"]][:6],
                    "autres_formes_trouvees": len(autres),
                },
            )
        )
    return tuple(constats)


# ---------------------------------------------------------------------------
# Inspecter un dossier assemblé — périmètre `dossier_client`
# ---------------------------------------------------------------------------


def inspecter_dossier(chemin: Path, *, identifiant: str, date_declaree: str) -> Constat:
    """Le constat tiré d'une projection de dossier : des observations existent.

    🔴 `EVPACK-004` mord ici. La clef `exhaustivite` du schéma du dossier porte
    deux valeurs — `declaree_par_la_route` et `non_etablie` — et une
    **projection** ne la porte pas, mesuré sur le dossier réel. Sans elle, le
    constat est un **échantillon**, et toute affirmation de période est refusée.

    ⚠ Et il ne dit **rien** de la source `connecteur` : sur les 248
    observations du dossier réel, **zéro** porte un champ `integration`.
    """
    _exiger(
        chemin.is_file(),
        f"{chemin} : dossier absent. ⚠ L inspection est alors NON TESTEE, et "
        f"ce n est pas l absence d un dossier.",
    )
    brut = json.loads(chemin.read_text(encoding="utf-8"))
    observations = brut.get("observations") or []
    _exiger(
        bool(observations),
        f"{chemin.name} : aucune observation. 🔴 Un dossier vide ne se "
        f"distingue pas d un dossier non lu : refuser plutot que rendre zero.",
    )

    horodatages = sorted(
        str(o.get("timestamp") or "") for o in observations if o.get("timestamp")
    )
    versions = sorted({str(o.get("measurement_version")) for o in observations})
    attribuees = sum(1 for o in observations if o.get("integration"))
    exhaustivite = str(brut.get("exhaustivite") or "")
    etendue = (
        "periode_declaree_par_la_route"
        if exhaustivite == "declaree_par_la_route"
        else "echantillon"
    )

    limites: list[str] = [
        "🔴 Ce constat ne dit RIEN de la source `connecteur` : "
        f"{attribuees} observation(s) sur {len(observations)} portent un champ "
        "`integration`. L attribution n est pas reprojetee dans un dossier, et "
        "la deduire serait exactement le proxy supprime le 2026-12-02.",
        "⚠ Qu une observation existe n etablit pas qu une capacite soit "
        "mobilisee : il y faut une correspondance et un palier.",
    ]
    if etendue == "echantillon":
        limites.insert(
            0,
            "🔴 ÉCHANTILLON, et non période. La clef `exhaustivite` est "
            f"{exhaustivite or 'ABSENTE'} : rien n etablit que cet ensemble "
            "couvre le perimetre sur la duree. C est `EVPACK-004`, et aucune "
            "affirmation de periode n est permise a partir d ici.",
        )

    return Constat(
        identifiant=f"DOSSIER-{identifiant}",
        source_visee="dossier",
        verdict="observations_presentes",
        perimetre="dossier_client",
        sujet=identifiant,
        date_du_constat=(horodatages[-1][:10] if horodatages else date_declaree),
        provenance={
            "fichier": chemin.name,
            "sha256": _empreinte(chemin),
            "quoi": "la projection documentée du dossier",
            "source_dossier_id": str(brut.get("source_dossier_id") or "—"),
        },
        etendue=etendue,
        n_etablit_pas=tuple(limites),
        detail={
            "observations": len(observations),
            "premier_horodatage": horodatages[0] if horodatages else None,
            "dernier_horodatage": horodatages[-1] if horodatages else None,
            "jours_distincts": len({h[:10] for h in horodatages}),
            "versions_de_mesure": versions,
            "observations_attribuees_a_une_integration": attribuees,
            "rgc_emises": sum(1 for o in observations if o.get("rgc_emitted")),
            "exhaustivite_declaree": exhaustivite or None,
        },
    )


# ---------------------------------------------------------------------------
# Fusionner déclarations et constats
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Fusion:
    """Ce que les constats changent — et ce qu'ils ne peuvent pas changer."""

    declaration: Declaration
    situation: Situation
    constats: tuple[Constat, ...]
    #: Les sources montées à `inspecte`, et par quel constat.
    surclassees: dict[str, str]
    #: 🔴 Les désaccords déclaration ↔ constat, **conservés** et nommés.
    contradictions: tuple[str, ...]
    #: Les constats qui ne pouvaient pas surclasser, et pourquoi.
    ecartes: tuple[str, ...]
    #: Les constats trop vieux pour le seuil déclaré.
    perimes: tuple[str, ...]

    def pour_restitution(self) -> dict[str, Any]:
        """Ce que l'inspection AJOUTE — et rien de plus.

        🔴 La première version recopiait ici `situation.sources` et
        `situation.pourquoi`, déjà publiés sous `situation_declaree`. Deux
        copies de la même donnée, dont une seule passait le rédacteur
        d'identifiants de topologie : le garde-fou `REFUS-SECOND-CATALOGUE` a
        refusé l'artefact, et il avait raison deux fois — pour la fuite, et
        pour la redondance qui l'avait rendue possible. La situation a **une**
        autorité, et ce bloc n'en est pas une.
        """
        return {
            "niveaux_par_champ": {
                nom: {"niveau": c.niveau, "temoin": c.temoin}
                for nom, c in (
                    ("campagne", self.declaration.campagne),
                    ("dossier", self.declaration.dossier),
                )
            },
            "surclassees": dict(self.surclassees),
            "contradictions_declaration_constat": list(self.contradictions),
            "constats_ecartes": list(self.ecartes),
            "constats_perimes": list(self.perimes),
            "constats": [c.pour_restitution() for c in self.constats],
        }


#: ⚠ Un seuil de péremption est un **choix**, pas une loi. Il est donc un
#: paramètre déclaré, et le résultat le cite. 🔴 Et il ne fait jamais
#: **invalider** un constat en silence : il le **signale**.
SEUIL_DE_PEREMPTION_JOURS_PAR_DEFAUT = 90


def _verdict_vers_disponibilite(verdict: str) -> str:
    """Ce qu'un verdict de constat dit d'une disponibilité de source."""
    if verdict in ("observations_presentes", "exercee_pour_de_vrai"):
        return "disponible"
    if verdict == "absence_constatee":
        return "indisponible"
    # `exercee_en_blanc` et `indetermine` ne tranchent rien.
    return "inconnu"


def fusionner(
    declaration: Declaration,
    constats: tuple[Constat, ...],
    *,
    matrice: Any,
    aujourd_hui: date,
    artefacts_du_client: dict[str, str] | None = None,
    seuil_de_peremption_jours: int = SEUIL_DE_PEREMPTION_JOURS_PAR_DEFAUT,
) -> Fusion:
    """Faire monter une source à `inspecte` — **quand le périmètre le permet**.

    Six règles, et chacune a sa raison :

    0. 🔴 un constat dont le **sujet** n'est pas un artefact déclaré de ce
       client n'est pas appliqué. `dossier_client` dit la **nature** du sujet,
       jamais son **identité** — et sans cette règle le constat d'un dossier
       s'appliquait à n'importe quelle déclaration ;
    1. 🔴 un constat hors périmètre client **n'est pas appliqué**, et il est
       nommé parmi les écartés. Nos relevés disent ce que **nous** savons
       faire ;
    2. 🔴 un constat **périmé** au seuil déclaré n'est pas appliqué non plus, et
       il est signalé — jamais silencieusement ignoré ;
    3. 🟢 un constat qui **confirme** la déclaration fait monter le champ de
       `declare` à `inspecte`, avec le constat pour témoin ;
    4. 🟢 un constat qui **résout** un `inconnu` fait de même — et c'est le cas
       le plus utile au produit : le prospect ne sait pas, l'inspection le dit.
       🔴 `inconnu` n'est **pas** une affirmation : le traiter comme un
       désaccord rendrait une fourchette là où un fait établi existe ;
    5. 🔴 un constat qui **contredit** une déclaration ferme ne tranche pas : la
       source
       passe à `inconnu` — donc à une **fourchette** — et le désaccord est
       **conservé et nommé**. Préférer l'un des deux en silence effacerait soit
       la parole du client, soit un fait vérifiable.
    """
    # ⚠ Absent par défaut, et c'est le bon défaut : un client dont on ne sait
    # pas quels artefacts sont les siens ne reçoit AUCUN constat appliqué, et
    # la restitution le dit. Supposer qu'un dossier trouvé est le sien serait
    # la faute symétrique de celle que le périmètre empêche.
    artefacts_du_client = dict(artefacts_du_client or {})

    _exiger(
        seuil_de_peremption_jours > 0,
        "le seuil de peremption doit etre positif : un seuil nul perimerait "
        "tout constat des sa production.",
    )

    champs = {
        "campagne": declaration.campagne,
        "dossier": declaration.dossier,
    }
    surclassees: dict[str, str] = {}
    contradictions: list[str] = []
    ecartes: list[str] = []
    perimes: list[str] = []

    for constat in constats:
        # 🔴 LE sujet d abord. Un constat au bon périmètre mais sur un AUTRE
        # sujet ne dit rien de ce client : `dossier_client` qualifie la nature
        # du sujet, pas son identité. La première version appliquait le constat
        # d un dossier témoin aux SIX infrastructures synthétiques — mesuré, et
        # c était l approximation même que ce lot existe pour refuser.
        attendu_du_client = artefacts_du_client.get(constat.source_visee)
        if constat.sujet != attendu_du_client:
            ecartes.append(
                f"{constat.identifiant} — sujet `{constat.sujet}`, alors que ce "
                f"client déclare `{attendu_du_client or 'AUCUN'}` pour la source "
                f"`{constat.source_visee}`. 🔴 Un constat sur un autre sujet ne "
                f"dit rien de celui-ci."
            )
            continue
        if not constat.peut_surclasser:
            ecartes.append(
                f"{constat.identifiant} — périmètre `{constat.perimetre}` : il "
                f"établit ce que NeoMundi sait faire, pas ce qui tourne chez ce "
                f"client. 🔴 Il n est donc PAS appliqué à sa situation."
            )
            continue
        age = constat.age_en_jours(aujourd_hui)
        if age > seuil_de_peremption_jours:
            perimes.append(
                f"{constat.identifiant} — {age} jours, au-delà du seuil déclaré "
                f"de {seuil_de_peremption_jours}. ⚠ Il n est pas appliqué, et il "
                f"n est pas non plus réputé faux : il est trop vieux pour qu on "
                f"s y fie."
            )
            continue
        if constat.source_visee not in champs:
            ecartes.append(
                f"{constat.identifiant} — vise la source "
                f"`{constat.source_visee}`, qui n est pas déclarée par le "
                f"client : elle est DÉRIVÉE de la matrice, et un constat ne la "
                f"surclasse pas."
            )
            continue

        nom = constat.source_visee
        attendu = _verdict_vers_disponibilite(constat.verdict)
        declare = str(champs[nom].valeur)
        if attendu == "inconnu":
            ecartes.append(
                f"{constat.identifiant} — verdict `{constat.verdict}` : il ne "
                f"tranche aucune disponibilité, et il ne surclasse donc rien."
            )
            continue

        # 🔴 `inconnu` n est PAS une affirmation : un constat le RESOUT, il ne
        # le contredit pas. La premiere version le classait en contradiction,
        # ce qui rendait une fourchette la ou un fait etabli existait -- et
        # c est precisement le cas que `E5` existe pour traiter : le prospect
        # ne sait pas, l inspection le dit.
        if declare in ("inconnu", attendu):
            resolution = (
                "il RESOUT une declaration `inconnu`"
                if declare == "inconnu"
                else "il confirme la declaration"
            )
            champs[nom] = Champ(
                valeur=attendu,
                niveau="inspecte",
                source=(
                    f"CONSTAT {constat.identifiant} du "
                    f"{constat.date_du_constat}, périmètre "
                    f"`{constat.perimetre}`, étendue `{constat.etendue}` — "
                    f"{resolution}"
                ),
                temoin=constat.identifiant,
            )
            surclassees[nom] = constat.identifiant
        else:
            # 🔴 Le DESACCORD agit sur le CHAMP, pas sur une variable locale.
            # La premiere version mettait `inconnu` dans un dictionnaire d
            # etats que la situation derivee ne lisait plus : la contradiction
            # etait NOMMEE et son effet avait disparu -- un refactor qui laisse
            # tomber une garantie en silence, exactement ce que ce depot
            # traque. Mesure : la source restait `indisponible` et l economie
            # sortait a 27,88 h au lieu d une fourchette.
            #
            # ⚠ Le NIVEAU reste `declare` : il n y a aucun fait etabli, deux
            # sources se contredisent. Et le `temoin` porte le constat qui
            # s oppose -- c est lui qui permet au motif de dire DESACCORD
            # plutot que « declare par le client ».
            champs[nom] = Champ(
                valeur="inconnu",
                niveau="declare",
                source=(
                    f"DESACCORD avec {constat.identifiant} du "
                    f"{constat.date_du_constat} : le client declare "
                    f"`{declare}`, le constat etablit `{attendu}`. Les deux "
                    f"sont conserves, et la source sort `inconnu`."
                ),
                temoin=constat.identifiant,
            )
            contradictions.append(
                f"source `{nom}` : le client déclare `{declare}`, et "
                f"{constat.identifiant} du {constat.date_du_constat} établit "
                f"`{attendu}`. 🔴 Les deux sont CONSERVÉS : la source passe à "
                f"`inconnu`, donc à une fourchette. Trancher en silence "
                f"effacerait soit la parole du client, soit un fait vérifiable."
            )

    # Le connecteur reste DÉRIVÉ de la matrice : aucun constat ne le surclasse.
    nouvelle = Declaration(
        libelle=declaration.libelle,
        note=declaration.note,
        artefacts_du_client=declaration.artefacts_du_client,
        role=declaration.role,
        categorie=declaration.categorie,
        date_d_evaluation=declaration.date_d_evaluation,
        integrations=declaration.integrations,
        campagne=champs["campagne"],
        dossier=champs["dossier"],
        reserves=declaration.reserves,
        contradictions=declaration.contradictions,
    )
    # 🔴 La situation est DERIVEE par `vers_situation`, et non reconstruite
    # ici. Deux chemins qui batissent une `Situation` divergeraient -- et le
    # connecteur en particulier doit rester derive de la MATRICE : aucun
    # constat ne le surclasse, l attribution d une observation a une
    # integration n existant pas dans un dossier (0 sur 248, mesure).
    return Fusion(
        declaration=nouvelle,
        situation=vers_situation(nouvelle, matrice),
        constats=constats,
        surclassees=surclassees,
        contradictions=tuple(contradictions),
        ecartes=tuple(ecartes),
        perimes=tuple(perimes),
    )
