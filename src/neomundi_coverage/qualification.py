"""`Q3` — le **rapport de qualification** d'une campagne expérimentale.

## 🔴 Ce module LIT, il ne calcule rien

Le douzième maillon de la chaîne manquait : rien n'assemblait, pour **une
campagne donnée**, ce que l'exécution a produit, ce que le dossier documente, ce
que le vérificateur en a dit, et ce que l'ensemble n'établit pas.

Ce module le fait, en **lisant** trois artefacts déjà produits :

**l'archive de campagne** — Station, `station campaign export` : le protocole,
le dataset, les observations et les absences.

**le dossier de preuves** — couche 3, `neomundi-dossier build` : les items, la
couverture réglementaire et les limites.

**le rapport de vérification** — `neomundi-evidence-verify`, **public** :
`PASS` / `FAIL` / `NOT TESTED`, contrôle par contrôle.

⚠ **Aucune arithmétique sur les nombres transportés.** Recalculer ici créerait un
second moteur, et le jour où les deux divergent, l'un a raison et personne ne
sait lequel. C'est la même clause que `neomundi.restitution-1`, et elle est
reprise à dessein plutôt que réinventée.

## 🔴 Les quatre natures de résultat, et elles ne se confondent jamais

C'est le cœur du contrat, et la raison pour laquelle ce rapport existe.

**`mesure`** — chronométré ou relevé sur un fait réel : une latence, un décompte
d'enregistrements, une empreinte recalculée. 🟢 Vrai indépendamment de qui le
lit.

**`synthetique`** — produit par un fournisseur simulé ou un corpus fabriqué.
⚠ Une exécution **effective** contre un fournisseur `synthetic:` produit des
mesures **techniques réelles** — le chronomètre ne sait pas d'où vient la
question — mais elle n'observe **aucun** modèle réel.

**`declare`** — affirmé par un artefact ou un opérateur, attribuable donc
contestable. Un rôle, une catégorie réglementaire, une licence.

**`non_evaluable`** — hors de portée de tout mécanisme : une validité juridique,
une représentativité, une conformité. 🔴 Ce n'est pas un manque de donnée, c'est
une question qu'aucune donnée ne tranche.

🔴 **Le niveau de qualification retenu est le MINIMUM**, comme dans
`neomundi.restitution-1` : un rapport ne vaut pas mieux que le plus faible
maillon de ce qui le compose.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .contrat_l3 import charger as charger_contrat_l3

__all__ = [
    "CONTROLES_ATTENDUS",
    "NATURES",
    "POURQUOI_CHAQUE_NATURE",
    "Qualification",
    "QualificationRefusee",
    "assembler",
    "nature_la_plus_faible",
]

#: 🔴 Domaine **FERMÉ** des natures de résultat, du plus faible au plus fort.
#: L'ordre compte : le rapport retient le **minimum**.
#:
#: ⚠ `non_evaluable` est le plus faible et non le plus fort : une question
#: qu'aucune donnée ne tranche ne vaut pas mieux qu'une donnée fabriquée — elle
#: vaut **moins**, parce qu'elle ne pourra pas être améliorée par une campagne.
NATURES: tuple[str, ...] = ("non_evaluable", "synthetique", "declare", "mesure")

POURQUOI_CHAQUE_NATURE: dict[str, str] = {
    "non_evaluable": (
        "\U0001f534 Hors de portee de tout mecanisme : une validite juridique, une "
        "representativite, une conformite. Ce n est PAS un manque de donnee -- "
        "c est une question qu aucune donnee ne tranche, et aucune campagne ne "
        "l ameliorera."
    ),
    "synthetique": (
        "Produit par un fournisseur simule ou un corpus fabrique. ⚠ Une "
        "execution EFFECTIVE contre un fournisseur `synthetic:` produit des "
        "mesures TECHNIQUES reelles -- le chronometre ne sait pas d ou vient la "
        "question -- mais elle n observe AUCUN modele reel."
    ),
    "declare": (
        "Affirme par un artefact ou un operateur : attribuable, donc "
        "contestable aupres de lui. Un role, une categorie reglementaire, une "
        "licence."
    ),
    "mesure": (
        "\U0001f7e2 Chronometre ou releve sur un fait reel : une latence, un decompte "
        "d enregistrements, une empreinte recalculee. Vrai independamment de "
        "qui le lit."
    ),
}

#: Les contrôles que le rapport s'attend à trouver dans un rapport de
#: vérification. ⚠ Le contrat ne les **exige** pas : un vérificateur peut en
#: ajouter, et une version future en portera d'autres. Ils servent à dire
#: **lesquels manquent**, pas à refuser.
CONTROLES_ATTENDUS: tuple[str, ...] = (
    "integrite interne du ZIP",
    "membres attendus par le schema",
    "empreintes des",
    "concordance manifeste",
    "coherence des decomptes declares",
    "empreinte canonique recalculee",
    "aucun item en double",
    "aucun secret ni chemin de machine",
)


def _niveaux_de_couverture() -> tuple[str, str]:
    """Les deux niveaux dont ce rapport parle, **lus** dans le contrat L3.

    🔴 Jamais retapes. Le domaine des niveaux de couverture vit dans le contrat
    de la couche 3 ; le recopier ici en ferait un **second catalogue**, et le
    jour ou l un est renomme, ce module chercherait l ancien nom en silence.

    ⚠ Un garde-fou du depot mesure precisement cela, et il a refuse la
    premiere version de ce module.
    """
    niveaux = charger_contrat_l3().niveaux
    partiel = next(n for n in niveaux if "partial" in n)
    manquant = next(n for n in niveaux if "missing" in n)
    return partiel, manquant


class QualificationRefusee(ValueError):
    """Une entrée incomplète, ou qui présenterait une absence comme une preuve."""


def _exiger(condition: bool, message: str) -> None:
    if not condition:
        raise QualificationRefusee(message)


def nature_la_plus_faible(natures: list[str]) -> str:
    """Le minimum, et il refuse une nature hors du domaine.

    🔴 Jamais une moyenne. Une moyenne de natures n'a aucun sens : la moitié
    d'une mesure et la moitié d'une simulation ne font pas une demi-preuve.
    """
    _exiger(bool(natures), "aucune nature a comparer.")
    inconnues = sorted(set(natures) - set(NATURES))
    _exiger(
        not inconnues,
        f"nature(s) {inconnues} hors du domaine ferme ({', '.join(NATURES)}).",
    )
    return min(natures, key=NATURES.index)


def _controles(rapport: str) -> dict[str, list[str]]:
    """Trier les lignes du rapport de vérification par verdict.

    ⚠ Le rapport est du **texte**, et c'est voulu : le vérificateur est public,
    installable, et sa sortie est son contrat de fait. La parser ici est un
    couplage **assumé et borné** — et le contrôle `controles_ATTENDUS_absents`
    le rend visible si le format change.
    """
    par_verdict: dict[str, list[str]] = {"PASS": [], "FAIL": [], "NOT TESTED": []}
    for ligne in rapport.splitlines():
        brut = ligne.strip()
        if not brut.startswith("["):
            continue
        fin = brut.find("]")
        if fin < 0:
            continue
        verdict = brut[1:fin].strip()
        if verdict in par_verdict:
            par_verdict[verdict].append(brut[fin + 1 :].strip())
    return par_verdict


@dataclass(frozen=True)
class Qualification:
    """Le rapport : neuf blocs, et le contrôle est **exact**.

    ⚠ Un contrat qui vérifierait « au moins ces blocs » laisserait disparaître
    l'un d'eux sans rien dire — et le bloc qui disparaît en silence est toujours
    celui des limites.
    """

    campagne: dict[str, Any]
    dataset: dict[str, Any]
    execution: dict[str, Any]
    mesures: dict[str, Any]
    dossier: dict[str, Any]
    couverture: dict[str, Any]
    verification: dict[str, Any]
    falsifications: dict[str, Any]
    qualification: dict[str, Any]

    def pour_restitution(self) -> dict[str, Any]:
        return {
            "contrat": "neomundi.qualification",
            "version": 1,
            "campagne": self.campagne,
            "dataset": self.dataset,
            "execution": self.execution,
            "mesures": self.mesures,
            "dossier": self.dossier,
            "couverture_reglementaire": self.couverture,
            "verification_independante": self.verification,
            "falsifications": self.falsifications,
            "niveau_de_qualification": self.qualification,
            "ce_que_ce_RAPPORT_N_ETABLIT_PAS": [
                "\U0001f534 Aucune conformite reglementaire. Une exigence `partially_"
                "documented` dit qu une PREUVE TECHNIQUE existe pour elle, jamais "
                "qu elle est satisfaite. La validite juridique est "
                "`non_evaluable`, et le verificateur le repete.",
                "\U0001f534 Aucun gain de temps HUMAIN. Une campagne synthetique produit "
                "des mesures techniques reelles et aucune duree de travail "
                "documentaire.",
                "\U0001f534 Aucune mesure sur le dataset ENTIER. Un echantillon n est "
                "jamais un corpus, et le taux d echantillonnage est publie "
                "ci-dessus.",
                "\U0001f534 Aucune ORIGINE cryptographique si le rapport de verification "
                "la rend `NOT TESTED` : un trousseau de confiance doit etre "
                "obtenu INDEPENDAMMENT.",
                "⚠ Aucune representativite. Les items retenus ne sont pas un "
                "tirage stratifie du dataset.",
            ],
        }


def assembler(
    *,
    manifeste_campagne: dict[str, Any],
    manifeste_dossier: dict[str, Any],
    couverture: list[dict[str, Any]],
    rapport_de_verification: str,
    code_de_verification: int,
    falsifications: list[dict[str, Any]],
    dataset: dict[str, Any],
    execution: dict[str, Any],
) -> Qualification:
    """Projeter trois artefacts et un relevé de falsifications vers le rapport.

    🔴 Chaque argument est **déjà produit** par un composant existant. Ce module
    n'ouvre aucun corpus, n'appelle aucun moteur, et ne recalcule aucun nombre.
    """
    for nom, valeur in (
        ("manifeste_campagne", manifeste_campagne),
        ("manifeste_dossier", manifeste_dossier),
        ("dataset", dataset),
        ("execution", execution),
    ):
        _exiger(isinstance(valeur, dict) and bool(valeur), f"`{nom}` est vide.")
    _exiger(bool(couverture), "`couverture` est vide : aucune exigence a rendre.")
    _exiger(
        bool(rapport_de_verification.strip()),
        "`rapport_de_verification` est vide. \U0001f534 Un rapport de qualification sans "
        "verification independante presenterait une absence comme une preuve.",
    )
    _exiger(
        len(falsifications) >= 1,
        "aucune falsification relevee. ⚠ Un rapport sans tentative de "
        "falsification ne dit pas ce qu il a essaye de casser.",
    )

    verdicts = _controles(rapport_de_verification)
    absents = [
        attendu
        for attendu in CONTROLES_ATTENDUS
        if not any(attendu in ligne for lignes in verdicts.values() for ligne in lignes)
    ]

    # 🔴 Les mesures : presentes, absentes, et la CAUSE de l absence.
    decomptes_mesures = manifeste_campagne.get("mesures") or {}
    total_mesures = int(decomptes_mesures.get("total") or 0)
    absences = (manifeste_campagne.get("absences") or {})
    couvertures = (manifeste_campagne.get("couvertures") or {})

    # Les natures en presence, une par bloc, et le minimum les resume.
    natures = {
        "dataset": "declare" if dataset.get("licence") else "non_evaluable",
        "items_du_dataset": "synthetique" if dataset.get("synthetique") else "mesure",
        "execution": "mesure",
        "fournisseur": "synthetique" if execution.get("regime") == "synthetic" else "mesure",
        "mesures_neomundi": "mesure" if total_mesures else "non_evaluable",
        "couverture": "declare",
        "integrite": "mesure",
        "validite_juridique": "non_evaluable",
        "gain_de_temps_humain": "non_evaluable",
    }
    retenue = nature_la_plus_faible(list(natures.values()))
    limitants = sorted(k for k, v in natures.items() if v == retenue)

    niveau_partiel, niveau_manquant = _niveaux_de_couverture()
    par_niveau: dict[str, int] = {}
    champ_absent = seuil = 0
    for exigence in couverture:
        par_niveau[exigence["niveau"]] = par_niveau.get(exigence["niveau"], 0) + 1
        if exigence["niveau"] == niveau_manquant:
            raison = str(exigence.get("raison") or "")
            if "absent partout" in raison:
                champ_absent += 1
            else:
                seuil += 1

    realisees = [f for f in falsifications if f.get("realisee")]

    return Qualification(
        campagne={
            "campagne": manifeste_campagne.get("campaign_id"),
            "schema_de_l_archive": manifeste_campagne.get("schema"),
            "empreinte_de_campagne": manifeste_campagne.get("campaign_sha256"),
            "exporte_le": manifeste_campagne.get("exporte_le"),
            "runs": manifeste_campagne.get("runs"),
            "regime_d_execution": execution.get("regime"),
            "cout_fournisseur": execution.get("cout_declare"),
            "limites_de_l_archive": manifeste_campagne.get("limites") or [],
        },
        dataset=dataset,
        execution=execution,
        mesures={
            "total": total_mesures,
            "absences_inscrites": len(absences.get("observations_sans_evaluation") or []),
            "enregistrements_de_couverture": couvertures.get("enregistrements"),
            "pourquoi_aucune_mesure": execution.get("pourquoi_aucune_mesure"),
            "ce_que_l_absence_N_EST_PAS": (
                "\U0001f534 Une observation sans mesure n est PAS une observation a zero. "
                "Et une observation sans mesure NI absence inscrite n a pas ete "
                "refusee : elle n a pas encore ete mesuree. L archive porte cette "
                "regle de lecture, et c est elle qui tient la distinction."
            ),
        },
        dossier={
            "schema": manifeste_dossier.get("schema"),
            "dossier_id": manifeste_dossier.get("dossier_id"),
            "genere_le": manifeste_dossier.get("genere_le"),
            "decomptes": manifeste_dossier.get("decomptes"),
            "fichiers": manifeste_dossier.get("fichiers"),
            "diffusion": manifeste_dossier.get("diffusion"),
            "limites": manifeste_dossier.get("limites") or [],
        },
        couverture={
            "exigences": len(couverture),
            "par_niveau": par_niveau,
            "partiellement_documentees": [
                e["exigence"] for e in couverture
                if e["niveau"] == niveau_partiel
            ],
            "preuve_manquante_parce_que_le_CHAMP_est_absent_partout": champ_absent,
            "preuve_manquante_parce_qu_un_SEUIL_n_est_pas_atteint": seuil,
            "pourquoi_les_distinguer": (
                "\U0001f534 Les deux n appellent pas la meme action. Un champ absent "
                "partout se corrige en mesurant ; un seuil non atteint se "
                "corrige en elargissant le perimetre."
            ),
            "relecture_juridique": {
                "relues": sum(
                    1 for e in couverture
                    if e.get("relecture_juridique") not in (None, "not_reviewed")
                ),
                "total": len(couverture),
                "nature": "non_evaluable",
            },
        },
        verification={
            "verificateur": "neomundi-evidence-verify",
            "code_de_sortie": code_de_verification,
            "pass": len(verdicts["PASS"]),
            "fail": len(verdicts["FAIL"]),
            "not_tested": len(verdicts["NOT TESTED"]),
            "controles": verdicts,
            "controles_ATTENDUS_absents": absents,
            "pourquoi_NOT_TESTED_n_est_pas_un_echec": (
                "\U0001f534 `NOT TESTED` dit qu un controle n a pas pu s exercer, et "
                "nomme ce qui manque. Le confondre avec `FAIL` detruit la seule "
                "distinction qui rend un rapport utilisable."
            ),
        },
        falsifications={
            "tentees": len(falsifications),
            "realisees": len(realisees),
            "detail": falsifications,
            "ce_qu_une_falsification_NON_realisee_n_etablit_PAS": (
                "⚠ Elle ne VALIDE rien : elle dit que ce piege-la n a pas pris. "
                "Une campagne qui passe cinq falsifications sur cinq reste une "
                "campagne synthetique de douze items."
            ),
        },
        qualification={
            "nature_retenue": retenue,
            "ce_que_cette_nature_veut_dire": POURQUOI_CHAQUE_NATURE[retenue],
            "par_bloc": natures,
            "blocs_limitants": limitants,
            "domaine_ferme": list(NATURES),
            "pourquoi_le_minimum": (
                "\U0001f534 Un rapport ne vaut pas mieux que le plus faible maillon de ce "
                "qui le compose. Jamais une moyenne : la moitie d une mesure et "
                "la moitie d une simulation ne font pas une demi-preuve."
            ),
            "pourquoi_non_evaluable_est_le_PLUS_FAIBLE": (
                "⚠ Une question qu aucune donnee ne tranche vaut MOINS qu une "
                "donnee fabriquee, parce qu aucune campagne ne l ameliorera."
            ),
        },
    )
