"""`E1` et `E2` — les provenances s'accordent, et aucun décompte n'est retapé.

CE QUE CE FICHIER VERROUILLE

Deux défauts mesurés le 2026-12-02, et ils ont la même forme : **un nombre qui
ne bouge pas avec la donnée, et qui se lit comme un fait**.

`EVIDENCE-PRODUIT-01` — dans un seul répertoire de corpus, deux artefacts
déclaraient deux provenances : `exigences.json` à `91dc62cf…` (41 exigences /
19 articles) et `analyse.json` à `af5a6330…` (30 / 17). C'est `analyse.json`
qui porte le numérateur de l'axe d'exhaustivité : l'axe publiait **17 / 119**
quand le référentiel en justifiait **19**.

🔴 Rien ne le détectait, et ce n'est pas un défaut de surveillance : **aucune
porte ne comparait les provenances entre elles**, et le script qui rafraîchit
`analyse.json` n'a aucun mode de vérification — il écrit, ou rien. Le contrôle
ne pouvait pas exister, même en principe.

`EVIDENCE-PRODUIT-04` — trois limites du jeu d'hypothèses affirmaient des
chiffres que **le même fichier** contredisait : « les SIX paramètres `simule` »
quand il y en a quatre *(et la phrase n'en énumérait que quatre)*, « vingt-et-un
paramètres, tous à l'état `hypothese` » quand il y en a douze portant `estime`
et `simule`, et « les trois jeux ne font PAS varier les durées » quand deux
facteurs les mettent à l'échelle en sens opposé.

⚠ Les trois allaient dans le sens **défavorable** à NeoMundi. C'est pour cela
qu'elles ont survécu : une limite trop prudente ne se relit pas.

TROIS PROPRIÉTÉS, ET CHACUNE EST MESURÉE

1. la porte de provenance **refuse** les six cas construits, dont le cas exact
   du 2026-12-02 — et elle **accepte** le cas légitime ;
2. les artefacts actifs du dépôt s'accordent **réellement**, aujourd'hui ;
3. les décomptes cités sont **dérivés** de la donnée, et aucune prose ne porte
   un nombre que la donnée contredit.

DÉPENDANCES : les artefacts du dépôt. Aucun réseau, aucun dépôt source.
"""

from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path
from typing import Any

import pytest

RACINE = Path(__file__).resolve().parents[1]
CORPUS = RACINE / "corpus" / "eu-ai-act" / "2026-07-27"
CORRESPONDANCES = RACINE / "correspondances" / "eu-ai-act" / "2026-07-27"
HYPOTHESES = RACINE / "economie" / "hypotheses" / "2026-12-01" / "hypotheses.json"
RESULTATS = RACINE / "economie" / "resultats" / "2026-12-01" / "resultats.json"
TACHES = RACINE / "economie" / "taches" / "2026-12-01" / "taches.json"


def _module(nom: str) -> Any:
    """Charge un script de `scripts/` comme module, sans l'installer."""
    chemin = RACINE / "scripts" / f"{nom}.py"
    specification = importlib.util.spec_from_file_location(nom, chemin)
    assert specification and specification.loader
    module = importlib.util.module_from_spec(specification)
    sys.modules[nom] = module
    specification.loader.exec_module(module)
    return module


def _lire(chemin: Path) -> dict[str, Any]:
    return json.loads(chemin.read_text(encoding="utf-8"))


# ------------------------------------------------- 1. la porte, et ses refus
def test_la_porte_de_provenance_REFUSE_les_six_cas_construits() -> None:
    """🔴 Le contrôle qui compte le plus de ce lot.

    Un garde-fou dont personne n'a mesuré le refus ne protège rien. La
    contre-épreuve reconstruit six cas dans un répertoire jetable — dont le cas
    **exact** du 2026-12-02, deux artefacts à deux commits — et exige de chacun
    son code de sortie.
    """
    assert _module("verifier_provenances").main(["--eprouver"]) == 0


