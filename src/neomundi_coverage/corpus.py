"""Le corpus reglementaire, lu -- et le DENOMINATEUR de l axe d exhaustivite.

## 🔴 Ce que ce module donne, et pourquoi il n en donne pas plus

Il donne **le denominateur** : combien d articles et d annexes le corpus
versionne porte, lesquels, et d ou chacun vient. Rien d autre.

Il ne donne **aucun numerateur**. « Combien d articles avons-nous analyses »
est un etat qui depend de notre travail, pas du texte, et il vit dans un
artefact **declare** -- pas dans un fichier engendre depuis le Journal
officiel. Les melanger ferait passer notre avancement pour une propriete de la
loi.

## Les invariants, et pourquoi ils sont verifies a la lecture

Un inventaire dont les decomptes ne s accordent pas avec ses propres listes
est **pire qu absent** : il porte un chiffre qui se lit comme une mesure. Le
chargement refuse donc quand :

| invariant | ce qu il empeche |
|---|---|
| decomptes == longueur des listes | un decompte recopie a la main qui a cesse de suivre |
| aucun numero d article en double | un article compte deux fois, et un taux gonfle |
| articles consolides == base + inseres | une addition qui ne se conserve pas |
| annexes consolidees == base + ajoutees | la meme, cote annexes |
| toute origine dans un domaine ferme | une provenance inventee qui echappe au tri |

🔴 C est la meme discipline que les six decomptes de la couche 3 : un total qui
ne se reconstitue pas de ses parts n est pas un total.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

#: Domaine FERME des origines. Une disposition vient du texte de base, ou d un
#: acte qui l a modifie -- jamais de nulle part.
ORIGINES: tuple[str, ...] = (
    "acte_de_base",
    "insere_par_2026_1744",
    "ajoute_par_2026_1744",
)


class CorpusRefuse(Exception):
    """L inventaire est absent, incoherent, ou ne porte pas ce qu il annonce."""


@dataclass(frozen=True)
class Corpus:
    """Un corpus reglementaire versionne, et son denominateur."""

    corpus_id: str
    corpus_version: str
    articles: tuple[dict[str, Any], ...]
    annexes: tuple[dict[str, Any], ...]
    amendements: tuple[dict[str, Any], ...]
    sources: tuple[dict[str, Any], ...]

    @property
    def denominateur_articles(self) -> int:
        """🔴 Le denominateur de l axe d exhaustivite, cote articles.

        Il compte **tout** le corpus consolide -- definitions, dispositions
        institutionnelles et articles hors du perimetre NeoMundi compris. Un
        denominateur restreint a ce qui nous concerne rendrait un taux
        flatteur et faux : c est la raison d etre de cette couche.
        """
        return len(self.articles)

    @property
    def denominateur_annexes(self) -> int:
        return len(self.annexes)

    def article(self, numero: str) -> dict[str, Any]:
        """Un article par son numero, ou un refus qui le nomme."""
        for entree in self.articles:
            if str(entree["numero"]) == numero:
                return entree
        msg = (
            f"article {numero!r} absent du corpus {self.corpus_id}@"
            f"{self.corpus_version} -- il en porte {len(self.articles)}"
        )
        raise CorpusRefuse(msg)

    def par_origine(self, origine: str) -> tuple[dict[str, Any], ...]:
        if origine not in ORIGINES:
            msg = f"origine {origine!r} hors du domaine ferme ({', '.join(ORIGINES)})"
            raise CorpusRefuse(msg)
        return tuple(a for a in self.articles if a["origine"] == origine)


def _exiger(condition: bool, message: str) -> None:
    if not condition:
        raise CorpusRefuse(message)


def charger(racine: Path) -> Corpus:
    """Charger un inventaire de corpus, et refuser s il ne se conserve pas."""
    cible = racine / "articles.json"
    if not cible.is_file():
        msg = f"inventaire de corpus absent : {cible}"
        raise CorpusRefuse(msg)

    brut = json.loads(cible.read_text(encoding="utf-8"))
    articles = list(brut.get("articles") or [])
    annexes = list(brut.get("annexes") or [])
    decomptes = dict(brut.get("decomptes") or {})

    _exiger(bool(articles), f"{cible.name} ne porte aucun article")
    _exiger(bool(annexes), f"{cible.name} ne porte aucune annexe")

    # 🔴 Les decomptes declares DOIVENT se reconstituer des listes. Un
    # inventaire qui annonce 119 articles et en porte 113 publierait un
    # denominateur faux, et un denominateur faux fausse tout taux au-dessus.
    attendus = {
        "articles_corpus_consolide": len(articles),
        "annexes_corpus_consolide": len(annexes),
        "items_d_amendement": len(brut.get("amendements") or []),
    }
    for cle, valeur in attendus.items():
        declare = decomptes.get(cle)
        _exiger(
            declare == valeur,
            f"{cible.name} : {cle} declare {declare}, les listes en portent {valeur}",
        )

    # Conservation : le consolide est exactement la somme de ses parts.
    base = [a for a in articles if a["origine"] == "acte_de_base"]
    inseres = [a for a in articles if a["origine"] == "insere_par_2026_1744"]
    _exiger(
        len(base) + len(inseres) == len(articles),
        f"{cible.name} : {len(articles)} articles, dont {len(base)} de base et "
        f"{len(inseres)} inseres -- la somme ne se conserve pas, une origine "
        "inattendue est entree",
    )
    _exiger(
        decomptes.get("articles_acte_de_base") == len(base),
        f"{cible.name} : articles_acte_de_base declare "
        f"{decomptes.get('articles_acte_de_base')}, la liste en porte {len(base)}",
    )
    _exiger(
        decomptes.get("articles_inseres") == len(inseres),
        f"{cible.name} : articles_inseres declare "
        f"{decomptes.get('articles_inseres')}, la liste en porte {len(inseres)}",
    )

    # Aucun doublon : un article compte deux fois gonfle le denominateur.
    numeros = [str(a["numero"]) for a in articles]
    doublons = sorted({n for n in numeros if numeros.count(n) > 1})
    _exiger(not doublons, f"{cible.name} : numeros d article en double -- {doublons}")

    # Domaine ferme des origines, articles ET annexes.
    for entree in [*articles, *annexes]:
        origine = str(entree.get("origine"))
        _exiger(
            origine in ORIGINES,
            f"{cible.name} : origine {origine!r} hors du domaine ferme pour "
            f"{entree.get('eli_id')!r}",
        )

    # Tout article porte un intitule officiel non vide : un inventaire qui en
    # perd un le rend invisible au lecteur tout en le comptant.
    muets = [
        str(a["eli_id"]) for a in [*articles, *annexes] if not a.get("intitule_officiel")
    ]
    _exiger(not muets, f"{cible.name} : dispositions sans intitule officiel -- {muets}")

    return Corpus(
        corpus_id=str(brut["corpus_id"]),
        corpus_version=str(brut["corpus_version"]),
        articles=tuple(articles),
        annexes=tuple(annexes),
        amendements=tuple(brut.get("amendements") or []),
        sources=tuple(brut.get("sources") or []),
    )
