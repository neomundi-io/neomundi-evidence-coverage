"""Produire les resultats economiques, pour tous les profils et tous les jeux.

🔴 Ce script produit un artefact **archive et versionne**, pas un affichage. Un
chiffre economique qui ne vit que dans une sortie de console ne peut pas etre
rejoue, et ne peut donc pas etre conteste.

⚠ Operation HUMAINE, hors CI : elle ecrit un fichier. La CI, elle, recalcule et
compare -- c est ce qui attrape une derive silencieuse.

Chaque resultat cite : le profil, le jeu d hypotheses, la version du catalogue,
la regle de residuel appliquee, et l etat de chaque nombre.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]

from neomundi_coverage.applicabilite import charger as charger_exigences  # noqa: E402
from neomundi_coverage.applicabilite import perimetre  # noqa: E402
from neomundi_coverage.contribution import contribution  # noqa: E402
from neomundi_coverage.correspondances import charger as charger_rap  # noqa: E402
from neomundi_coverage.economie import (  # noqa: E402
    calculer,
    charger_catalogue,
    charger_jeux,
)
from neomundi_coverage.profils import PROFILS  # noqa: E402
from neomundi_coverage.profils import verifier as verifier_profils  # noqa: E402
from neomundi_coverage.registre_capacites import charger as charger_registre  # noqa: E402

RACINE = Path(__file__).resolve().parents[1]
CORPUS = RACINE / "corpus" / "eu-ai-act" / "2026-07-27"
V1 = RACINE / "correspondances" / "eu-ai-act" / "2026-07-27" / "v1"
TACHES = RACINE / "economie" / "taches" / "2026-12-01"
HYPOTHESES = RACINE / "economie" / "hypotheses" / "2026-12-01"
SORTIE = RACINE / "economie" / "resultats" / "2026-12-01" / "resultats.json"




def _decomptes_derives(
    jeux: dict[str, Any], catalogue: Any
) -> dict[str, Any]:
    """`E2` — les decomptes, DERIVES de la donnee et jamais recopies.

    🔴 Pourquoi cette fonction existe. Trois affirmations fausses vivaient dans
    les `limites` du jeu d hypotheses, et elles voyageaient avec chaque nombre :
    « les SIX parametres a l etat `simule` » quand il y en a quatre -- et la
    phrase n en enumerait elle-meme que quatre ; « vingt-et-un parametres, tous
    a l etat `hypothese` » quand il y en a douze et qu `hypothese` ne fait plus
    partie du domaine ferme ; et « les trois jeux ne font PAS varier les
    durees » quand deux facteurs les mettent a l echelle en sens oppose.

    ⚠ Les trois allaient dans le sens DEFAVORABLE a NeoMundi, et c est pour
    cela qu elles ont survecu : une limite trop prudente ne se relit pas.
    """
    par_jeu: dict[str, Any] = {}
    for nom, jeu in jeux.items():
        etats: dict[str, int] = {}
        for valeur in jeu.parametres.values():
            etat = str(valeur.get("etat"))
            etats[etat] = etats.get(etat, 0) + 1
        par_jeu[nom] = {
            "parametres": len(jeu.parametres),
            "par_etat": dict(sorted(etats.items())),
        }

    facteurs = {
        nom: {
            cle: jeu.parametres[cle]["valeur"]
            for cle in sorted(jeu.parametres)
            if "facteur" in cle
        }
        for nom, jeu in jeux.items()
    }

    durees: dict[str, int] = {}
    for tache in catalogue.taches:
        for etat in tache.etats.values():
            cle = str(etat)
            durees[cle] = durees.get(cle, 0) + 1

    return {
        "pourquoi": (
            "🔴 Tout decompte cite dans une limite, une description ou un "
            "rendu est DERIVE d ici. Un nombre recopie dans une prose ne bouge "
            "pas avec la donnee, et il se lit comme un fait -- "
            "`EVIDENCE-PRODUIT-04`."
        ),
        "hypotheses_par_jeu": par_jeu,
        "facteurs_par_jeu": facteurs,
        "durees_du_catalogue": sum(durees.values()),
        "durees_par_etat": dict(sorted(durees.items())),
        "aucune_duree_ni_parametre_n_atteint": "mesure",
    }


def main() -> int:
    analyseur = argparse.ArgumentParser(description=__doc__)
    analyseur.add_argument(
        "--verifier",
        action="store_true",
        help=(
            "Ne rien ecrire : recalculer et COMPARER a l artefact archive. "
            "🔴 C est l etape qui attrape une derive silencieuse -- une duree ou "
            "un parametre change sans regeneration des resultats."
        ),
    )
    arguments = analyseur.parse_args()

    registre = charger_registre()
    exigences = charger_exigences(CORPUS)
    # 🔴 Un role mal orthographie rendrait un perimetre VIDE, donc une
    # economie de zero -- et zero se lit comme un resultat.
    verifier_profils(exigences.roles, exigences.categories)
    rapprochement = charger_rap(V1, CORPUS, registre)
    catalogue = charger_catalogue(TACHES)
    jeux = charger_jeux(HYPOTHESES)

    resultats: list[dict[str, object]] = []
    for role, categorie, jour in PROFILS:
        profil = exigences.profil(role, categorie, jour)
        contrib = contribution(perimetre(exigences, profil), rapprochement)
        for nom in jeux:
            resultat = calculer(contrib, catalogue, jeux[nom])
            rendu = resultat.decomptes()
            rendu["role"] = role
            rendu["categorie"] = categorie
            rendu["date_d_evaluation"] = jour.isoformat()
            rendu["detail_par_tache"] = list(resultat.par_tache)
            resultats.append(rendu)
            print(
                f"{role:24} {categorie:20} {jour} {nom:8} "
                f"{rendu['1_exigences_applicables']:>3} exig. "
                f"{rendu['5_heures_economisees_h']['valeur']!s:>8} h  "
                f"ROI {rendu['9_roi']['etat']}"
                + (f"  🔴 {len(resultat.alertes)} alerte(s)" if resultat.alertes else "")
            )

    document = {
        "document": "resultats-economiques",
        "schema_version": 1,
        "resultats_version": "2026-12-01",
        "ce_que_ce_fichier_est": (
            f"Les neuf sorties du moteur economique, pour {len(PROFILS)} profils "
            f"x {len(jeux)} jeux "
            "d hypotheses. Chaque nombre porte son ETAT."
        ),
        "ce_que_ce_fichier_N_EST_PAS": [
            # 🔴 `E2` : cette phrase disait « tout est a l etat `hypothese` », et
            # `hypothese` ne fait PLUS partie du domaine ferme des six etats
            # depuis le 2026-12-01. Elle nommait aussi un etat qu aucun
            # parametre ne porte. Le decompte reel est DERIVE, plus bas, sous
            # `decomptes_derives` -- un nombre dans une prose ne bouge pas avec
            # la donnee. C est `EVIDENCE-PRODUIT-04`.
            "🔴 Ce n est PAS un devis, ni une promesse. AUCUNE duree et AUCUN "
            "parametre de cette chaine n atteint l etat `mesure` : le decompte "
            "par etat est rendu sous `decomptes_derives`, et le lot C06 doit "
            "remplacer les durees par des mesures.",
            "🔴 Ce n est PAS un taux de conformite. Une economie documentaire ne "
            "dit rien de la conformite reglementaire d un systeme.",
            "⚠ Les sorties 8 et 9 -- prix, economies nettes, ROI -- sont "
            "`non_calculable` : le prix est une decision commerciale absente.",
        ],
        "provenance": {
            "corpus": rapprochement.corpus_version,
            "correspondances": rapprochement.version,
            "catalogue_de_taches": catalogue.version,
            "registre_de_capacites": registre.registre_version,
            "registre_de_capacites_commit": registre.commit_source,
            "registre_de_capacites_empreinte": registre.empreinte,
        },
        # 🔴 `E2` / `EVIDENCE-PRODUIT-04` : les decomptes sont DERIVES de la
        # donnee, jamais recopies dans une prose. Trois affirmations fausses
        # vivaient dans les `limites` du jeu d hypotheses -- « SIX parametres
        # `simule` » quand il y en a quatre, « vingt-et-un parametres » quand
        # il y en a douze, et un etat `hypothese` qui n existe plus. Un
        # decompte ecrit a la main ne bouge pas avec la donnee, et il se lit
        # comme un fait.
        "decomptes_derives": _decomptes_derives(jeux, catalogue),
        "resultats": resultats,
        "limites": [
            "🔴 Le profil `provider / annex_iii_high_risk` au 2026-12-01 rend ZERO "
            "exigence applicable, donc zero economie. Ce n est pas un defaut du "
            "moteur : les obligations arrivent au 2027-12-02. Une economie "
            "annoncee a ce profil aujourd hui serait fausse.",
            # 🔴 `E2` : cette phrase etait FAUSSE, et contredite par la
            # donnee du meme fichier. Les trois jeux portent
            # `facteur_duree_de_reference` 0,7 / 1,0 / 1,3 et
            # `facteur_residuel` 1,3 / 1,0 / 0,7 : le temps de reference
            # passait bien de 505,40 h a 1 219,40 h entre les bornes. Elle
            # contredisait aussi le document directeur, qui ecrit l inverse et
            # le motive -- « une simulation parametrique qui ne fait pas varier
            # l inconnue principale ne simule rien ». C est
            # `EVIDENCE-PRODUIT-04`.
            "⚠ Les trois jeux ne changent AUCUNE duree du catalogue : ils les "
            "mettent a l echelle par deux facteurs, qui varient en sens "
            "OPPOSE -- `facteur_duree_de_reference` et `facteur_residuel`. Les "
            "durees APPLIQUEES varient donc, et c est voulu : l incertitude "
            "dominante porte sur elles. Les valeurs des deux facteurs par jeu "
            "sont rendues sous `decomptes_derives.facteurs_par_jeu`.",
            "🔴 Les resultats portant une ALERTE de calibrage ne doivent pas etre "
            "presentes sans elle. Les trois taches `par_dossier` sont calibrees "
            "pour vingt exigences ; un profil qui en porte une ou trois sort un "
            "chiffre surevalue, et l alerte le dit.",
        ],
    }
    rendu = json.dumps(document, ensure_ascii=False, indent=2) + "\n"

    if arguments.verifier:
        if not SORTIE.is_file():
            print()
            print(f"🔴 ABSENT : {SORTIE.relative_to(RACINE)}")
            return 2
        archive = SORTIE.read_text(encoding="utf-8")
        if archive == rendu:
            print()
            print(f"🟢 A JOUR : {SORTIE.relative_to(RACINE)} ({len(rendu)} caracteres)")
            return 0
        # ⚠ On ne dit pas seulement « different » : on dit SUR QUOI. Un
        # « different » nu envoie regenerer sans regarder, et c est ainsi qu une
        # derive se trouve validee d un coup de script.
        print()
        print(f"🔴 DERIVE : {SORTIE.relative_to(RACINE)} ne correspond plus")
        index = {
            (
                r.get("role"),
                r.get("categorie"),
                r.get("date_d_evaluation"),
                r.get("jeu_d_hypotheses"),
            ): r
            for r in (json.loads(archive).get("resultats") or [])
        }
        for recalcule in resultats:
            cle = (
                recalcule["role"],
                recalcule["categorie"],
                recalcule["date_d_evaluation"],
                recalcule["jeu_d_hypotheses"],
            )
            precedent = index.get(cle)
            if precedent is None:
                print(f"   NOUVEAU  {cle}")
                continue
            for champ in (
                "1_exigences_applicables",
                "5_heures_economisees_h",
                "6_etp_libere",
                "7_economies_brutes_eur",
                "alertes",
            ):
                avant, apres = precedent.get(champ), recalcule.get(champ)
                if avant != apres:
                    print(f"   {cle}")
                    print(f"      {champ} : {avant} -> {apres}")
        print()
        print("Relancer SANS --verifier pour reecrire, APRES avoir lu ci-dessus.")
        return 1

    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    SORTIE.write_text(rendu, encoding="utf-8", newline="\n")
    print()
    print(f"ecrit : {SORTIE.relative_to(RACINE)} ({SORTIE.stat().st_size} octets)")
    print(f"{len(resultats)} resultats = {len(PROFILS)} profils x {len(jeux)} jeux")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