def test_un_seul_artefact_rend_NON_TESTE_et_jamais_un_accord(
    tmp_path: Path,
) -> None:
    """⚠ Un contrôle qui passe parce qu'il n'a pas pu s'exécuter est pire
    qu'absent. `3`, donc, et pas `0`."""
    module = _module("verifier_provenances")
    corpus = tmp_path / "corpus"
    corpus.mkdir()
    (corpus / "exigences.json").write_text(
        json.dumps({"provenance": {"commit": "a", "sha256": "b"}}),
        encoding="utf-8",
    )
    code, lignes = module.verifier(corpus, tmp_path / "absent")
    assert code == 3
    assert any("NON TESTE" in x for x in lignes)


def test_la_porte_compare_les_TROIS_champs_et_pas_un_seul() -> None:
    """Le commit dit d'où, l'empreinte dit quoi, la révision dit quel contenu.

    🔴 Un commit identique avec une empreinte différente est un dépôt réécrit ;
    une empreinte identique avec une révision différente est une étiquette qui
    ment. Les deux doivent crier, donc les trois champs sont comparés.
    """
    module = _module("verifier_provenances")
    assert module.CHAMPS == (
        "commit",
        "sha256",
        "referential_content_revision",
    )


# ------------------------------- 2. les artefacts du dépôt s'accordent VRAIMENT
def test_les_artefacts_actifs_du_depot_s_ACCORDENT() -> None:
    """La propriété que `EVIDENCE-PRODUIT-01` violait."""
    module = _module("verifier_provenances")
    code, lignes = module.verifier(CORPUS, CORRESPONDANCES)
    assert code == 0, "\n".join(lignes)


def test_l_etat_ANTERIEUR_est_exclu_et_l_exclusion_est_IMPRIMEE() -> None:
    """⚠ Une exclusion qu'on ne voit pas est une couverture qu'on surestime.

    `v0` porte légitimement une autre provenance ; l'inclure ferait crier la
    porte à tort, et un garde-fou qui crie à tort finit désarmé. Mais son
    exclusion est **dite** à chaque exécution.
    """
    module = _module("verifier_provenances")
    _, lignes = module.verifier(CORPUS, CORRESPONDANCES)
    assert any("IGNORE" in x and "v0" in x for x in lignes)


def test_les_correspondances_ACTIVES_portent_une_provenance() -> None:
    """`EVIDENCE-PRODUIT-07` : c'était le seul artefact dérivé sans provenance,
    et il compose chaque heure annoncée."""
    actif = _lire(CORRESPONDANCES / "v1" / "correspondances.json")
    assert actif["statut_de_version"] == "active"
    provenance = actif["provenance"]
    for champ in ("depot", "commit", "sha256", "octets", "chemin"):
        assert provenance.get(champ), f"`{champ}` manque a la provenance"
    assert provenance["referential_content_revision"]
    assert provenance["ce_que_cette_provenance_N_ETABLIT_PAS"]


def test_l_axe_1_est_desormais_19_sur_119_et_41_exigences() -> None:
    """Le chiffre que la dérive cachait. ⚠ Exact, jamais `>=`."""
    analyse = _lire(CORPUS / "analyse.json")["decomptes"]
    assert analyse["articles_du_corpus"] == 119
    # 🔴 19 -> 28 le 2026-12-06 : les 10 derniers articles candidats.
    assert analyse["articles_avec_exigences_extraites"] == 28
    # 🔴 100 -> 91 le 2026-12-06 (119 - 28).
    assert analyse["articles_non_analyses"] == 91
    # 🔴 41 -> 51 le 2026-12-06.
    assert analyse["exigences_atomiques"] == 51
    # 🔴 Et l'accord avec son voisin, qui est tout l'objet du lot.
    exigences = _lire(CORPUS / "exigences.json")["decomptes"]
    assert exigences["exigences"] == 51
    assert exigences["articles_distincts"] == 28


# ---------------------------------------- 3. aucun décompte retapé dans la prose
NOMBRES_ECRITS = re.compile(
    r"\b(deux|trois|quatre|cinq|six|sept|huit|neuf|dix|onze|douze|treize|"
    r"quatorze|quinze|seize|vingt|vingt-et-un|trente|quarante)\b"
    r"\s+(parametres?|durees?)\b",
    re.IGNORECASE,
)
CHIFFRES = re.compile(r"\b\d+\s+(parametres?|durees?)\b", re.IGNORECASE)


