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

#: 🔴 Domaine FERME des granularites d imputation de la preuve.
#:
#: ⚠ Les trois doivent etre ATTEIGNABLES, et l ecart entre elles rendu. Une
#: granularite qui ne changerait jamais le resultat serait du vocabulaire
#: decoratif -- le defaut exact de la regle qui ne se declenchait jamais.
GRANULARITES_DE_PREUVE: tuple[str, ...] = (
    "par_exigence",
    "par_signature_de_preuve",
    "par_intersection_de_preuve",
    "par_capacite_mobilisee",
)

#: 🔴 Les granularites DISJOINTES -- les seules utilisables pour IMPUTER.
#:
#: ⚠ `par_capacite_mobilisee` place une exigence dans PLUSIEURS groupes :
#: « la premiere exigence du groupe » n y veut rien dire, et un facteur
#: incremental y compterait certaines exigences plusieurs fois -- soit
#: exactement le defaut qu il doit corriger.
#:
#: 🟢 Elle reste un DIAGNOSTIC : elle repond a « combien de preuves
#: distinctes faut-il produire », et c est une information utile.
GRANULARITES_DISJOINTES: tuple[str, ...] = (
    "par_exigence",
    "par_signature_de_preuve",
    "par_intersection_de_preuve",
)


class ContributionRefusee(Exception):
    """Le perimetre et le rapprochement ne se rapprochent pas."""


