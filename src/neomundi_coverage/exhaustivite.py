"""L axe 1 — exhaustivite de l ANALYSE. Articles analyses / articles du corpus.

## 🔴 Ce que cet axe mesure, et les trois choses qu il ne mesure pas

Il mesure **jusqu ou nous avons regarde**. Rien d autre.

| il ne mesure pas | pourquoi la confusion serait grave |
|---|---|
| la **conformite** | un article analyse n est pas un article respecte |
| la **contribution** NeoMundi | c est l axe 2, et son denominateur est tout autre |
| l **economie** realisee | c est l axe 3 ; le deduire d un taux d articles serait une faute |

🔴 **Les trois axes ne s additionnent jamais et aucun ne se deduit d un autre.**
Cette phrase est dans le plan directeur, et ce module existe pour qu elle tienne
dans le code et pas seulement en prose.

## Pourquoi le numerateur et le denominateur sortent TOUJOURS avec le taux

Un pourcentage se recopie ; ses deux termes, non. « 14 % » dans une diapositive
ne dit pas si le denominateur etait 119 ou 17, et c est exactement la difference
entre un constat et une affirmation. `Axe` porte donc les trois, et le taux
seul n est jamais rendu.

## Denominateur zero

🔴 Un taux sur un denominateur nul n est pas `0 %` : il est **non calculable**,
et `Axe.taux` vaut alors `None`. Rendre `0.0` ferait lire « rien n est analyse »
la ou il faut lire « la question ne se pose pas ».
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .corpus import Corpus

#: 🔴 Domaine FERME des etats d analyse, et il n en porte que DEUX. Un
#: vocabulaire qui prevoirait des etats vides -- « examine et hors perimetre »,
#: par exemple -- laisserait croire que le travail est partiellement fait. Ces
#: qualifications appartiennent au lot C03.
ETATS: tuple[str, ...] = (
    "exigences_extraites",
    "non_analyse",
)

#: Les etats qui comptent au NUMERATEUR de l axe 1.
ETATS_ANALYSES: tuple[str, ...] = ("exigences_extraites",)


class AnalyseRefusee(Exception):
    """L etat d analyse est absent, incomplet, ou ne se rapproche pas du corpus."""


@dataclass(frozen=True)
class Axe:
    """Un axe de mesure, avec ses deux termes VISIBLES et ce qu il signifie."""

    #: Ce que l axe mesure, en une phrase. Porte avec la valeur, a dessein :
    #: un nombre qui voyage sans sa definition finit par en recevoir une autre.
    signifie: str
    numerateur: int
    denominateur: int

    @property
    def taux(self) -> float | None:
        """Le taux, ou `None` quand il n est pas CALCULABLE.

        🔴 Jamais `0.0` sur un denominateur nul : ce serait lire « rien n est
        analyse » la ou il faut lire « la question ne se pose pas ».
        """
        if self.denominateur == 0:
            return None
        return self.numerateur / self.denominateur

    @property
    def calculable(self) -> bool:
        return self.denominateur != 0

    def __post_init__(self) -> None:
        if self.numerateur < 0 or self.denominateur < 0:
            msg = (
                f"effectifs negatifs : {self.numerateur}/{self.denominateur} -- "
                "un effectif se compte, il ne se calcule pas"
            )
            raise AnalyseRefusee(msg)
        if self.numerateur > self.denominateur:
            # 🔴 Le seul garde-fou qui attrape un double compte. Un numerateur
            # au-dessus de son denominateur est la signature d un element
            # compte deux fois, et il rendrait un taux superieur a 100 %.
            msg = (
                f"numerateur {self.numerateur} au-dessus du denominateur "
                f"{self.denominateur} -- un element est compte deux fois"
            )
            raise AnalyseRefusee(msg)


@dataclass(frozen=True)
class Exhaustivite:
    """L axe 1 d un corpus, et de quoi le relire sans nous croire."""

    corpus_id: str
    corpus_version: str
    articles: Axe
    #: Le nombre d exigences atomiques extraites. ⚠ Ce n est PAS un numerateur
    #: d axe : 30 exigences sur 17 articles ne font pas « 30/119 ». L axe 1
    #: compte des ARTICLES.
    exigences_atomiques: int
    #: Par etat, le nombre d articles. La somme doit faire le denominateur.
    par_etat: dict[str, int]
    #: Provenance du jugement : quel referentiel, a quel commit.
    provenance: dict[str, Any]
    #: 🔴 Le statut de relecture juridique, agrege. `not_reviewed` partout
    #: signifie qu aucune interpretation n engage personne.
    revues_juridiques: dict[str, int]


def _exiger(condition: bool, message: str) -> None:
    if not condition:
        raise AnalyseRefusee(message)


def charger(racine: Path, corpus: Corpus) -> Exhaustivite:
    """Joindre l etat d analyse au corpus, et refuser s ils ne se rapprochent pas.

    🔴 L ordre des controles compte. La COUVERTURE du corpus est verifiee
    **avant** tout decompte : un etat d analyse qui ne porterait que les
    articles analyses rendrait `17/17`, soit 100 %, et le chiffre serait
    parfaitement faux tout en etant parfaitement coherent avec lui-meme.
    """
    cible = racine / "analyse.json"
    if not cible.is_file():
        msg = (
            f"etat d analyse absent : {cible}. Le denominateur existe, le "
            "numerateur n est pas etabli -- et un axe sans numerateur ne se "
            "calcule pas, il se declare absent."
        )
        raise AnalyseRefusee(msg)

    brut = json.loads(cible.read_text(encoding="utf-8"))
    lignes = list(brut.get("articles") or [])
    _exiger(bool(lignes), f"{cible.name} ne porte aucune ligne")

    _exiger(
        str(brut.get("corpus_id")) == corpus.corpus_id
        and str(brut.get("corpus_version")) == corpus.corpus_version,
        f"{cible.name} decrit {brut.get('corpus_id')}@{brut.get('corpus_version')}, "
        f"le corpus charge est {corpus.corpus_id}@{corpus.corpus_version}",
    )

    # 🔴 LE CONTROLE QUI COMPTE LE PLUS, et il vient en premier.
    attendus = {str(a["numero"]) for a in corpus.articles}
    presents = {str(x["numero"]) for x in lignes}
    manquants = sorted(attendus - presents, key=lambda s: (len(s), s))
    _exiger(
        not manquants,
        f"{cible.name} ne couvre pas tout le corpus -- {len(manquants)} article(s) "
        f"sans etat d analyse : {manquants[:12]}. Un denominateur reduit aux "
        "articles deja analyses rendrait 100 %, et il serait faux.",
    )
    etrangers = sorted(presents - attendus, key=lambda s: (len(s), s))
    _exiger(
        not etrangers,
        f"{cible.name} porte des articles absents du corpus : {etrangers[:12]}",
    )
    _exiger(
        len(lignes) == len(presents),
        f"{cible.name} porte des numeros d article en double",
    )

    par_etat: dict[str, int] = dict.fromkeys(ETATS, 0)
    revues: dict[str, int] = {}
    for ligne in lignes:
        etat = str(ligne.get("etat_analyse"))
        _exiger(
            etat in ETATS,
            f"{cible.name} : etat {etat!r} hors du domaine ferme "
            f"({', '.join(ETATS)}) pour l article {ligne.get('numero')}",
        )
        par_etat[etat] += 1
        revue = str(ligne.get("revue_juridique") or "absent")
        revues[revue] = revues.get(revue, 0) + 1

    # Conservation : la somme des etats est le denominateur, sans reste.
    _exiger(
        sum(par_etat.values()) == len(lignes),
        f"{cible.name} : la somme des etats ({sum(par_etat.values())}) n est pas "
        f"le nombre d articles ({len(lignes)})",
    )

    numerateur = sum(par_etat[etat] for etat in ETATS_ANALYSES)
    exigences = sum(len(ligne.get("exigences") or []) for ligne in lignes)

    # Un article compte `exigences_extraites` sans porter d exigence serait un
    # numerateur gonfle d un article vide.
    vides = [
        str(ligne["numero"])
        for ligne in lignes
        if ligne.get("etat_analyse") == "exigences_extraites"
        and not (ligne.get("exigences") or [])
    ]
    _exiger(
        not vides,
        f"{cible.name} : articles declares analyses sans aucune exigence -- {vides}",
    )

    return Exhaustivite(
        corpus_id=corpus.corpus_id,
        corpus_version=corpus.corpus_version,
        articles=Axe(
            signifie=(
                "articles du corpus dont au moins une exigence atomique a ete "
                "extraite et sourcee / articles du corpus versionne. 🔴 Ce n est "
                "NI un taux de conformite, NI un taux de contribution NeoMundi."
            ),
            numerateur=numerateur,
            denominateur=len(lignes),
        ),
        exigences_atomiques=exigences,
        par_etat=par_etat,
        provenance=dict(brut.get("provenance") or {}),
        revues_juridiques=revues,
    )