@pytest.mark.parametrize(
    "cible", [HYPOTHESES, TACHES, RESULTATS], ids=lambda p: p.parent.parent.name
)
def test_aucune_prose_ne_porte_un_decompte_de_parametres_ou_de_durees(
    cible: Path,
) -> None:
    """🔴 La règle qui ferme `EVIDENCE-PRODUIT-04` pour de bon.

    Interdire la **forme** plutôt que corriger les trois occurrences : une
    correction se refait, une forme interdite ne revient pas. ⚠ Le texte peut
    toujours **citer l'ancienne erreur** — c'est une information —, donc seules
    les affirmations au présent sont visées, repérées par l'absence du marqueur
    historique dans la phrase.
    """
    document = json.loads(cible.read_text(encoding="utf-8"))
    fautes: list[str] = []

    def parcourir(objet: Any) -> None:
        if isinstance(objet, dict):
            for valeur in objet.values():
                parcourir(valeur)
        elif isinstance(objet, list):
            for valeur in objet:
                parcourir(valeur)
        elif isinstance(objet, str):
            for phrase in re.split(r"(?<=[.!?])\s+", objet):
                historique = any(
                    marqueur in phrase
                    for marqueur in (
                        "a dit",
                        "a annonce",
                        "annoncait",
                        "affirmait",
                        "precedente",
                        "EVIDENCE-PRODUIT",
                    )
                )
                if historique:
                    continue
                if NOMBRES_ECRITS.search(phrase) or CHIFFRES.search(phrase):
                    fautes.append(phrase.strip()[:160])

    parcourir(document)
    assert not fautes, (
        f"{cible.name} : un decompte est ECRIT dans la prose au lieu d etre "
        f"derive --\n" + "\n".join(f"  - {f}" for f in fautes)
    )


def test_les_decomptes_sont_DERIVES_et_concordent_avec_la_donnee() -> None:
    """Le bloc dérivé dit la vérité, et c'est vérifiable depuis la donnée."""
    derives = _lire(RESULTATS)["decomptes_derives"]
    jeux = _lire(HYPOTHESES)["jeux"]
    assert len(derives["hypotheses_par_jeu"]) == len(jeux)
    for jeu in jeux:
        attendu: dict[str, int] = {}
        for valeur in jeu["parametres"].values():
            attendu[valeur["etat"]] = attendu.get(valeur["etat"], 0) + 1
        rendu = derives["hypotheses_par_jeu"][jeu["id"]]
        assert rendu["parametres"] == len(jeu["parametres"])
        assert rendu["par_etat"] == dict(sorted(attendu.items()))

    # 🔴 Et le fait que la prose niait : les facteurs varient bien.
    facteurs = derives["facteurs_par_jeu"]
    references = {v["facteur_duree_de_reference"] for v in facteurs.values()}
    residuels = {v["facteur_residuel"] for v in facteurs.values()}
    assert len(references) == 3, "les trois jeux doivent varier la reference"
    assert len(residuels) == 3, "les trois jeux doivent varier le residuel"


def test_aucun_parametre_ni_duree_n_atteint_l_etat_mesure() -> None:
    """⚠ Le fait le plus important du lot économique, et il reste vrai.

    Il est dit par un champ **dérivé**, pas par une phrase : `C06` reste
    nécessaire, et la simulation n'est pas une mesure.
    """
    derives = _lire(RESULTATS)["decomptes_derives"]
    assert derives["aucune_duree_ni_parametre_n_atteint"] == "mesure"
    assert "mesure" not in derives["durees_par_etat"]
    for rendu in derives["hypotheses_par_jeu"].values():
        assert "mesure" not in rendu["par_etat"]


def test_l_etat_hypothese_a_DISPARU_du_domaine_ferme() -> None:
    """Le domaine est fermé à six valeurs depuis le 2026-12-01, et `hypothese`
    n'en fait pas partie. Une prose qui le cite décrit un domaine révolu."""
    from neomundi_coverage.economie import ETATS

    assert "hypothese" not in ETATS
    assert ETATS == (
        "simule",
        "estime",
        "declare",
        "extrapole",
        "mesure",
        "valide",
    )
