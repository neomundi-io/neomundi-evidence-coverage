"""C06 — le protocole chronometre, et la porte qui empeche une fuite de corpus.

## 🔴 Les trois grandeurs de C06, et elles ne se confondent jamais

| grandeur | qui la produit | etat qu elle peut atteindre |
|---|---|---|
| **temps machine** | un script, chronometre | 🟢 `mesure` -- fait |
| **temps humain actif** | un humain qui lit et decide | 🔴 `hypothese` |
| **temps ecoule** | de bout en bout, attentes comprises | 🔴 `hypothese` |
| **temps de reference manuel** | un humain documentant a la main | 🔴 `hypothese` |

🔴 **`residuel_assiste = machine + humain_actif`**, et `ecoule` les majore
toutes deux sans rien couter : c est l attente. Le temps machine est donc un
**plancher** du residuel, jamais le residuel. Les confondre surevaluerait
l economie -- et de beaucoup : mesure sur MED, la chaine automatisee entiere
tourne en **0,586 s**, contre **180 s** de residuel suppose pour la seule
verification. Un facteur **~1 800**. Le residuel assiste est presque
entierement de la supervision humaine, et c est elle qu il faut chronometrer.

⚠ **C est le resultat le plus utile de ce lot, et il est negatif** : mesurer la
machine ne dira presque rien de l economie. Le savoir evite de construire
l instrument qui ne mesure pas ce qui compte.

## 🔴 La porte : aucun contenu de corpus dans un artefact de mesure

Le corpus MED porte du texte de questions MedMCQA, leurs choix et **leurs
etiquettes de reference**, dont le jeu de donnees amont **interdit la
publication**. Un enregistrement de mesure qui accepterait du texte libre
pourrait en transporter -- par un message d erreur recopie, une sortie d outil
collee, un libelle de cas.

**Le schema est donc FERME et TYPE** : chaque champ est un identifiant, un
nombre, un booleen ou une valeur d un domaine ferme. ⚠ Les seuls champs de
prose sont les champs **declaratifs du protocole** (`ce_qu_il_fait`,
`ce_qu_il_ne_fait_pas`), ecrits par nous et jamais alimentes par une sortie
d outil -- et un controle verifie qu aucune sortie d outil n est enregistree.

🔴 **Ce n est pas une politesse : c est une condition de licence.** Un artefact
de mesure doit pouvoir sortir du perimetre prive ; un corpus sous licence
restrictive, non.

## Le protocole n est PAS lie a MED

MED est un **terrain**, nomme dans l artefact. Le protocole decrit des **taches
documentaires** et des **outils** qui les assistent ; un autre terrain se
declare en ajoutant un `terrain`, sans toucher au moteur.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .economie import DUREES, ETATS

#: 🔴 Domaine FERME des bras de la comparaison.
#:
#: Un protocole comparatif a deux bras, et le nommer empeche la derive la plus
#: commune : chronometrer le bras assiste et comparer a une reference **de
#: memoire**.
BRAS: tuple[str, ...] = ("manuel", "assiste")

#: 🔴 Domaine FERME des TROIS composantes d une duree.
#:
#: ⚠ Deux ne suffisaient pas. Un chronometre de conformite mesure trois choses
#: differentes, et les confondre fausse deux calculs distincts :
#:
#: | composante | ce qu elle mesure | ce qu elle sert a calculer |
#: |---|---|---|
#: | `machine` | le temps d execution d un outil | le plancher du residuel |
#: | `humain_actif` | le temps ou un humain TRAVAILLE | 🔴 **le cout** -- c est lui qu on paie |
#: | `ecoule` | le temps de bout en bout, attentes comprises | ⚠ le **delai de livraison** |
#:
#: 🔴 `ecoule >= machine + humain_actif`, toujours. L ecart est l ATTENTE :
#: une reponse de fournisseur, une relecture, un rendez-vous. Elle ne coute
#: aucune heure facturee et elle decale une date -- deux effets opposes.
#:
#: ⚠ Confondre `ecoule` et `humain_actif` surevaluerait le cout de tout ce qui
#: attend. Confondre `humain_actif` et `machine` surevaluerait l economie.
COMPOSANTES: tuple[str, ...] = ("machine", "humain_actif", "ecoule")

#: Les composantes qui sont du TEMPS HUMAIN. 🔴 Seules celles-la se paient.
COMPOSANTES_FACTUREES: tuple[str, ...] = ("humain_actif",)

#: Les types de valeur autorises dans un enregistrement de mesure.
#:
#: 🔴 `str` n y est PAS, sauf pour les champs declares dans `CHAMPS_DE_PROSE`.
#: C est la porte contre une fuite de contenu de corpus.
TYPES_DE_MESURE: tuple[type, ...] = (int, float, bool, type(None))

#: Les seuls champs ou de la prose est admise -- ecrits par NOUS, jamais
#: alimentes par une sortie d outil.
CHAMPS_DE_PROSE: frozenset[str] = frozenset(
    {
        "outil",
        "tache_assistee",
        "composante",
        "bras",
        "ce_qu_il_fait",
        "ce_qu_il_ne_fait_pas",
        "etat",
        "operateur",
        "terrain",
    }
)

#: Longueur maximale d un champ de prose. 🔴 Une sortie d outil collee depasse
#: toujours : un message d erreur Python fait des centaines de caracteres.
PROSE_MAX = 400


class ExperimentationRefusee(Exception):
    """L enregistrement, le protocole, ou leur usage ne se tiennent pas."""


def _exiger(condition: bool, message: str) -> None:
    if not condition:
        raise ExperimentationRefusee(message)


@dataclass(frozen=True)
class Mesure:
    """Une duree mesuree, pour une tache, un bras et une composante."""

    outil: str
    tache_assistee: str
    bras: str
    composante: str
    repetitions: int
    mediane_s: float
    min_s: float
    max_s: float
    code_de_retour: int | None
    code_stable: bool
    etat: str

    @property
    def mediane_h(self) -> float:
        return self.mediane_s / 3600.0


@dataclass(frozen=True)
class Protocole:
    """Un protocole C06 charge : son terrain, ses mesures, ses manques."""

    version: str
    terrain: str
    mesures: tuple[Mesure, ...]
    #: 🔴 Ce qui RESTE a mesurer, nomme duree par duree. Une liste vide ne
    #: voudrait pas dire « tout est mesure » : elle voudrait dire que personne
    #: n a dit ce qui manque.
    reste_a_mesurer: tuple[dict[str, str], ...]

    def par_tache(self, tache: str) -> tuple[Mesure, ...]:
        return tuple(m for m in self.mesures if m.tache_assistee == tache)

    def total_par_composante(self, composante: str) -> float:
        _exiger(
            composante in COMPOSANTES,
            f"composante {composante!r} hors du domaine ferme "
            f"({', '.join(COMPOSANTES)})",
        )
        return sum(m.mediane_s for m in self.mesures if m.composante == composante)

    def total_facture_s(self) -> float:
        """🔴 Le seul total qui se paie : le temps humain ACTIF.

        ⚠ Ni la machine ni l attente ne coutent une heure facturee.
        """
        return sum(
            self.total_par_composante(c) for c in COMPOSANTES_FACTUREES
        )

    def total_machine_s(self) -> float:
        return sum(
            m.mediane_s for m in self.mesures if m.composante == "machine"
        )

    def decomptes(self) -> dict[str, Any]:
        return {
            "version": self.version,
            "terrain": self.terrain,
            "mesures": len(self.mesures),
            "par_composante": {
                c: sum(1 for m in self.mesures if m.composante == c)
                for c in COMPOSANTES
            },
            "par_bras": {
                b: sum(1 for m in self.mesures if m.bras == b) for b in BRAS
            },
            "total_machine_s": round(self.total_machine_s(), 3),
            "total_humain_actif_s": round(
                self.total_par_composante("humain_actif"), 3
            ),
            "total_ecoule_s": round(self.total_par_composante("ecoule"), 3),
            "total_FACTURE_s": round(self.total_facture_s(), 3),
            "reste_a_mesurer": len(self.reste_a_mesurer),
            # 🔴 Le ratio qui redirige le lot : le temps machine rapporte au
            # residuel suppose. Il dit si mesurer la machine en vaut la peine.
            "outils_en_echec": [
                m.outil
                for m in self.mesures
                if m.code_de_retour not in (0, None) or not m.code_stable
            ],
        }


def _controler_absence_de_contenu(entree: dict[str, Any], ou: str) -> None:
    """🔴 LA PORTE : aucun contenu de corpus ne peut entrer ici.

    Le controle porte sur les **types** et sur la **longueur**, pas sur une
    liste de mots interdits : une liste de mots interdits ne sait pas ce qu
    elle ne connait pas, et une question medicale ne contient aucun mot
    previsible.
    """
    for cle, valeur in entree.items():
        if isinstance(valeur, (dict, list)):
            msg = (
                f"{ou} : le champ {cle!r} est imbrique. 🔴 Le schema est PLAT "
                "et type, pour qu aucune structure ne puisse transporter du "
                "contenu de corpus."
            )
            raise ExperimentationRefusee(msg)
        if isinstance(valeur, str):
            _exiger(
                cle in CHAMPS_DE_PROSE,
                f"{ou} : le champ {cle!r} porte du TEXTE et n est pas un champ "
                f"de prose declare ({', '.join(sorted(CHAMPS_DE_PROSE))}). 🔴 Le "
                "corpus MED est sous une licence qui interdit la publication de "
                "son texte : un champ libre pourrait en transporter.",
            )
            _exiger(
                len(valeur) <= PROSE_MAX,
                f"{ou} : le champ {cle!r} fait {len(valeur)} caracteres, au-dela "
                f"de {PROSE_MAX}. 🔴 Une sortie d outil collee depasse toujours "
                "cette borne -- un message d erreur Python fait des centaines "
                "de caracteres.",
            )
            _exiger(
                "\n" not in valeur,
                f"{ou} : le champ {cle!r} porte un saut de ligne. 🔴 Une sortie "
                "d outil est multiligne ; un champ declaratif ne l est pas.",
            )
        elif not isinstance(valeur, TYPES_DE_MESURE):
            msg = f"{ou} : le champ {cle!r} est d un type non admis"
            raise ExperimentationRefusee(msg)


def charger(racine: Path) -> Protocole:
    """Charger un protocole C06 et ses mesures, et refuser toute fuite."""
    cible = racine / "mesures.json"
    _exiger(cible.is_file(), f"mesures C06 absentes : {cible}")
    brut = json.loads(cible.read_text(encoding="utf-8"))
    schema = int(brut.get("schema_version") or 0)
    _exiger(schema == 1, f"{cible.name} : schema_version {schema!r} inconnu")

    mesures: list[Mesure] = []
    vues: list[tuple[str, str, str]] = []
    for entree in brut.get("mesures") or []:
        _exiger(
            isinstance(entree, dict),
            f"{cible.name} : une mesure n est pas un objet",
        )
        _controler_absence_de_contenu(entree, f"{cible.name}/mesures")
        bras = str(entree["bras"])
        _exiger(
            bras in BRAS,
            f"{cible.name} : bras {bras!r} hors du domaine ferme "
            f"({', '.join(BRAS)}). 🔴 Un protocole comparatif a DEUX bras ; "
            "chronometrer l assiste et comparer a une reference de memoire "
            "n est pas une comparaison.",
        )
        composante = str(entree["composante"])
        _exiger(
            composante in COMPOSANTES,
            f"{cible.name} : composante {composante!r} hors du domaine ferme "
            f"({', '.join(COMPOSANTES)})",
        )
        etat = str(entree["etat"])
        _exiger(
            etat in ETATS,
            f"{cible.name} : etat {etat!r} hors du domaine ferme "
            f"({', '.join(ETATS)})",
        )
        mediane = float(entree["mediane_s"])
        minimum = float(entree["min_s"])
        maximum = float(entree["max_s"])
        _exiger(
            minimum <= mediane <= maximum,
            f"{cible.name} : {entree['outil']} -- mediane {mediane} hors de "
            f"[{minimum}, {maximum}]. Une mediane hors de son etendue signale "
            "un enregistrement recopie a la main.",
        )
        repetitions = int(entree["repetitions"])
        # 🔴 Une seule repetition n est pas une mesure : c est une observation.
        # L etat `mesure` exige au moins trois, pour qu une etendue existe.
        _exiger(
            repetitions >= 3 or etat != "mesure",
            f"{cible.name} : {entree['outil']} se declare `mesure` avec "
            f"{repetitions} repetition(s). Une mesure sans etendue n est qu une "
            "observation : trois repetitions au minimum.",
        )
        cle = (str(entree["outil"]), bras, composante)
        _exiger(
            cle not in vues,
            f"{cible.name} : mesure en double -- {cle}",
        )
        vues.append(cle)
        mesures.append(
            Mesure(
                outil=str(entree["outil"]),
                tache_assistee=str(entree["tache_assistee"]),
                bras=bras,
                composante=composante,
                repetitions=repetitions,
                mediane_s=mediane,
                min_s=minimum,
                max_s=maximum,
                code_de_retour=(
                    int(entree["code_de_retour"])
                    if entree.get("code_de_retour") is not None
                    else None
                ),
                code_stable=bool(entree["code_stable"]),
                etat=etat,
            )
        )

    _exiger(bool(mesures), f"{cible.name} ne porte aucune mesure")

    reste = tuple(
        {str(k): str(v) for k, v in x.items()}
        for x in (brut.get("reste_a_mesurer") or [])
    )
    # 🔴 Un protocole qui ne dit pas ce qui lui MANQUE se lit comme complet.
    _exiger(
        bool(reste),
        f"{cible.name} : `reste_a_mesurer` est vide. Ce n est pas « tout est "
        "mesure » : c est « personne n a dit ce qui manque », et un protocole "
        "muet sur ses manques se lit comme complet.",
    )
    for manque in reste:
        # ⚠ Un manque nomme desormais sa COMPOSANTE : dire « le residuel
        # manque » sans dire laquelle des trois laisserait croire que le temps
        # machine manque aussi, alors qu il est mesure.
        _exiger(
            manque.get("composante") in COMPOSANTES,
            f"{cible.name} : un manque nomme la composante "
            f"{manque.get('composante')!r}, hors du domaine ferme "
            f"({', '.join(COMPOSANTES)}). Dire qu une duree manque sans dire "
            "LAQUELLE de ses trois composantes manque laisse croire que les "
            "trois manquent.",
        )
        _exiger(
            manque.get("duree") in DUREES,
            f"{cible.name} : `reste_a_mesurer` nomme la duree "
            f"{manque.get('duree')!r}, hors du domaine ferme "
            f"({', '.join(DUREES)})",
        )
        _exiger(
            bool(manque.get("pourquoi")),
            f"{cible.name} : un manque sans raison. Dire qu une mesure manque "
            "sans dire pourquoi n aide personne a la produire.",
        )

    return Protocole(
        version=str(brut.get("protocole_version") or ""),
        terrain=str(brut.get("terrain") or ""),
        mesures=tuple(mesures),
        reste_a_mesurer=reste,
    )
