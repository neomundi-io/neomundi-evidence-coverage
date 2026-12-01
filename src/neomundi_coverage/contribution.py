"""L axe 2 — contribution documentaire POTENTIELLE, ventilee par profil.

## 🔴 « Sans addition abusive » : la regle qui structure ce module

Le plan directeur l ecrit : *contribution documentaire = exigences applicables
avec contribution etablie / exigences applicables, **ventiler complete et
partielle sans addition abusive***.

Ce module ne rend donc **jamais** un chiffre unique de contribution. Il rend :

| sortie | ce qu elle dit |
|---|---|
| `denominateur` | les exigences **applicables** au profil |
| `entierement_couvertes` | celles dont le besoin de preuve est entierement couvert |
| `partiellement_couvertes` | celles dont il l est en partie |
| `non_couvertes` | celles qu aucune capacite ne documente |
| `hors_portee_technique` | celles qu aucune mesure ne peut etablir |

⚠ **Additionner les deux premieres donnerait un taux flatteur**, parce qu une
couverture partielle peut ne porter que sur un tiers de l objet d un article --
c est le cas de l article 15, dont deux proprietes sur trois sont hors de
portee. Le module expose les deux, et le refus d additionner est deliberé.

## 🔴 Et ce n est PAS une couverture reelle

| cette couche | la couche 3 |
|---|---|
| ce que les capacites **pourraient** documenter | ce que la mesure **a** documente |
| aucune observation requise | des observations reelles, exigence par exigence |
| une hypothese technique, revisable | un niveau calcule par un predicat |

🔴 **Aucune des deux n est une conformite.** Une exigence dont le besoin est
entierement couvert n est pas satisfaite : il reste a produire la preuve, a la
faire verifier, et a ce qu un juriste dise que la correspondance tient.

## Pourquoi l applicabilite indeterminee sort a cote

Elle n entre dans aucun effectif de contribution, parce qu on ne sait pas si
l exigence est dans le perimetre. ⚠ La fondre dans les non-applicables ferait
monter le taux ; la fondre dans les applicables le ferait baisser. Les deux
seraient faux, en sens opposes.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .applicabilite import Perimetre
from .correspondances import Rapprochement


class ContributionRefusee(Exception):
    """Le perimetre et le rapprochement ne se rapprochent pas."""


@dataclass(frozen=True)
class LigneDeContribution:
    """Une exigence applicable, et ce que les capacites en documentent."""

    exigence: str
    article: str
    annexe: str | None
    couverture_du_besoin: str
    capacites_candidates: tuple[str, ...]
    ce_qui_manque: str
    besoin_de_preuve: str


@dataclass(frozen=True)
class Contribution:
    """L axe 2 d un profil : ventile, jamais somme."""

    profil: str
    corpus_id: str
    corpus_version: str
    lignes: tuple[LigneDeContribution, ...]
    #: Exigences dont l applicabilite n a pas pu etre tranchee. Hors effectifs.
    indeterminees: tuple[str, ...]

    @property
    def denominateur(self) -> int:
        """Les exigences APPLICABLES au profil. Rien d autre."""
        return len(self.lignes)

    def par_couverture(self) -> dict[str, int]:
        from .correspondances import COUVERTURES

        compte: dict[str, int] = dict.fromkeys(COUVERTURES, 0)
        for ligne in self.lignes:
            compte[ligne.couverture_du_besoin] += 1
        return compte

    def de_couverture(self, couverture: str) -> tuple[LigneDeContribution, ...]:
        return tuple(x for x in self.lignes if x.couverture_du_besoin == couverture)

    def decomptes(self) -> dict[str, Any]:
        """🔴 Les effectifs ventiles, et AUCUNE somme des contributives."""
        compte = self.par_couverture()
        return {
            "profil": self.profil,
            "denominateur_exigences_applicables": self.denominateur,
            "entierement_couvertes": compte["besoin_entierement_couvert"],
            "partiellement_couvertes": compte["besoin_partiellement_couvert"],
            "non_couvertes": compte["besoin_non_couvert"],
            "hors_portee_technique": compte["besoin_hors_portee_technique"],
            # 🔴 A cote, jamais dedans.
            "applicabilite_indeterminee": len(self.indeterminees),
            "capacites_distinctes_mobilisables": len(
                {c for x in self.lignes for c in x.capacites_candidates}
            ),
        }

    def ce_qui_reste_a_la_charge_du_client(self) -> tuple[tuple[str, str], ...]:
        """🔴 La sortie la plus utile au client : exigence par exigence.

        Elle porte TOUTES les lignes applicables, y compris les entierement
        couvertes : meme une couverture totale laisse au client la production de
        la preuve, sa verification, et la relecture de la correspondance.
        """
        return tuple((x.exigence, x.ce_qui_manque) for x in self.lignes)


def contribution(perimetre: Perimetre, rapprochement: Rapprochement) -> Contribution:
    """Joindre le perimetre d un profil au rapprochement, et refuser tout trou.

    🔴 La COUVERTURE est verifiee avant tout decompte : une exigence applicable
    sans ligne de rapprochement sortirait du denominateur, et le taux
    au-dessus monterait sans raison.
    """
    # 🔴 Un rapprochement SUPERSEDE est un etat anterieur conserve. Il
    # couvrait le referentiel de son epoque, et l employer aujourd hui
    # calculerait un axe sur un denominateur perime -- sans rien signaler.
    if not rapprochement.est_active:
        msg = (
            f"le rapprochement {rapprochement.version!r} se declare "
            f"{rapprochement.statut_de_version!r} : il couvrait le referentiel "
            "de son epoque, et l employer aujourd hui calculerait un axe sur un "
            "denominateur perime. Il se conserve, il ne s emploie pas."
        )
        raise ContributionRefusee(msg)

    if rapprochement.schema_version < 2:
        msg = (
            f"le rapprochement {rapprochement.version!r} est en schema "
            f"{rapprochement.schema_version} : il ne porte AUCUNE couverture du "
            "besoin de preuve, donc l axe 2 ne se calcule pas. Il se declare "
            "non calculable, pas nul."
        )
        raise ContributionRefusee(msg)

    if (
        perimetre.corpus_id != rapprochement.corpus_id
        or perimetre.corpus_version != rapprochement.corpus_version
    ):
        msg = (
            f"le perimetre decrit {perimetre.corpus_id}@{perimetre.corpus_version} "
            f"et le rapprochement {rapprochement.corpus_id}@"
            f"{rapprochement.corpus_version}"
        )
        raise ContributionRefusee(msg)

    par_exigence = {x.exigence: x for x in rapprochement.lignes}
    applicables = perimetre.applicables

    manquantes = sorted(x.exigence for x in applicables if x.exigence not in par_exigence)
    if manquantes:
        msg = (
            f"{len(manquantes)} exigence(s) applicable(s) sans ligne de "
            f"rapprochement : {manquantes[:10]}. Elles sortiraient du "
            "denominateur, et le taux au-dessus monterait sans raison."
        )
        raise ContributionRefusee(msg)

    lignes = tuple(
        LigneDeContribution(
            exigence=x.exigence,
            article=x.article,
            annexe=x.annexe,
            couverture_du_besoin=str(par_exigence[x.exigence].couverture_du_besoin),
            capacites_candidates=par_exigence[x.exigence].capacites_candidates,
            ce_qui_manque=par_exigence[x.exigence].ce_qui_manque,
            besoin_de_preuve=x.besoin_de_preuve,
        )
        for x in applicables
    )

    resultat = Contribution(
        profil=str(perimetre.profil),
        corpus_id=perimetre.corpus_id,
        corpus_version=perimetre.corpus_version,
        lignes=lignes,
        indeterminees=tuple(x.exigence for x in perimetre.indeterminees),
    )

    # Conservation : la somme des couvertures est le denominateur, sans reste.
    compte = resultat.par_couverture()
    if sum(compte.values()) != resultat.denominateur:
        msg = (
            f"la somme des couvertures ({sum(compte.values())}) n est pas le "
            f"denominateur ({resultat.denominateur}) -- une exigence a ete perdue"
        )
        raise ContributionRefusee(msg)
    return resultat
