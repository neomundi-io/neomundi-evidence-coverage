"""L applicabilite par PROFIL -- le denominateur de l axe 2.

## 🔴 Ce que l applicabilite est, et les trois pieges qu elle tend

« Quelles exigences concernent ce client » depend de **trois** choses, et pas
d une : son **role** (fournisseur, deployeur, importateur...), la **categorie**
de son systeme (annexe III haut risque, annexe I haut risque, modele a usage
general...), et la **date** a laquelle on se place.

| piege | ce qu il produit |
|---|---|
| ne regarder que le role | un deployeur se verrait appliquer les obligations du fournisseur |
| ne regarder que la categorie | l annexe I echoit **huit mois** apres l annexe III |
| exclure l inconnu | 🔴 l exigence quitterait le denominateur, et le taux monterait |

## 🔴 L applicabilite INDETERMINEE est comptee a part, jamais fondue

Le plan directeur l ecrit : *applicabilite inconnue separee, jamais exclue
silencieusement*. Ce module la rend donc comme un **troisieme** effectif, a cote
des applicables et des non-applicables.

⚠ Fondre l indeterminee dans les non-applicables ferait monter le taux de
contribution ; la fondre dans les applicables le ferait baisser. Les deux
seraient faux, et dans des sens opposes -- c est pourquoi elle reste seule.

## Ce que ce module N etablit PAS

🔴 **Il ne dit pas ce que NeoMundi couvre.** Il dit quelles exigences composent
le perimetre d un profil. La contribution est l affaire des correspondances.

🔴 **Et il ne dit rien de la conformite.** Une exigence applicable n est ni
respectee ni violee : elle est dans le perimetre, et c est tout.

⚠ **Il ne porte aucune condition autre que role, categorie et date**, parce que
le referentiel n en porte pas. L article 6 de 2026/1744 a introduit des
conditions de qualification et l article 17 une proportionnalite a la TAILLE du
fournisseur : ces dimensions manquent, et leur absence est une lacune du
referentiel, pas une absence de condition.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

#: 🔴 Domaine FERME des statuts d applicabilite, et il en porte CINQ.
#:
#: `applicabilite_indeterminee` n est pas un echec du calcul : c est le
#: resultat juste quand le referentiel declare une categorie sans date. Il est
#: compte a part et n entre dans aucun autre effectif.
STATUTS: tuple[str, ...] = (
    "applicable",
    "pas_encore_applicable",
    "hors_role",
    "hors_categorie",
    "applicabilite_indeterminee",
)

#: Les statuts qui entrent au DENOMINATEUR de l axe 2.
#:
#: ⚠ `pas_encore_applicable` n y entre PAS : une obligation dont l echeance
#: n est pas atteinte ne fait pas partie du perimetre d aujourd hui. Elle est
#: comptee, nommee, et exclue du denominateur -- ce qui n est pas la meme chose
#: qu etre oubliee.
STATUTS_AU_DENOMINATEUR: tuple[str, ...] = ("applicable",)


class ApplicabiliteRefusee(Exception):
    """L extraction est absente, incoherente, ou le profil sort du vocabulaire."""


@dataclass(frozen=True)
class Profil:
    """Un profil reglementaire : un role, une categorie, une date.

    🔴 Les trois sont OBLIGATOIRES. Un profil sans date serait un profil hors du
    temps, et le reglement est echelonne sur quatre ans.
    """

    role: str
    categorie: str
    a_la_date: date

    def __str__(self) -> str:
        return f"{self.role} / {self.categorie} / {self.a_la_date.isoformat()}"


@dataclass(frozen=True)
class LigneDApplicabilite:
    """Une exigence, son statut pour un profil, et la raison de ce statut."""

    exigence: str
    article: str
    annexe: str | None
    statut: str
    raison: str
    besoin_de_preuve: str

    @property
    def au_denominateur(self) -> bool:
        return self.statut in STATUTS_AU_DENOMINATEUR


@dataclass(frozen=True)
class Perimetre:
    """Le perimetre d un profil, avec ses effectifs SEPARES."""

    profil: Profil
    corpus_id: str
    corpus_version: str
    lignes: tuple[LigneDApplicabilite, ...]

    @property
    def applicables(self) -> tuple[LigneDApplicabilite, ...]:
        return tuple(x for x in self.lignes if x.au_denominateur)

    @property
    def indeterminees(self) -> tuple[LigneDApplicabilite, ...]:
        """🔴 Comptees a part, jamais fondues dans un autre effectif."""
        return tuple(
            x for x in self.lignes if x.statut == "applicabilite_indeterminee"
        )

    @property
    def denominateur_axe_2(self) -> int:
        """Le denominateur de la contribution documentaire, pour CE profil."""
        return len(self.applicables)

    def decomptes(self) -> dict[str, Any]:
        """Les effectifs par statut, et ils se conservent."""
        par_statut = dict.fromkeys(STATUTS, 0)
        for ligne in self.lignes:
            par_statut[ligne.statut] += 1
        return {
            "profil": str(self.profil),
            "exigences_du_referentiel": len(self.lignes),
            "par_statut": par_statut,
            "denominateur_axe_2": self.denominateur_axe_2,
            # 🔴 Rendu a cote du denominateur, a dessein : un lecteur qui voit
            # le denominateur doit voir du meme coup combien d exigences n ont
            # pas pu etre tranchees.
            "applicabilite_indeterminee": len(self.indeterminees),
        }


def _exiger(condition: bool, message: str) -> None:
    if not condition:
        raise ApplicabiliteRefusee(message)


@dataclass(frozen=True)
class Exigences:
    """Les exigences extraites, et le vocabulaire ferme qui les accompagne."""

    corpus_id: str
    corpus_version: str
    roles: tuple[str, ...]
    categories: tuple[str, ...]
    lignes: tuple[dict[str, Any], ...]
    provenance: dict[str, Any]

    def profil(self, role: str, categorie: str, a_la_date: date) -> Profil:
        """Construire un profil, ou refuser s il sort du vocabulaire ferme."""
        _exiger(
            role in self.roles,
            f"role {role!r} hors du vocabulaire ferme ({', '.join(self.roles)})",
        )
        _exiger(
            categorie in self.categories,
            f"categorie {categorie!r} hors du vocabulaire ferme "
            f"({', '.join(self.categories)})",
        )
        return Profil(role=role, categorie=categorie, a_la_date=a_la_date)


def charger(racine: Path) -> Exigences:
    """Charger l extraction des exigences, et refuser si elle ne se tient pas."""
    cible = racine / "exigences.json"
    _exiger(
        cible.is_file(),
        f"extraction des exigences absente : {cible}. L applicabilite ne se "
        "calcule pas sans elle -- et elle se declare absente plutot que nulle.",
    )
    brut = json.loads(cible.read_text(encoding="utf-8"))
    lignes = list(brut.get("exigences") or [])
    _exiger(bool(lignes), f"{cible.name} ne porte aucune exigence")

    vocabulaire = brut.get("vocabulaire_ferme") or {}
    roles = tuple(str(r) for r in (vocabulaire.get("roles") or []))
    categories = tuple(str(c) for c in (vocabulaire.get("categories") or []))
    _exiger(bool(roles) and bool(categories), f"{cible.name} : vocabulaire vide")

    identifiants = [str(x["exigence"]) for x in lignes]
    doublons = sorted({i for i in identifiants if identifiants.count(i) > 1})
    _exiger(
        not doublons,
        f"{cible.name} : exigences en double -- {doublons}. Une exigence comptee "
        "deux fois gonflerait le denominateur de l axe 2.",
    )

    for ligne in lignes:
        hors = [r for r in ligne["roles"] if r not in roles]
        _exiger(
            not hors,
            f"{ligne['exigence']} : roles hors du vocabulaire ferme -- {hors}",
        )
        hors = [c for c in ligne["categories"] if c not in categories]
        _exiger(
            not hors,
            f"{ligne['exigence']} : categories hors du vocabulaire ferme -- {hors}",
        )
        _exiger(
            bool(str(ligne.get("besoin_de_preuve") or "").strip()),
            f"{ligne['exigence']} : besoin de preuve vide. Aucune couverture ne "
            "peut etre evaluee contre un besoin qui n est pas enonce.",
        )

    return Exigences(
        corpus_id=str(brut["corpus_id"]),
        corpus_version=str(brut["corpus_version"]),
        roles=roles,
        categories=categories,
        lignes=tuple(lignes),
        provenance=dict(brut.get("provenance") or {}),
    )


def perimetre(exigences: Exigences, profil: Profil) -> Perimetre:
    """Le perimetre d un profil : CHAQUE exigence recoit un statut et une raison.

    🔴 L ordre des controles compte, et il n est pas arbitraire.

    Le role est examine AVANT la categorie, et la categorie AVANT la date.
    Inverser role et categorie rendrait `hors_categorie` pour une exigence qui
    ne concerne deja pas le role -- une raison vraie mais non pertinente, qui
    ferait croire qu un changement de categorie la rendrait applicable.
    """
    lignes: list[LigneDApplicabilite] = []
    for entree in exigences.lignes:
        identifiant = str(entree["exigence"])
        article = str(entree["article"])
        annexe = entree.get("annexe")
        besoin = str(entree["besoin_de_preuve"])

        # ⚠ Les cinq valeurs sont liees EXPLICITEMENT par defaut. Capturer les
        # variables de boucle par fermeture serait une liaison TARDIVE : sans
        # danger ici parce que l appel est immediat, mais la propriete se perd
        # au premier deplacement de code, et le defaut serait alors muet.
        def ligne(
            statut: str,
            raison: str,
            _exigence: str = identifiant,
            _article: str = article,
            _annexe: str | None = str(annexe) if annexe else None,
            _besoin: str = besoin,
        ) -> LigneDApplicabilite:
            return LigneDApplicabilite(
                exigence=_exigence,
                article=_article,
                annexe=_annexe,
                statut=statut,
                raison=raison,
                besoin_de_preuve=_besoin,
            )

        if profil.role not in entree["roles"]:
            lignes.append(
                ligne(
                    "hors_role",
                    f"l exigence vise {', '.join(entree['roles'])} ; le profil "
                    f"declare {profil.role}",
                )
            )
            continue

        if profil.categorie not in entree["categories"]:
            lignes.append(
                ligne(
                    "hors_categorie",
                    f"l exigence vise {', '.join(entree['categories'])} ; le "
                    f"profil declare {profil.categorie}",
                )
            )
            continue

        echeance = (entree.get("applicable_depuis") or {}).get(profil.categorie)
        if not echeance:
            # 🔴 Une categorie declaree SANS date. On ne comble JAMAIS par une
            # date voisine : l annexe I echoit huit mois apres l annexe III, et
            # un emprunt de date avancerait une obligation de huit mois.
            lignes.append(
                ligne(
                    "applicabilite_indeterminee",
                    f"le referentiel declare la categorie {profil.categorie} sans "
                    "date d applicabilite. Elle n est PAS comblee par une date "
                    "voisine, et l exigence est comptee a part.",
                )
            )
            continue

        try:
            jour = date.fromisoformat(str(echeance))
        except ValueError:
            lignes.append(
                ligne(
                    "applicabilite_indeterminee",
                    f"date d applicabilite illisible : {echeance!r}",
                )
            )
            continue

        if profil.a_la_date < jour:
            lignes.append(
                ligne(
                    "pas_encore_applicable",
                    f"applicable depuis le {jour.isoformat()} ; le profil se "
                    f"place au {profil.a_la_date.isoformat()}",
                )
            )
            continue

        lignes.append(
            ligne(
                "applicable",
                f"role {profil.role} vise, categorie {profil.categorie} visee, "
                f"echeance du {jour.isoformat()} atteinte",
            )
        )

    # Conservation : chaque exigence recoit exactement un statut, et la somme
    # des statuts est le nombre d exigences. Un reste serait une exigence
    # silencieusement perdue.
    _exiger(
        len(lignes) == len(exigences.lignes),
        f"{len(lignes)} statuts pour {len(exigences.lignes)} exigences -- une "
        "exigence a ete perdue en chemin",
    )
    for ligne_calculee in lignes:
        _exiger(
            ligne_calculee.statut in STATUTS,
            f"{ligne_calculee.exigence} : statut {ligne_calculee.statut!r} hors "
            f"du domaine ferme",
        )
        _exiger(
            bool(ligne_calculee.raison.strip()),
            f"{ligne_calculee.exigence} : statut sans raison. Un statut sans "
            "raison ne peut pas etre conteste, donc il ne peut pas etre cru.",
        )

    return Perimetre(
        profil=profil,
        corpus_id=exigences.corpus_id,
        corpus_version=exigences.corpus_version,
        lignes=tuple(lignes),
    )
