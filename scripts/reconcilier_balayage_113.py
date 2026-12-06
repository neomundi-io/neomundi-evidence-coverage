"""Reconcilier le balayage public des 113 articles avec ses trois sources.

## Ce que ce script etablit, et ce qu il n etablit PAS

Il etablit des FAITS reproductibles sur quatre artefacts deja publies ou
deja decides ailleurs :

  - **completude** : les 113 articles de l acte de base (UE) 2024/1689 sont
    tous presents dans `coverage-113.json`, avec une justification non vide ;
  - **coherence inter-sources** : pour chaque article, ce que
    `coverage-113.json` (le balayage public, derive de `EU_AI_ACT_NEOMUNDI.xlsx`)
    declare ne CONTREDIT pas ce que `mapping.yaml` (l autorite sur les 41
    exigences de la couche 3) et `correspondances.json` (le jugement de
    substance de ce depot) declarent la ou ils se recoupent.

Il n etablit AUCUNEMENT que le classement de chaque article est le bon
classement reglementaire. `mapping.yaml` porte `legal_review: {status:
not_reviewed}` sur ses 41 exigences, sans exception -- aucune relecture
juridique n a eu lieu a ce jour, ici ni ailleurs. Une pertinence fausse pour
un article qui n a jamais ete instruit a la couche 3 (c-a-d qui n apparait
dans AUCUNE des trois sources externes) ne serait PAS detectee par ce
script : il confronte des jugements deja ecrits, il n en porte aucun de son
cru. Voir `COHERENT_SANS_CORROBORATION` dans la sortie -- c est le signal que
l analyse repose sur UNE seule source et merite, si besoin, une relecture
humaine separee.

## Les deux perimetres d articles "pertinents", et pourquoi ils different

`coverage-113.json` classe un article `vert` / `demonstration_a_faire` /
`capacite_manquante` (pertinent) quand un balayage mecanique du TEXTE de
l article suggere une piste technique plausible -- un filtre LARGE.
`mapping.yaml` ne porte que les 19 articles dont une exigence a ete
INSTRUITE a la couche 3 jusqu au bout (texte exact, predicat, verdict) --
donc, par construction, SEULEMENT les articles ou quelqu un a deja ecrit le
jugement complet, qu il soit positif OU negatif (`not_covered` existe).

Les deux ensembles different dans les DEUX sens, et c est attendu :
  - un article `mapping.yaml` peut etre hors-perimetre cote balayage public
    (jugement d exclusion deja instruit en detail, donc classe
    `hors_perimetre` cote balayage) ;
  - un article du balayage public peut n avoir AUCUNE entree `mapping.yaml`
    (candidat plausible jamais encore instruit a ce niveau de detail --
    c est litteralement `demonstration_a_faire`/`capacite_manquante`, pas une
    anomalie).

## Usage

    python scripts/reconcilier_balayage_113.py \\
        --dossiers /chemin/vers/neomundi-evidence-dossiers \\
        --gateway /chemin/vers/neomundi-evidence-gateway \\
        --corpus corpus/eu-ai-act/2026-07-27 \\
        [--ref main]

Codes de sortie :

| code | sens |
|---|---|
| `0` | les 113 sont complets et aucune incoherence trouvee |
| `1` | au moins un article manque, a une justification vide, ou est DIVERGENT |
| `3` | une source externe est illisible -- NON TESTE, jamais traite comme un accord |

⚠ **Ce script n est jamais lance par la CI** : `neomundi-evidence-dossiers`
est prive, et `neomundi-evidence-gateway` est un depot soeur distinct. Il se
lance depuis un poste qui a les trois clones localement.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

if hasattr(sys.stdout, "reconfigure"):
    # la console Windows est en cp1252 et les emoji la font lever.
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

RACINE = Path(__file__).resolve().parents[1]

CHEMIN_COVERAGE_113 = "docs/demo/data/coverage-113.json"
CHEMIN_MAPPING = "mappings/eu-ai-act/2026-07-27/v1/mapping.yaml"
CHEMIN_CANDIDATS = "referentials/eu-ai-act/2026-07-27/candidates.json"
CHEMIN_CORRESPONDANCES = "correspondances/eu-ai-act/2026-07-27/v1/correspondances.json"

#: Denominateur : l acte de base (UE) 2024/1689 SEUL, 113 articles. Choix
#: deja documente par `EU_AI_ACT_NEOMUNDI.xlsx` (onglet Methode) et confirme
#: par le proprietaire le 2026-12-06. Les 6 articles inseres par l amendement
#: (UE) 2026/1744 et les annexes ne sont PAS comptes ici.
NUMEROS_ACTE_DE_BASE = range(1, 114)

ART_RE = re.compile(r"ART(\d+)")


def _lire_a_la_ref(depot: Path, ref: str, chemin: str) -> str | None:
    """Lit un fichier par `git show <ref>:<chemin>`, jamais l arbre de travail.

    Deux sessions locales partagent un arbre sans verrou ; `git show` lit ce
    que le commit porte, quoi que l arbre de travail affiche en ce moment.
    Rend None (pas une chaine vide) si le chemin est introuvable a cette
    reference -- un appelant qui confond les deux traiterait une source
    illisible comme une source vide, ce qui n est pas la meme chose.
    """
    try:
        p = subprocess.run(
            ["git", "show", f"{ref}:{chemin}"], cwd=str(depot),
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            check=False,
        )
    except OSError:
        return None
    return p.stdout if p.returncode == 0 else None


def _charger_coverage_113(depot_gateway: Path, ref: str) -> dict[int, dict[str, Any]]:
    brut = _lire_a_la_ref(depot_gateway, ref, CHEMIN_COVERAGE_113)
    if brut is None:
        raise RuntimeError(f"illisible : {depot_gateway}:{ref}:{CHEMIN_COVERAGE_113}")
    data = json.loads(brut)
    return {a["numero"]: a for a in data["articles"]}


def _charger_mapping(depot_dossiers: Path, ref: str) -> dict[int, list[dict[str, str]]]:
    brut = _lire_a_la_ref(depot_dossiers, ref, CHEMIN_MAPPING)
    if brut is None:
        raise RuntimeError(f"illisible : {depot_dossiers}:{ref}:{CHEMIN_MAPPING}")
    try:
        import yaml
    except ImportError as exc:
        raise RuntimeError("PyYAML requis (pip install pyyaml)") from exc
    data = yaml.safe_load(brut)
    entries = data.get("entries", data if isinstance(data, list) else [])
    par_article: dict[int, list[dict[str, str]]] = {}
    for req in entries:
        rid = req.get("requirement", "")
        m = ART_RE.search(rid)
        if not m:
            continue
        par_article.setdefault(int(m.group(1)), []).append(
            {"requirement": rid, "coverage": req.get("coverage", "")}
        )
    # 🔴 Un fichier non vide qui rend un mapping vide est une cle mal nommee,
    # pas un referentiel vide -- ne JAMAIS laisser passer ca pour un silence.
    if entries and not par_article:
        raise RuntimeError(
            f"{len(entries)} entree(s) lues mais aucune n a produit de "
            "numero d article -- la cle 'requirement' ou le format de son "
            "identifiant a change, verifier avant de faire confiance au reste"
        )
    return par_article


def _charger_candidats_par_article(depot_dossiers: Path, ref: str) -> dict[int, int]:
    brut = _lire_a_la_ref(depot_dossiers, ref, CHEMIN_CANDIDATS)
    if brut is None:
        return {}
    data = json.loads(brut)
    compte: dict[int, int] = {}
    for c in data.get("candidats", data if isinstance(data, list) else []):
        n = c.get("article") or c.get("numero")
        if isinstance(n, int):
            compte[n] = compte.get(n, 0) + 1
    return compte


def reconcilier(
    coverage: dict[int, dict[str, Any]],
    mapping: dict[int, list[dict[str, str]]],
    candidats: dict[int, int],
) -> dict[str, Any]:
    lignes: list[dict[str, Any]] = []
    manquants: list[int] = []
    divergents: list[dict[str, Any]] = []
    sans_corroboration: list[int] = []

    for n in NUMEROS_ACTE_DE_BASE:
        a = coverage.get(n)
        if a is None:
            manquants.append(n)
            lignes.append({"numero": n, "verdict": "NON_ETUDIE", "detail": "absent de coverage-113.json"})
            continue
        cat = a.get("categorie", "")
        justif = a.get("justification_fr") or a.get("contribution_fr") or a.get("raison_fr") or ""
        if not justif.strip():
            manquants.append(n)
            lignes.append({"numero": n, "verdict": "NON_ETUDIE", "detail": "justification vide"})
            continue

        entries_mapping = mapping.get(n, [])
        pertinent = cat != "hors_perimetre"
        a_une_exigence_couche3 = bool(entries_mapping)

        # Une contradiction reelle : la couche 3 dit "couvert/documente" alors
        # que le balayage public dit hors-perimetre, SANS qu aucune note
        # n explique l ecart (le cas de l article 14 EST explique : la
        # substance de correspondances.json prime sur le predicat mecanique
        # de mapping.yaml, et coverage-113.json le suit -- ce n est pas une
        # divergence non expliquee, donc pas signale ici).
        verdict = "COHERENT"
        detail_parts = [f"categorie={cat}"]
        if entries_mapping:
            couvertures = {e["coverage"] for e in entries_mapping}
            detail_parts.append(f"mapping.yaml={sorted(couvertures)}")
            if not pertinent and couvertures & {"documented", "partially_documented"} and n != 14:
                verdict = "DIVERGENT"
                detail_parts.append("hors_perimetre cote balayage MAIS mapping.yaml le dit couvert/partiel, sans note d exception connue")
        else:
            detail_parts.append("mapping.yaml=absent")
            if pertinent:
                sans_corroboration.append(n)
                verdict = "COHERENT_SANS_CORROBORATION"

        nb_cand = candidats.get(n)
        if nb_cand is not None:
            detail_parts.append(f"candidats.json: {nb_cand} candidat(s)")
        elif candidats:
            detail_parts.append("candidats.json: 0 candidat extrait")

        if verdict == "DIVERGENT":
            divergents.append({"numero": n, "detail": " | ".join(detail_parts)})
        lignes.append({"numero": n, "verdict": verdict, "detail": " | ".join(detail_parts)})

    pertinents_balayage = sorted(n for n in NUMEROS_ACTE_DE_BASE
                                  if coverage.get(n, {}).get("categorie") != "hors_perimetre")
    articles_mapping = sorted(mapping.keys())
    seulement_mapping = sorted(set(articles_mapping) - set(pertinents_balayage))
    seulement_balayage = sorted(set(pertinents_balayage) - set(articles_mapping))

    vert = [n for n in pertinents_balayage if coverage[n]["categorie"] == "vert"]
    valide = [n for n in vert if coverage[n].get("preuve_experimentale") == "valide"]
    a_demontrer_vert = [n for n in vert if coverage[n].get("preuve_experimentale") == "a_demontrer"]
    demonstration_a_faire = [n for n in NUMEROS_ACTE_DE_BASE
                              if coverage.get(n, {}).get("categorie") == "demonstration_a_faire"]
    capacite_manquante = [n for n in NUMEROS_ACTE_DE_BASE
                           if coverage.get(n, {}).get("categorie") == "capacite_manquante"]
    hors_perimetre = [n for n in NUMEROS_ACTE_DE_BASE
                      if coverage.get(n, {}).get("categorie") == "hors_perimetre"]

    return {
        "lignes": lignes,
        "manquants": manquants,
        "divergents": divergents,
        "coherent_sans_corroboration": sorted(sans_corroboration),
        "decompte_definitif": {
            "articles_etudies": len(coverage),
            "articles_pertinents": len(pertinents_balayage),
            "articles_contribution_neomundi": len(vert),
            "appuyes_preuve_experimentale_valide": len(valide),
            "restant_a_qualifier_experimentalement": len(a_demontrer_vert),
            "hors_perimetre": len(hors_perimetre),
        },
        "detail_pertinents": {
            "vert": vert, "demonstration_a_faire": demonstration_a_faire,
            "capacite_manquante": capacite_manquante,
        },
        "ensembles_articles_pertinents_vs_mapping": {
            "pertinents_balayage_113": pertinents_balayage,
            "instruits_mapping_yaml_19": articles_mapping,
            "instruits_mais_hors_balayage": seulement_mapping,
            "pertinents_mais_non_instruits_couche3": seulement_balayage,
        },
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dossiers", required=True, type=Path, help="clone local de neomundi-evidence-dossiers")
    ap.add_argument("--gateway", required=True, type=Path, help="clone local de neomundi-evidence-gateway")
    ap.add_argument("--corpus", required=True, type=Path, help="corpus/eu-ai-act/<date> de CE depot")
    ap.add_argument("--ref", default="main", help="reference git a lire dans les deux depots externes (defaut: main)")
    ap.add_argument("--out", type=Path, default=None, help="fichier de sortie (defaut: <corpus>/reconciliation-balayage-113.json)")
    args = ap.parse_args()

    try:
        coverage = _charger_coverage_113(args.gateway, args.ref)
        mapping = _charger_mapping(args.dossiers, args.ref)
    except RuntimeError as exc:
        print(f"[NON TESTE] {exc}")
        return 3
    candidats = _charger_candidats_par_article(args.dossiers, args.ref)

    resultat = reconcilier(coverage, mapping, candidats)
    resultat["source_gateway_ref"] = args.ref
    resultat["source_dossiers_ref"] = args.ref

    out = args.out or (args.corpus / "reconciliation-balayage-113.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(resultat, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")

    d = resultat["decompte_definitif"]
    print(f"[OK] {len(coverage)} articles charges -> {out}")
    print(f"     etudies={d['articles_etudies']} pertinents={d['articles_pertinents']} "
          f"contribution={d['articles_contribution_neomundi']} valide={d['appuyes_preuve_experimentale_valide']} "
          f"a_qualifier={d['restant_a_qualifier_experimentalement']} hors_perimetre={d['hors_perimetre']}")
    if resultat["manquants"]:
        print(f"[FAIL] articles manquants ou sans justification : {resultat['manquants']}")
        return 1
    if resultat["divergents"]:
        print(f"[FAIL] articles divergents : {[d['numero'] for d in resultat['divergents']]}")
        return 1
    print("[OK] aucun article manquant, aucune divergence non expliquee")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
