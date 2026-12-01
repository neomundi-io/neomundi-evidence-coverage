"""Produire la FILE DE TRAVAIL que la couche 3 doit instruire — sans forker.

## 🔴 Pourquoi ce script existe

C03 demande la couverture **exhaustive** du referentiel. Mesure : le
referentiel de la couche 3 porte **30 exigences sur 17 articles**, et la couche
4 en importe **100 %**. Le plafond n est donc pas l effort de la couche 4 :
c est le **referentiel**.

🔴 **Et l etendre depuis ici serait le forker.** La mission l interdit
explicitement, et avec raison : deux referentiels divergeraient, et le dossier
de preuve d un client ne saurait plus auquel se referer.

🟢 **Ce que la couche 4 peut legitimement faire** : dire a la couche 3 **ou
regarder**, en s appuyant sur l analyse des dispositions qu elle a deja
produite — 781 phrases normatives, 132 obligations d operateur, 44 articles
concernes.

## Ce que cette file EST et N EST PAS

| | |
|---|---|
| 🟢 elle est | une liste d articles portant une obligation d **operateur** et **absents** du referentiel |
| 🔴 elle n est PAS | une liste d exigences. Decomposer un article en exigences atomiques est un acte d **interpretation**, et il appartient a la couche 3 |
| 🔴 elle n est PAS | une validation juridique, ni une priorisation commerciale |

⚠ Elle est **mecanique** : elle sort du comptage des verbes normatifs par
destinataire, pas d un jugement. Un article peut y figurer et ne rien valoir --
c est a la relecture de le dire.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]

RACINE = Path(__file__).resolve().parents[1]
CORPUS = RACINE / "corpus" / "eu-ai-act" / "2026-07-27"
SORTIE = CORPUS / "file-de-travail-couche-3.json"


def main() -> int:
    analyseur = argparse.ArgumentParser(description=__doc__)
    analyseur.add_argument("--verifier", action="store_true")
    arguments = analyseur.parse_args()

    from neomundi_coverage.niveaux import charger as charger_niveaux

    cascade = charger_niveaux(CORPUS)
    dispositions = json.loads(
        (CORPUS / "dispositions.json").read_text(encoding="utf-8")
    )
    exigences = json.loads((CORPUS / "exigences.json").read_text(encoding="utf-8"))

    instruits = {str(e["article"]) for e in exigences["exigences"]}
    decomptes = cascade.decomptes()

    # Les articles portant au moins une obligation d OPERATEUR, mesures par
    # l analyse des dispositions.
    # 🔴 DEUX perimetres, et jamais confondus.
    #
    # ⚠ Ma premiere version les additionnait, et la file annoncait « 44 a
    # instruire » alors que la mesure de reference dit « 44 articles a
    # obligation d operateur » AU TOTAL -- dont 17 deja instruits. Un lecteur
    # ne pouvait pas reconcilier les deux nombres.
    #
    # | perimetre | critere | total |
    # |---|---|---|
    # | STRICT | au moins une phrase dont le destinataire est l operateur SEUL | 44 |
    # | LARGE | l operateur est l UN des destinataires | 55 |
    strict: dict[str, int] = {}
    large: dict[str, int] = {}
    indetermines: dict[str, int] = {}
    for article in dispositions["articles"]:
        numero = str(article["numero"])
        classes = article["par_classe"]
        operateur = int(classes.get("operateur", 0))
        plusieurs = int(classes.get("plusieurs_classes", 0))
        if operateur:
            strict[numero] = operateur
        if operateur + plusieurs:
            large[numero] = operateur + plusieurs
        indetermine = int(classes.get("indetermine", 0))
        if indetermine:
            indetermines[numero] = indetermine

    def file_de(source: dict[str, int]) -> list[dict[str, object]]:
        return sorted(
            (
                {
                    "article": article,
                    "obligations_d_operateur": nombre,
                    "phrases_a_destinataire_indetermine": indetermines.get(
                        article, 0
                    ),
                }
                for article, nombre in source.items()
                if article not in instruits
            ),
            key=lambda x: (-int(x["obligations_d_operateur"]), str(x["article"])),
        )

    a_instruire = file_de(strict)
    a_instruire_large = file_de(large)

    # 🔴 LE constat que ce calcul fait remonter : combien d articles DEJA
    # instruits ne portent AUCUNE obligation d operateur detectable
    # mecaniquement ?
    hors_analyse = sorted(instruits - set(large))

    # ⚠ Les articles DEJA instruits mais dont des phrases restent a
    # destinataire indetermine : ils ne sont pas « faits » pour autant.
    a_completer = sorted(
        (
            {
                "article": article,
                "obligations_d_operateur": large.get(article, 0),
                "phrases_a_destinataire_indetermine": nombre,
            }
            for article, nombre in indetermines.items()
            if article in instruits
        ),
        key=lambda x: (-int(x["phrases_a_destinataire_indetermine"]), str(x["article"])),
    )

    document = {
        "document": "file-de-travail-couche-3",
        "schema_version": 1,
        "corpus_id": exigences["corpus_id"],
        "corpus_version": exigences["corpus_version"],
        "ce_que_ce_fichier_est": (
            "La liste des articles portant une obligation d OPERATEUR et "
            "ABSENTS du referentiel de la couche 3. Une demande de travail, "
            "adressee a la couche 3."
        ),
        "ce_que_ce_fichier_N_EST_PAS": [
            "🔴 Ce n est PAS une extension du referentiel, et la couche 4 n en "
            "produira aucune : etendre un referentiel depuis un consommateur "
            "serait le FORKER, et deux referentiels divergeraient.",
            "🔴 Ce n est PAS une liste d exigences. Decomposer un article en "
            "exigences atomiques est un acte d INTERPRETATION, qui appartient "
            "a la couche 3 puis a la relecture juridique.",
            "⚠ Ce n est PAS une priorisation. L ordre est celui du nombre "
            "d obligations mesurees, ce qui est un critere mecanique -- pas un "
            "jugement sur l importance.",
        ],
        "pourquoi_cette_demande_existe": (
            f"🔴 Mesure : le referentiel porte {len(exigences['exigences'])} "
            f"exigences sur {len(instruits)} articles, et la couche 4 en "
            "importe 100 %. Le plafond de la couverture n est donc pas "
            "l effort de la couche 4 : c est le referentiel. Dire ou regarder "
            "est la seule contribution utile que la couche 4 puisse apporter "
            "sans franchir la frontiere."
        ),
        "les_deux_perimetres": {
            "pourquoi_deux": (
                "🔴 Un article peut porter une obligation dont le destinataire "
                "est l operateur SEUL, ou l un de plusieurs. Les additionner "
                "rendait la file incoherente avec la mesure de reference : "
                "elle annoncait « 44 a instruire » quand la reference dit "
                "« 44 articles AU TOTAL », dont 17 deja instruits."
            ),
            "strict": {
                "critere": "au moins une phrase dont le destinataire est l operateur SEUL",
                "total": len(strict),
                "deja_instruits": len(instruits & set(strict)),
                "a_instruire": len(a_instruire),
            },
            "large": {
                "critere": "l operateur est l UN des destinataires",
                "total": len(large),
                "deja_instruits": len(instruits & set(large)),
                "a_instruire": len(a_instruire_large),
            },
        },
        "le_constat_le_plus_IMPORTANT": {
            "enonce": (
                f"🔴 {len(hors_analyse)} des {len(instruits)} articles deja "
                "instruits par la couche 3 ne portent AUCUNE obligation "
                "d operateur detectable mecaniquement."
            ),
            "articles": hors_analyse,
            "ce_que_cela_veut_dire": (
                "🔴 Ma file mecanique n est donc PAS un sur-ensemble de ce qui "
                "compte. L interpretation humaine de la couche 3 va au-dela de "
                "ce qu une analyse de sujet grammatical trouve -- ce qui est "
                "legitime, un lecteur lit mieux qu une expression rationnelle. "
                "⚠ Mais la consequence est qu on ne peut PAS conclure "
                "« 33 articles restent » : il reste 33 articles que la machine "
                "voit, PLUS un nombre inconnu qu elle ne voit pas."
            ),
        },
        "mesures_de_reference": {
            "articles_du_corpus": decomptes["denominateur"],
            "articles_a_obligation_d_operateur_STRICT": decomptes[
                "articles_a_obligation_d_operateur"
            ],
            "articles_deja_instruits": len(instruits),
            "articles_deja_instruits_a_completer": len(a_completer),
            "phrases_normatives": decomptes["phrases_normatives"],
            "obligations_operateur": decomptes["obligations_operateur"],
            "phrases_a_destinataire_indetermine": decomptes[
                "phrases_a_destinataire_indetermine"
            ],
        },
        "articles_a_instruire_perimetre_STRICT": a_instruire,
        "articles_a_instruire_perimetre_LARGE": a_instruire_large,
        "articles_deja_instruits_a_completer": a_completer,
        "limites": [
            "🔴 La classification des destinataires est MECANIQUE : elle sort du "
            "sujet grammatical des phrases normatives. Un article peut figurer "
            "ici et ne rien valoir -- c est a la relecture de le dire.",
            f"⚠ {decomptes['phrases_a_destinataire_indetermine']} phrases "
            "normatives sur "
            f"{decomptes['phrases_normatives']} ont un destinataire "
            "INDETERMINE. Ce n est pas une absence d obligation : c est une "
            "absence de certitude sur qui la porte, et elle est comptee a part.",
            f"🔴 {len(hors_analyse)} articles instruits echappent a l analyse "
            "mecanique. La file n est donc pas un sur-ensemble : elle dit ou "
            "regarder, pas tout ce qu il reste.",
            "⚠ Les annexes ne figurent pas dans cette file. L annexe IV porte "
            "la liste des elements de documentation technique attendus -- le "
            "gisement le plus dense du texte -- et sa decomposition demande une "
            "methode differente de celle des articles.",
        ],
    }

    rendu = json.dumps(document, ensure_ascii=False, indent=2) + "\n"
    if arguments.verifier:
        if not SORTIE.is_file():
            print(f"🔴 ABSENT : {SORTIE.relative_to(RACINE)}")
            return 2
        if SORTIE.read_text(encoding="utf-8") == rendu:
            print(f"🟢 A JOUR : {SORTIE.relative_to(RACINE)}")
            return 0
        print(f"🔴 DERIVE : {SORTIE.relative_to(RACINE)} ne correspond plus")
        return 1

    SORTIE.write_text(rendu, encoding="utf-8", newline="\n")
    print(f"ecrit : {SORTIE.relative_to(RACINE)}")
    print(f"  articles deja instruits                : {len(instruits)}")
    print(f"  perimetre STRICT : {len(strict):>3} au total, "
          f"{len(instruits & set(strict)):>2} instruits, {len(a_instruire):>2} a instruire")
    print(f"  perimetre LARGE  : {len(large):>3} au total, "
          f"{len(instruits & set(large)):>2} instruits, {len(a_instruire_large):>2} a instruire")
    print(f"  🔴 instruits mais INVISIBLES a l analyse : {len(hors_analyse)} "
          f"-- {', '.join(hors_analyse)}")
    print(f"  articles instruits a COMPLETER         : {len(a_completer)}")
    print()
    print("  les dix premiers a instruire (perimetre strict) :")
    for entree in a_instruire[:10]:
        print(
            f"    article {entree['article']!s:>4}  "
            f"{entree['obligations_d_operateur']:>2} obligation(s) d operateur, "
            f"{entree['phrases_a_destinataire_indetermine']:>2} indeterminee(s)"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
