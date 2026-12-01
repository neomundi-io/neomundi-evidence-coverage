"""Les QUATRE niveaux, et le fait de ne jamais les confondre.

## 🔴 Pourquoi quatre, et pas un

« Analyser le reglement » designe quatre choses differentes, et les confondre
est la faute la plus couteuse de tout ce chantier : elle permet de dire
« 119 articles analyses » en ayant seulement constate qu ils existent.

| niveau | ce qu il etablit | reproductible ? | qui peut le produire |
|---|---|---|---|
| **1. inventaire** | l article EXISTE, intitule officiel | 🟢 oui | machine, octets du JO |
| **2. analyse** | N phrases normatives, par classe | 🟢 oui | machine, memes octets |
| **3. interpretation** | elles donnent telles exigences | 🔴 non | humain, revisable |
| **4. validation juridique** | un juriste a pris position | 🔴 non | juriste, c est un acte |

🔴 **Un niveau n implique jamais le suivant.** Un article inventorie n est pas
analyse ; un article analyse n est pas interprete ; une interpretation n est pas
une position juridique. Ce module rend les quatre decomptes **separement**, et
refuse d en deduire un.

## La cascade, et le chiffre qui dit ou est le travail

Le rapprochement des trois artefacts disponibles rend une cascade
**decroissante**, et l ecart entre deux marches est une file de travail
**nommee** -- pas un taux, une liste.

## 🔴 Et la file etroite est un PLANCHER, pas un total. Mesure.

La tentation est de prendre « porte une obligation d operateur » comme critere
d applicabilite. **Elle est fausse, et le texte le montre** :

| article | objet | phrases `operateur` | phrases `indetermine` |
|---|---|---|---|
| 10 | gouvernance des donnees | **0** | 6 |
| 11 | documentation technique | **0** | 5 |
| 12 | journalisation | **0** | 3 |
| 13 | transparence | **0** | 4 |
| 14 | controle humain | **0** | 6 |
| 15 | exactitude et robustesse | **0** | 8 |

Les six articles qui portent **le coeur des exigences haut risque** ne nomment
**aucun** operateur. Le reglement y ecrit *« High-risk AI systems shall... »*,
et c est l **article 16** qui attribue ces obligations au fournisseur.

🔴 **Consequence directe : `file_de_travail` est un PLANCHER.** Un article dont
les phrases sont `indetermine` peut tres bien nous concerner -- l attribution se
lit ailleurs. `file_de_travail_elargie` donne l autre borne, et les deux sont
rendues ensemble parce que publier la seule etroite ferait paraitre le travail
restant plus petit qu il n est.

⚠ Et aucune des deux n est un perimetre reglementaire : le perimetre depend du
PROFIL declare (role, categorie de systeme, dates), et il appartient au lot
`C03`.

## Ce que ce module ne fait pas

Il ne produit aucun des quatre niveaux. Il les **joint** et les **compte**, en
refusant tout rapprochement incomplet : un niveau qui ne couvrirait qu une
partie du corpus rendrait un taux sur un denominateur ampute.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

#: 🔴 Les quatre niveaux, domaine FERME et ORDONNE. L ordre est une cascade :
#: chaque niveau suppose le precedent, et aucun ne l implique.
NIVEAUX: tuple[str, ...] = (
    "inventaire",
    "analyse",
    "interpretation",
    "validation_juridique",
)


class NiveauxRefuses(Exception):
    """Un artefact de niveau est absent, ou ne couvre pas le corpus."""


@dataclass(frozen=True)
class EtatDArticle:
    """L etat d un article aux quatre niveaux."""

    numero: str
    #: Niveau 1 : toujours vrai pour un article de l inventaire.
    inventorie: bool
    #: Niveau 2 : l analyse mecanique a-t-elle pu porter sur son texte ?
    analyse: bool
    #: Niveau 3 : au moins une exigence atomique en a-t-elle ete tiree ?
    interprete: bool
    #: Niveau 4 : un juriste s est-il prononce ?
    valide_juridiquement: bool
    #: Nombre de phrases normatives adressees a un OPERATEUR.
    obligations_operateur: int
    #: Nombre de phrases normatives, toutes classes.
    phrases_normatives: int
    #: Identifiants d exigence tirees de cet article.
    exigences: tuple[str, ...]

    #: Nombre de phrases normatives dont le destinataire est INDETERMINE.
    phrases_indeterminees: int = 0

    @property
    def nous_concerne_et_n_est_pas_interprete(self) -> bool:
        """La file ETROITE : operateur nomme, et aucune exigence tiree.

        🔴 C est un PLANCHER. Les articles 10 a 15 portent le coeur des
        exigences haut risque et ne nomment aucun operateur -- le reglement y
        ecrit « High-risk AI systems shall... » et c est l article 16 qui
        attribue. Un article `indetermine` peut donc nous concerner.
        """
        return self.obligations_operateur > 0 and not self.interprete

    @property
    def porte_du_normatif_et_n_est_pas_interprete(self) -> bool:
        """La file ELARGIE : une phrase normative attribuable, et rien de tire.

        Elle retient l operateur nomme **et** l indetermine, parce que
        l indetermine est precisement ce dont l attribution se lit ailleurs.
        ⚠ Elle est une borne SUPERIEURE : elle retient aussi des articles que
        l article 16 n attribuera a personne.
        """
        return (
            self.obligations_operateur > 0 or self.phrases_indeterminees > 0
        ) and not self.interprete


@dataclass(frozen=True)
class Cascade:
    """Les quatre decomptes, separes, et ce qu ils ne disent pas."""

    corpus_id: str
    corpus_version: str
    articles: tuple[EtatDArticle, ...]

    @property
    def denominateur(self) -> int:
        return len(self.articles)

    def numerateur(self, niveau: str) -> int:
        """L effectif d un niveau, sans jamais le deduire d un autre."""
        if niveau not in NIVEAUX:
            msg = f"niveau {niveau!r} hors du domaine ferme ({', '.join(NIVEAUX)})"
            raise NiveauxRefuses(msg)
        champ = {
            "inventaire": "inventorie",
            "analyse": "analyse",
            "interpretation": "interprete",
            "validation_juridique": "valide_juridiquement",
        }[niveau]
        return sum(1 for a in self.articles if bool(getattr(a, champ)))

    @property
    def file_de_travail(self) -> tuple[EtatDArticle, ...]:
        """La file ETROITE -- un PLANCHER, voir le module."""
        return tuple(
            a for a in self.articles if a.nous_concerne_et_n_est_pas_interprete
        )

    @property
    def file_de_travail_elargie(self) -> tuple[EtatDArticle, ...]:
        """La file ELARGIE : operateur nomme OU destinataire indetermine."""
        return tuple(
            a for a in self.articles if a.porte_du_normatif_et_n_est_pas_interprete
        )

    @property
    def articles_a_obligation_d_operateur(self) -> tuple[EtatDArticle, ...]:
        return tuple(a for a in self.articles if a.obligations_operateur > 0)

    def decomptes(self) -> dict[str, Any]:
        """Les quatre marches, et la file. Chacune avec son denominateur."""
        return {
            "denominateur": self.denominateur,
            **{f"niveau_{i + 1}_{n}": self.numerateur(n) for i, n in enumerate(NIVEAUX)},
            "articles_a_obligation_d_operateur": len(
                self.articles_a_obligation_d_operateur
            ),
            # 🔴 Les DEUX bornes, ensemble. Publier la seule etroite ferait
            # paraitre le travail restant plus petit qu il n est.
            "file_de_travail_plancher": len(self.file_de_travail),
            "file_de_travail_elargie": len(self.file_de_travail_elargie),
            "phrases_normatives": sum(a.phrases_normatives for a in self.articles),
            "obligations_operateur": sum(
                a.obligations_operateur for a in self.articles
            ),
            "phrases_a_destinataire_indetermine": sum(
                a.phrases_indeterminees for a in self.articles
            ),
            "exigences_atomiques": sum(len(a.exigences) for a in self.articles),
        }


def _exiger(condition: bool, message: str) -> None:
    if not condition:
        raise NiveauxRefuses(message)


def _charger_json(racine: Path, nom: str, quoi: str) -> dict[str, Any]:
    cible = racine / nom
    _exiger(cible.is_file(), f"{quoi} absent : {cible}")
    charge: dict[str, Any] = json.loads(cible.read_text(encoding="utf-8"))
    return charge


def charger(racine: Path) -> Cascade:
    """Joindre les trois artefacts disponibles, et refuser tout trou.

    🔴 La COUVERTURE est verifiee pour chaque niveau AVANT tout decompte. Un
    artefact de niveau qui ne porterait que les articles deja traites rendrait
    un taux de 100 %, parfaitement coherent avec lui-meme et parfaitement faux.
    """
    inventaire = _charger_json(racine, "articles.json", "inventaire (niveau 1)")
    dispositions = _charger_json(racine, "dispositions.json", "analyse (niveau 2)")
    etat = _charger_json(racine, "analyse.json", "interpretation (niveau 3)")

    numeros = [str(a["numero"]) for a in inventaire["articles"]]
    _exiger(bool(numeros), "l inventaire ne porte aucun article")

    for nom, charge, cle in (
        ("dispositions.json", dispositions, "articles"),
        ("analyse.json", etat, "articles"),
    ):
        _exiger(
            str(charge.get("corpus_id")) == str(inventaire["corpus_id"])
            and str(charge.get("corpus_version"))
            == str(inventaire["corpus_version"]),
            f"{nom} decrit {charge.get('corpus_id')}@"
            f"{charge.get('corpus_version')}, l inventaire est "
            f"{inventaire['corpus_id']}@{inventaire['corpus_version']}",
        )
        presents = {str(x["numero"]) for x in charge[cle]}
        manquants = sorted(set(numeros) - presents, key=lambda s: (len(s), s))
        _exiger(
            not manquants,
            f"{nom} ne couvre pas l inventaire -- {len(manquants)} article(s) "
            f"absent(s) : {manquants[:12]}. Un denominateur reduit aux articles "
            "deja traites rendrait 100 %, et il serait faux.",
        )

    par_numero_disp = {str(x["numero"]): x for x in dispositions["articles"]}
    par_numero_etat = {str(x["numero"]): x for x in etat["articles"]}

    etats: list[EtatDArticle] = []
    for numero in numeros:
        disposition = par_numero_disp[numero]
        interpretation = par_numero_etat[numero]
        exigences = tuple(str(x) for x in (interpretation.get("exigences") or []))
        revue = str(interpretation.get("revue_juridique") or "")

        # 🔴 Le niveau 4 est VRAI seulement si la revue est declaree faite. Un
        # `not_reviewed` est un niveau 4 ABSENT, pas un niveau 4 neutre.
        valide = revue not in ("", "not_reviewed", "no_mapping_entry")

        etats.append(
            EtatDArticle(
                numero=numero,
                inventorie=True,
                analyse=str(disposition.get("analyse_mecanique")) == "faite",
                interprete=bool(exigences),
                valide_juridiquement=valide,
                obligations_operateur=int(
                    (disposition.get("par_classe") or {}).get("operateur") or 0
                ),
                phrases_normatives=int(disposition.get("phrases_normatives") or 0),
                exigences=exigences,
                phrases_indeterminees=int(
                    (disposition.get("par_classe") or {}).get("indetermine") or 0
                ),
            )
        )

    # Conservation : la cascade doit etre decroissante sur les trois premiers
    # niveaux. ⚠ Elle n a aucune raison mathematique de l etre -- un article
    # pourrait etre interprete sans avoir ete analyse mecaniquement. Si elle
    # cesse de l etre, c est un fait a REGARDER, pas une erreur a taire : le
    # controle ci-dessous ne refuse donc pas, il expose.
    cascade = Cascade(
        corpus_id=str(inventaire["corpus_id"]),
        corpus_version=str(inventaire["corpus_version"]),
        articles=tuple(etats),
    )
    _exiger(
        cascade.numerateur("inventaire") == cascade.denominateur,
        "un article de l inventaire ne se declare pas inventorie -- "
        "contradiction du niveau 1",
    )
    return cascade


def interpretes_sans_analyse(cascade: Cascade) -> tuple[str, ...]:
    """Les articles interpretes SANS avoir ete analyses mecaniquement.

    🔴 Ce n est pas une erreur, et c est pourquoi cette fonction existe plutot
    qu une assertion. Les trente exigences du referentiel ont ete tirees a la
    main, avant toute extraction mecanique : un article insere par l acte
    modificatif peut donc etre interprete sans que l extraction sur l acte de
    base ait pu le voir.

    Ce que la liste dit : ces interpretations ne sont **pas appuyees** par
    l analyse de niveau 2. C est une information utile a un relecteur, pas un
    defaut a cacher.
    """
    return tuple(a.numero for a in cascade.articles if a.interprete and not a.analyse)