def _exiger_granularite(granularite: str) -> None:
    if granularite not in GRANULARITES_DE_PREUVE:
        msg = (
            f"granularite {granularite!r} hors du domaine ferme "
            f"({', '.join(GRANULARITES_DE_PREUVE)}). 🔴 L imputation de la "
            "preuve est un parametre DECLARE : un defaut silencieux "
            "choisirait a notre place entre compter chaque exigence et "
            "compter chaque preuve."
        )
        raise ContributionRefusee(msg)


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
            # 🔴 Le second denominateur, celui qui empeche le double comptage.
            # ⚠ Il est RENDU a cote du premier, jamais a sa place : les deux
            # repondent a deux questions differentes -- « combien d exigences
            # vous concernent » et « combien de preuves distinctes il faut
            # produire ».
            "denominateurs_par_granularite": self.denominateurs_par_granularite(),
            "groupes_par_couverture": self.groupes_par_couverture(),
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

    def groupes_de_preuve(
        self, granularite: str = "par_signature_de_preuve"
    ) -> tuple[tuple[str, tuple[str, ...]], ...]:
        """Les UNITES de preuve du perimetre : (identifiant, exigences servies).

        🔴 Deux exigences qui mobilisent la MEME preuve ne font produire ce
        travail qu UNE fois. Le charger par exigence le compte autant de fois
        qu il y a d exigences -- c est le double comptage que le refus
        `REFUS-DOUBLE-COMPTAGE-DE-PREUVE` du contrat interdit de TAIRE.

        ## 🔴 Trois granularites, parce que je ne sais pas laquelle modelise le reel

        | granularite | l unite de travail |
        |---|---|
        | `par_exigence` | une exigence -- **aucun** partage |
        | `par_signature_de_preuve` | un ENSEMBLE de capacites identique |
        | `par_capacite_mobilisee` | une capacite |

        ⚠ `par_signature_de_preuve` exige une egalite EXACTE des ensembles, et
        elle ne trouve presque rien. Deux exigences partageant l essentiel de
        leur preuve n y sont pas regroupees.

        ⚠ `par_capacite_mobilisee` suppose qu instrumenter une capacite se fait
        une fois pour toutes, quel que soit le nombre d exigences qu elle sert.
        C est plausible et **non mesure**.

        🔴 Les trois sont atteignables, et l ecart entre elles est RENDU. Le
        choix est un parametre declare -- jamais un defaut silencieux.

        ## ⚠ Une exigence SANS capacite citee est toujours sa PROPRE unite

        Les regrouper serait le defaut symetrique : dix exigences non couvertes
        demandent dix travaux distincts, et les fondre en une seule effacerait
        neuf dixiemes de la charge du client.
        """
        _exiger_granularite(granularite)
        groupes: dict[str, list[str]] = {}
        for ligne in self.lignes:
            if not ligne.capacites_candidates:
                # 🔴 Jamais une unite commune « vide » : chacune est la sienne.
                groupes.setdefault(
                    f"sans-preuve-partagee::{ligne.exigence}", []
                ).append(ligne.exigence)
                continue
            if granularite == "par_exigence":
                clefs = [f"exigence::{ligne.exigence}"]
            elif granularite == "par_signature_de_preuve":
                clefs = [
                    "signature::" + "|".join(sorted(ligne.capacites_candidates))
                ]
            elif granularite == "par_intersection_de_preuve":
                # Traite dans un second temps : la fermeture transitive ne se
                # calcule pas ligne par ligne.
                continue
            else:
                # Une unite par capacite mobilisee. ⚠ L exigence apparait alors
                # dans PLUSIEURS unites, et c est voulu : elle mobilise
                # plusieurs preuves.
                clefs = [
                    f"capacite::{c}" for c in sorted(ligne.capacites_candidates)
                ]
            for clef in clefs:
                groupes.setdefault(clef, []).append(ligne.exigence)

        if granularite == "par_intersection_de_preuve":
            groupes.update(self._fermeture_par_intersection())

        return tuple(
            (clef, tuple(sorted(set(exigences))))
            for clef, exigences in sorted(groupes.items())
        )

    def _fermeture_par_intersection(self) -> dict[str, list[str]]:
        """Grouper les exigences dont les ensembles de capacites s intersectent.

        🔴 Fermeture TRANSITIVE : si A partage avec B et B avec C, les trois
        sont dans le meme groupe -- meme si A et C ne partagent rien. C est la
        definition de « relie par une preuve commune », et c est aussi ce qui
        rend cette granularite AGRESSIVE.

        ⚠ Elle est la borne HAUTE du partage, comme `par_exigence` est la borne
        basse. Le reel est entre les deux, et le mesurer exige des durees PAR
        PREUVE -- que C06 peut produire.
        """
        # Union-find elementaire sur les exigences qui citent des capacites.
        parent: dict[str, str] = {}

        def racine(x: str) -> str:
            while parent.get(x, x) != x:
                x = parent[x]
            return x

        def unir(a: str, b: str) -> None:
            ra, rb = racine(a), racine(b)
            if ra != rb:
                parent[ra] = rb

        par_capacite: dict[str, list[str]] = {}
        for ligne in self.lignes:
            if not ligne.capacites_candidates:
                continue
            parent.setdefault(ligne.exigence, ligne.exigence)
            for capacite in ligne.capacites_candidates:
                par_capacite.setdefault(capacite, []).append(ligne.exigence)
        for exigences in par_capacite.values():
            for autre in exigences[1:]:
                unir(exigences[0], autre)

        groupes: dict[str, list[str]] = {}
        for exigence in parent:
            groupes.setdefault(f"intersection::{racine(exigence)}", []).append(
                exigence
            )
        return groupes

    def denominateur_groupes_de_preuve(
        self, granularite: str = "par_signature_de_preuve"
    ) -> int:
        """Combien d unites de preuve DISTINCTES le perimetre demande."""
        return len(self.groupes_de_preuve(granularite))

    def rang_dans_son_groupe(
        self, granularite: str = "par_signature_de_preuve"
    ) -> dict[str, int]:
        """Pour chaque exigence, son RANG dans son groupe de preuve (0 = premiere).

        🔴 C est ce rang qui porte la deduplication : la premiere exigence d un
        groupe fait PRODUIRE la preuve, les suivantes la CITENT.

        ⚠ Refuse une granularite non disjointe : une exigence presente dans
        plusieurs groupes n a pas un rang, elle en a plusieurs -- et le facteur
        incremental la compterait alors plusieurs fois.
        """
        if granularite not in GRANULARITES_DISJOINTES:
            msg = (
                f"granularite {granularite!r} n est pas DISJOINTE "
                f"({', '.join(GRANULARITES_DISJOINTES)}). 🔴 Elle place une "
                "exigence dans plusieurs groupes : « la premiere du groupe » "
                "n y veut rien dire, et le facteur incremental compterait "
                "certaines exigences plusieurs fois -- le defaut meme qu il "
                "doit corriger."
            )
            raise ContributionRefusee(msg)
        rangs: dict[str, int] = {}
        for _clef, exigences in self.groupes_de_preuve(granularite):
            for rang, exigence in enumerate(exigences):
                rangs[exigence] = rang
        return rangs

    def exigences_partageant_une_preuve(
        self, granularite: str = "par_signature_de_preuve"
    ) -> int:
        """Combien d exigences ne sont PAS la premiere de leur groupe.

        🟢 C est le nombre d exigences dont l economie etait comptee en double.
        """
        return sum(1 for r in self.rang_dans_son_groupe(granularite).values() if r > 0)

    def denominateurs_par_granularite(self) -> dict[str, int]:
        """🔴 Les trois denominateurs, cote a cote.

        ⚠ N en rendre qu un laisserait croire qu il n y a qu une facon de
        compter -- et ce serait la plus flatteuse qui s installerait.
        """
        return {
            g: self.denominateur_groupes_de_preuve(g)
            for g in GRANULARITES_DE_PREUVE
        }

    def groupes_par_couverture(
        self, granularite: str = "par_signature_de_preuve"
    ) -> dict[str, int]:
        """Les groupes de preuve, ventiles par couverture du besoin.

        ⚠ Le groupe prend la couverture de ses exigences. Elles la partagent
        par construction : meme ensemble de capacites citees -> meme couverture,
        puisque le chargeur refuse une couverture etablie sans capacite citee et
        une absence de couverture AVEC des capacites citees.
        """
        from .correspondances import COUVERTURES

        index = {ligne.exigence: ligne for ligne in self.lignes}
        compte: dict[str, int] = dict.fromkeys(COUVERTURES, 0)
        for _clef, exigences in self.groupes_de_preuve(granularite):
            compte[index[exigences[0]].couverture_du_besoin] += 1
        return compte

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
