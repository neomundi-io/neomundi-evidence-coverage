"""Le rapprochement exigence ↔ capacite, et l axe 2 qui vaut ZERO.

## 🔴 Preparer n est pas presumer, et le chargeur le tient

Ce module charge la **structure** du rapprochement et refuse tout ce qui
ressemblerait a une couverture :

| refus | pourquoi |
|---|---|
| un **niveau de couverture** | il est a la couche 3, qui le calcule sur des OBSERVATIONS |
| une exigence **inconnue** de l analyse | rapprochement et interpretation divergeraient |
| une capacite inconnue du registre | une correspondance vers rien |
| une capacite **sans temoin** | 🔴 ce que le registre ne compte pas ne peut rien porter |
| un etat hors du domaine declare | le domaine n a qu une valeur a ce jour : `non_evalue` |

## L axe 2, et pourquoi son zero est utile

**Contribution documentaire = exigences applicables avec contribution etablie /
exigences applicables.**

Aujourd hui le numerateur vaut **zero** : aucune correspondance n est instruite.
Le denominateur vaut le nombre d exigences du squelette.

⚠ **Et ce denominateur n est PAS celui du reglement.** Il compte les exigences
deja **tirees** -- trente --, pas celles que le reglement porte. L axe 2 mesure
donc « ou en est le rapprochement de ce qui a ete interprete », et l axe 1 dit
quelle part du corpus a ete interpretee. Les lire ensemble est obligatoire ;
publier l axe 2 seul laisserait croire que son denominateur est le reglement.

🔴 Un zero au numerateur n est pas un echec a cacher : c est l etat exact du
chantier, et il est la seule base honnete pour la suite.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from .registre_capacites import RegistreConsomme

#: 🔴 Les etats declares, et il n y en a qu UN a ce jour. Un vocabulaire qui
#: prevoirait « couvert » ou « partiellement couvert » laisserait croire que le
#: travail est commence. Ces valeurs arriveront avec `C03`, et le domaine
#: recevra alors sa version suivante.
ETATS: tuple[str, ...] = ("non_evalue",)

#: 🔴 Les cinq niveaux de la couche 3, nommes ici UNIQUEMENT pour etre refuses.
#:
#: ⚠ Ils ne sont pas retapes : ils sont LUS du contrat L3 par `contrat_l3`, et
#: ce module ne les connait que par lui. Un test par arbre syntaxique verifie
#: qu aucun module ne les ecrit en dur.
def _niveaux_interdits() -> frozenset[str]:
    from .contrat_l3 import charger as charger_contrat

    return frozenset(charger_contrat().niveaux)


class CorrespondancesRefusees(Exception):
    """Le squelette est absent, incoherent, ou presume une couverture."""


@dataclass(frozen=True)
class Ligne:
    """Une ligne de rapprochement : une exigence, son etat, ses candidates."""

    exigence: str
    article: str
    etat: str
    capacites_candidates: tuple[str, ...]


@dataclass(frozen=True)
class Axe2:
    """L axe 2, avec ses deux termes et ce que son denominateur N EST PAS."""

    signifie: str
    numerateur: int
    denominateur: int
    #: 🔴 Le rappel qui doit voyager avec le chiffre.
    denominateur_n_est_pas: str

    @property
    def taux(self) -> float | None:
        if self.denominateur == 0:
            return None
        return self.numerateur / self.denominateur


@dataclass(frozen=True)
class Rapprochement:
    """Le squelette charge, et l axe qu il permet de calculer."""

    corpus_id: str
    corpus_version: str
    version: str
    lignes: tuple[Ligne, ...]

    @property
    def axe_2(self) -> Axe2:
        return Axe2(
            signifie=(
                "exigences dont le rapprochement exigence ↔ capacite est "
                "INSTRUIT / exigences du squelette. 🔴 Ce n est NI un taux de "
                "couverture documentaire, NI un taux de conformite."
            ),
            numerateur=sum(1 for x in self.lignes if x.etat != "non_evalue"),
            denominateur=len(self.lignes),
            denominateur_n_est_pas=(
                "le nombre d exigences du reglement. Il compte les exigences "
                "deja TIREES (niveau 3 de la cascade), et l axe 1 dit quelle "
                "part du corpus a ete interpretee -- 17 articles sur 119."
            ),
        )


def _exiger(condition: bool, message: str) -> None:
    if not condition:
        raise CorrespondancesRefusees(message)


def charger(
    racine: Path, etat_danalyse: Path, registre: RegistreConsomme
) -> Rapprochement:
    """Charger le squelette, et refuser toute presomption de couverture."""
    cible = racine / "correspondances.json"
    _exiger(cible.is_file(), f"squelette de correspondances absent : {cible}")
    brut = json.loads(cible.read_text(encoding="utf-8"))

    etat = json.loads(
        (etat_danalyse / "analyse.json").read_text(encoding="utf-8")
    )
    connues = {
        str(e)
        for article in etat["articles"]
        for e in (article.get("exigences") or [])
    }
    # 🔴 Les deux ensembles viennent du registre CANONIQUE, consomme. La
    # regle de comptabilisation n est pas redefinie ici : une capacite compte
    # si et seulement si le registre lui a trouve un temoin.
    comptabilisees = registre.comptabilisees
    toutes_capacites = registre.toutes
    interdits = _niveaux_interdits()

    lignes: list[Ligne] = []
    vues: list[str] = []
    for entree in brut.get("correspondances") or []:
        exigence = str(entree.get("exigence") or "")
        _exiger(bool(exigence), f"{cible.name} : une ligne sans exigence")
        vues.append(exigence)

        _exiger(
            exigence in connues,
            f"{cible.name} : l exigence {exigence!r} est inconnue de l etat "
            f"d analyse ({len(connues)} exigences tirees). Le rapprochement et "
            "l interpretation parleraient de deux choses.",
        )

        etat_ligne = str(entree.get("etat"))
        _exiger(
            etat_ligne in ETATS,
            f"{cible.name} : etat {etat_ligne!r} hors du domaine declare "
            f"({', '.join(ETATS)}) pour {exigence}",
        )

        # 🔴 LA PORTE DU LOT : aucune ligne ne porte de niveau de couverture,
        # sous quelque cle que ce soit.
        texte = json.dumps(entree, ensure_ascii=False)
        for niveau in interdits:
            _exiger(
                niveau not in texte,
                f"{cible.name} : la ligne {exigence} porte le niveau "
                f"{niveau!r}. Les cinq niveaux appartiennent a la couche 3, qui "
                "les calcule sur des observations -- les ecrire ici serait "
                "trancher la couverture sans l avoir instruite.",
            )

        candidates = tuple(str(x) for x in (entree.get("capacites_candidates") or []))
        for capacite in candidates:
            _exiger(
                capacite in toutes_capacites,
                f"{cible.name} : la ligne {exigence} cite la capacite "
                f"{capacite!r}, inconnue du registre canonique",
            )
            # 🔴 Une capacite que `C02` ne comptabilise pas -- faute de temoin --
            # ne peut pas porter une correspondance. Sinon le rapprochement
            # s appuierait sur une capacite dont rien n etablit l existence.
            _exiger(
                capacite in comptabilisees,
                f"{cible.name} : la ligne {exigence} cite la capacite "
                f"{capacite!r}, qui est DECLAREE mais SANS TEMOIN. Une capacite "
                "non comptabilisee ne peut pas porter une correspondance.",
            )

        lignes.append(
            Ligne(
                exigence=exigence,
                article=str(entree.get("article") or ""),
                etat=etat_ligne,
                capacites_candidates=candidates,
            )
        )

    _exiger(bool(lignes), f"{cible.name} ne porte aucune ligne")
    doublons = sorted({x for x in vues if vues.count(x) > 1})
    _exiger(
        not doublons,
        f"{cible.name} : exigences en double -- {doublons}. Une exigence "
        "rapprochee deux fois gonflerait le denominateur de l axe 2.",
    )

    # Toute exigence tiree doit avoir sa ligne : une exigence absente du
    # squelette disparaitrait du denominateur.
    manquantes = sorted(connues - set(vues))
    _exiger(
        not manquantes,
        f"{cible.name} ne couvre pas toutes les exigences tirees -- "
        f"{manquantes}. Une exigence absente du squelette disparaitrait du "
        "denominateur de l axe 2.",
    )

    return Rapprochement(
        corpus_id=str(brut["corpus_id"]),
        corpus_version=str(brut["corpus_version"]),
        version=str(brut.get("correspondances_version") or ""),
        lignes=tuple(lignes),
    )
