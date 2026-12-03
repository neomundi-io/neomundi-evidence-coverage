"""`C01` — enregistrer la décision d'un relecteur juridique, et rien de plus.

## 🔴 CE QUE CE MODULE ÉCRIT, ET CE QU'IL REFUSE D'ÉCRIRE

Il écrit **une** décision dans la troisième colonne d'**une** fiche d'un
dossier de revue, avec sa traçabilité : décision, justification, auteur, date,
et la **révision du référentiel visée**.

🔴 **Il n'écrit JAMAIS `checked_on`.** Ce champ appartient au référentiel et
signifie « relu juridiquement ». Une décision de revue — même `accepter` — ne
le renseigne pas : accepter une proposition dit qu'elle est **retenue pour la
suite**, pas qu'elle est validée. Le module **refuse** toute tentative, et une
épreuve l'exige.

## 🔴 Pourquoi la révision du référentiel est EXIGÉE

Une décision prise sur un texte dit quelque chose de **ce** texte. Si le
référentiel bouge, la décision ne vaut plus automatiquement.

⚠ Ce dépôt a payé ce défaut : `referential_content_revision` ne bougeait pas
quand le contenu bougeait, et trois artefacts aval recopiaient une révision
périmée. Une décision sans révision visée serait la même faute, un étage plus
haut — et bien plus coûteuse, puisqu'elle porterait une signature humaine.

Le module **relève** la révision dans le référentiel vivant et la **compare**
à celle que l'opérateur déclare. Un désaccord est **refusé**.

## 🔴 Et pourquoi `corriger` exige son texte

Une décision `corriger` sans interprétation de remplacement laisse la fiche
dans un état pire qu'avant : la proposition est écartée et rien ne la remplace.
Idem pour `demander_un_complement` sans dire ce qui manque, et pour `refuser`
sans justification.

## Usage

    python scripts/enregistrer_decision.py \\
        --dossier corpus/eu-ai-act/2026-07-27/revue-lot-1.json \\
        --element AIA-ANXIV-P1 --decision accepter \\
        --auteur "..." --date 2026-12-04 --justification "..." \\
        --revision-visee 2026-12-03 \\
        --referentiel ../neomundi-evidence-dossiers/referentials/eu-ai-act/2026-07-27/referential.yaml

Codes de sortie :

| code | sens |
|---|---|
| `0` | la décision est enregistrée |
| `2` | refus : élément inconnu, décision hors vocabulaire, champ requis absent, révision divergente, ou tentative d'écrire `checked_on` |
| `3` | la fiche porte DÉJÀ une décision. 🔴 On ne réécrit pas une décision humaine en silence |
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dossier_de_revue import DECISIONS

#: 🔴 Ce que chaque décision EXIGE en plus. Une décision qui n'exige rien
#: laisserait la fiche dans un état pire qu'avant.
EXIGENCES_PAR_DECISION: dict[str, tuple[str, ...]] = {
    "accepter": ("justification",),
    "corriger": ("justification", "interpretation_corrigee"),
    "refuser": ("justification",),
    "demander_un_complement": ("justification",),
    "ambiguite_non_resolue": ("justification",),
}


class DecisionRefusee(Exception):
    """La décision ne peut pas être enregistrée, et la raison est dite."""


class DecisionDejaPrise(Exception):
    """La fiche porte déjà une décision humaine."""


def _exiger(condition: bool, message: str) -> None:
    if not condition:
        raise DecisionRefusee(message)


def revision_du_referentiel(chemin: Path) -> str:
    """La révision de contenu que le référentiel VIVANT déclare."""
    import yaml

    _exiger(chemin.is_file(), f"referentiel absent : {chemin}")
    charge = yaml.safe_load(chemin.read_text(encoding="utf-8"))
    revision = charge.get("referential_content_revision")
    _exiger(
        bool(revision),
        f"{chemin.name} ne declare aucun `referential_content_revision`. Une "
        "decision sans revision visee ne vaudrait pour aucun texte.",
    )
    return str(revision)


def enregistrer(
    dossier: Path,
    element: str,
    decision: str,
    auteur: str,
    date: str,
    justification: str,
    revision_visee: str,
    referentiel: Path,
    interpretation_corrigee: str | None = None,
) -> dict[str, Any]:
    """Enregistrer une décision, ou refuser en disant pourquoi."""
    _exiger(dossier.is_file(), f"dossier de revue absent : {dossier}")
    _exiger(
        decision in DECISIONS,
        f"decision {decision!r} hors du vocabulaire ferme "
        f"({', '.join(DECISIONS)}). 🔴 Aucune valeur ne signifie "
        "« juridiquement valide » -- pas meme `accepter`.",
    )
    _exiger(
        bool(auteur.strip()),
        "aucun auteur. 🔴 Une decision sans auteur n est pas tracable, et une "
        "decision non tracable ne peut pas etre revisee.",
    )
    _exiger(
        bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", date)),
        f"date {date!r} n est pas une date ISO AAAA-MM-JJ. ⚠ La date d une "
        "decision se DECLARE : elle n est jamais lue sur l horloge.",
    )

    fournis = {
        "justification": justification,
        "interpretation_corrigee": interpretation_corrigee,
    }
    for requis in EXIGENCES_PAR_DECISION[decision]:
        _exiger(
            bool((fournis.get(requis) or "").strip()),
            f"la decision `{decision}` exige `{requis}`, et il est absent. 🔴 "
            "Une decision qui ecarte une proposition sans dire pourquoi laisse "
            "la fiche dans un etat pire qu avant.",
        )

    # 🔴 LA REVISION VISEE EST CONFRONTEE AU REFERENTIEL VIVANT.
    vivante = revision_du_referentiel(referentiel)
    _exiger(
        revision_visee == vivante,
        f"revision visee {revision_visee!r} alors que le referentiel vivant "
        f"declare {vivante!r}. 🔴 Une decision prise sur un texte dit quelque "
        "chose de CE texte : la viser sur une autre revision la rendrait "
        "inverifiable.",
    )

    charge = json.loads(dossier.read_text(encoding="utf-8"))
    fiches = {f["identifiant_stable"]: f for f in charge["fiches"]}
    _exiger(
        element in fiches,
        f"element {element!r} absent du dossier {dossier.name}. Elements "
        f"disponibles : {len(fiches)}.",
    )
    fiche = fiches[element]

    if fiche["decision_juridique"]["decision"] is not None:
        message = (
            f"{element} porte DEJA la decision "
            f"{fiche['decision_juridique']['decision']!r}, prise par "
            f"{fiche['decision_juridique']['auteur']!r} le "
            f"{fiche['decision_juridique']['date']!r}. 🔴 On ne reecrit pas une "
            "decision humaine en silence : la retirer est un acte distinct."
        )
        raise DecisionDejaPrise(message)

    fiche["decision_juridique"].update(
        {
            "decision": decision,
            "interpretation_corrigee": interpretation_corrigee,
            "justification": justification,
            "auteur": auteur,
            "date": date,
            "referential_content_revision_visee": revision_visee,
        }
    )

    # 🔴 LA BARRIERE, RE-VERIFIEE APRES ECRITURE. Une decision de revue ne
    # renseigne JAMAIS `checked_on` : ce champ appartient au referentiel et
    # signifie « relu juridiquement ».
    _exiger(
        fiche["checked_on"] is None and fiche["review_status"] == "extracted",
        f"{element} : l enregistrement a touche `checked_on` ou "
        "`review_status`. 🔴 Une decision de revue n est pas une validation.",
    )

    charge["decomptes"]["decisions_renseignees"] = sum(
        1 for f in charge["fiches"] if f["decision_juridique"]["decision"] is not None
    )
    dossier.write_text(
        json.dumps(charge, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return fiche


def main(argv: list[str] | None = None) -> int:
    analyseur = argparse.ArgumentParser(description="Enregistrer une decision de revue")
    analyseur.add_argument("--dossier", type=Path, required=True)
    analyseur.add_argument("--element", required=True)
    analyseur.add_argument("--decision", required=True, choices=list(DECISIONS))
    analyseur.add_argument("--auteur", required=True)
    analyseur.add_argument("--date", required=True)
    analyseur.add_argument("--justification", required=True)
    analyseur.add_argument("--revision-visee", required=True)
    analyseur.add_argument("--referentiel", type=Path, required=True)
    analyseur.add_argument("--interpretation-corrigee", default=None)
    arguments = analyseur.parse_args(argv)

    try:
        fiche = enregistrer(
            arguments.dossier,
            arguments.element,
            arguments.decision,
            arguments.auteur,
            arguments.date,
            arguments.justification,
            arguments.revision_visee,
            arguments.referentiel,
            arguments.interpretation_corrigee,
        )
    except DecisionDejaPrise as deja:
        print(f"[DEJA PRISE] {deja}")
        return 3
    except DecisionRefusee as refus:
        print(f"[REFUS] {refus}")
        return 2

    print(f"[ENREGISTRE] {arguments.element} -- {fiche['decision_juridique']['decision']}")
    print(f"  auteur   {fiche['decision_juridique']['auteur']}")
    print(f"  date     {fiche['decision_juridique']['date']}")
    print(f"  revision {fiche['decision_juridique']['referential_content_revision_visee']}")
    print(f"  ⚠ `checked_on` reste {fiche['checked_on']!r} : une decision de")
    print("    revue n est PAS une validation juridique.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
