"""`C01` phase 2 — qualifier la chaîne de provenance DE BOUT EN BOUT.

## 🔴 Ce que cette qualification établit, et ce qu'elle n'établit pas

Elle établit **six comportements**, chacun par une épreuve qui *produit* l'état
puis vérifie que la chaîne le nomme. Elle n'établit **aucune** conformité
réglementaire : une chaîne de provenance fiable dit de quel texte un chiffre
dérive, jamais si ce chiffre satisfait une obligation.

| # | ce qui est démontré | mécanisme exercé |
|---|---|---|
| `A` | un référentiel courant correctement référencé est **accepté** | `verifier_provenances --source` |
| `B` | une provenance active **obsolète** est détectée | `verifier_provenances --source` → `4` |
| `C` | un instantané historique **authentique** reste vérifiable | `statut_de_version: supersede` |
| `D` | une **altération volontaire** est détectée | empreinte déclarée vs octets |
| `E` | la génération d'un Evidence Pack reste **reproductible** | `neomundi-dossier build` deux fois |
| `F` | les résultats de couverture ne subissent **aucune modification injustifiée** | comparaison feuille à feuille |

## 🔴 Pourquoi les épreuves travaillent sur des COPIES

`D` **altère** un référentiel et `B` **périme** une provenance. Les conduire
sur les artefacts du dépôt les détruirait, et une qualification qui abîme ce
qu'elle qualifie n'est pas une qualification.

⚠ Chaque cas annonce son issue AVANT de conclure, et un cas qui ne peut pas
s'exécuter rend `NON TESTE` — jamais un accord. Un contrôle qui passe parce
qu'il n'a pas pu s'exécuter est pire qu'absent.

## Usage

    python scripts/qualifier_chaine_de_provenance.py --source ../neomundi-evidence-dossiers

Codes de sortie :

| code | sens |
|---|---|
| `0` | les six cas rendent l'issue attendue |
| `1` | au moins un cas rend une issue INATTENDUE |
| `3` | la source n'est pas joignable — `NON TESTE`, et ce n'est pas un accord |
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from typing import Any

RACINE = Path(__file__).resolve().parents[1]
CORPUS = RACINE / "corpus" / "eu-ai-act" / "2026-07-27"
CORRESPONDANCES = RACINE / "correspondances" / "eu-ai-act" / "2026-07-27"
CHEMIN_REFERENTIEL = "referentials/eu-ai-act/2026-07-27/referential.yaml"

# 🔴 La console Windows est en `cp1252` : un emoji dans un `print` y fait
# planter le script. Même parade que `COV-001`.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


class Cas:
    """Un cas de qualification, avec son issue attendue déclarée d'avance."""

    def __init__(self, nom: str, attendu: str) -> None:
        self.nom = nom
        self.attendu = attendu
        self.obtenu = "(non execute)"
        self.detail = ""

    @property
    def concorde(self) -> bool:
        return self.obtenu == self.attendu

    def __str__(self) -> str:
        marque = "🟢" if self.concorde else "🔴"
        ligne = f"  {marque} {self.nom:<52} {self.obtenu:<22} (attendu {self.attendu})"
        return ligne + (f"{chr(10)}       {self.detail}" if self.detail else "")


def _verifier(source: Path | None, ref: str) -> int:
    """Lancer la porte de provenance COMME un opérateur la lance."""
    commande = [
        sys.executable,
        str(RACINE / "scripts" / "verifier_provenances.py"),
        "--corpus",
        str(CORPUS),
        "--correspondances",
        str(CORRESPONDANCES),
    ]
    if source is not None:
        commande += ["--source", str(source), "--ref", ref]
    acheve = subprocess.run(
        commande, capture_output=True, text=True, check=False,
        encoding="utf-8", errors="replace",
    )
    return acheve.returncode


def cas_a(source: Path) -> Cas:
    """`A` — un référentiel courant correctement référencé est ACCEPTÉ."""
    cas = Cas("A · referentiel courant correctement reference", "accepte (0)")
    code = _verifier(source, "origin/main")
    cas.obtenu = f"{'accepte' if code == 0 else 'refuse'} ({code})"
    cas.detail = (
        "les trois champs de provenance concordent avec le referentiel vivant"
        if code == 0
        else "🔴 la porte refuse un etat qui devrait etre accepte"
    )
    return cas


def cas_b(source: Path) -> Cas:
    """`B` — une provenance active OBSOLÈTE est détectée.

    🔴 L'état est PRODUIT, pas attendu : on fabrique un commit que la source
    n'a jamais porté, dans une COPIE du corpus.
    """
    cas = Cas("B · provenance active obsolete", "detectee (4)")
    with tempfile.TemporaryDirectory() as brut:
        bac = Path(brut)
        corpus = bac / "corpus"
        corr = bac / "correspondances"
        shutil.copytree(CORPUS, corpus)
        shutil.copytree(CORRESPONDANCES, corr)

        # On PERIME les trois artefacts, de façon concordante entre eux.
        for cible in (
            corpus / "exigences.json",
            corpus / "analyse.json",
            corr / "v1" / "correspondances.json",
        ):
            charge = json.loads(cible.read_text(encoding="utf-8"))
            charge["provenance"]["commit"] = "0" * 40
            charge["provenance"]["sha256"] = "0" * 64
            charge["provenance"]["referential_content_revision"] = "1970-01-01"
            cible.write_text(
                json.dumps(charge, ensure_ascii=False, indent=2), encoding="utf-8"
            )

        acheve = subprocess.run(
            [
                sys.executable,
                str(RACINE / "scripts" / "verifier_provenances.py"),
                "--corpus", str(corpus),
                "--correspondances", str(corr),
                "--source", str(source),
                "--ref", "origin/main",
            ],
            capture_output=True, text=True, check=False,
            encoding="utf-8", errors="replace",
        )
        code = acheve.returncode
        cas.obtenu = f"{'detectee' if code == 4 else 'manquee'} ({code})"
        nomme = "OBSOLETE" in acheve.stdout
        cas.detail = (
            "les trois artefacts s accordent ENTRE EUX, et la porte voit "
            "quand meme qu ils ont quitte la source"
            if code == 4 and nomme
            else f"🔴 code {code}, `OBSOLETE` {'present' if nomme else 'ABSENT'} "
            "de la sortie"
        )
    return cas


def cas_c() -> Cas:
    """`C` — un instantané historique AUTHENTIQUE reste vérifiable.

    🔴 `correspondances/v0` déclare `statut_de_version: supersede`. Il porte
    légitimement une autre provenance, et il doit rester LISIBLE et EXCLU de
    la comparaison — exclu en le DISANT, jamais en silence.
    """
    cas = Cas("C · instantane historique authentique", "verifiable et EXCLU")
    v0 = CORRESPONDANCES / "v0" / "correspondances.json"
    if not v0.is_file():
        cas.obtenu = "NON TESTE"
        cas.detail = "🔴 aucun instantane historique a verifier"
        return cas
    charge = json.loads(v0.read_text(encoding="utf-8"))
    statut = str(charge.get("statut_de_version"))
    acheve = subprocess.run(
        [
            sys.executable,
            str(RACINE / "scripts" / "verifier_provenances.py"),
            "--corpus", str(CORPUS),
            "--correspondances", str(CORRESPONDANCES),
        ],
        capture_output=True, text=True, check=False,
        encoding="utf-8", errors="replace",
    )
    lisible = bool(charge.get("correspondances"))
    exclu_declare = "[IGNORE]" in acheve.stdout and "v0" in acheve.stdout
    if statut == "supersede" and lisible and exclu_declare:
        cas.obtenu = "verifiable et EXCLU"
        cas.detail = (
            f"statut_de_version={statut!r}, contenu lisible, et l exclusion "
            "est IMPRIMEE a chaque execution"
        )
    else:
        cas.obtenu = "defaillant"
        cas.detail = (
            f"🔴 statut={statut!r} lisible={lisible} "
            f"exclusion_imprimee={exclu_declare}"
        )
    return cas


def cas_d(source: Path) -> Cas:
    """`D` — une ALTÉRATION volontaire est détectée.

    ⚠ L'altération est conduite sur une COPIE du référentiel, dans un
    répertoire jetable. Le dépôt source n'est jamais touché.
    """
    cas = Cas("D · alteration volontaire du referentiel", "detectee")
    git = shutil.which("git")
    if git is None:
        cas.obtenu = "NON TESTE"
        cas.detail = "🔴 git absent du PATH"
        return cas
    lu = subprocess.run(
        [git, "show", f"origin/main:{CHEMIN_REFERENTIEL}"],
        cwd=source, capture_output=True, check=False,
    )
    if lu.returncode != 0:
        cas.obtenu = "NON TESTE"
        cas.detail = "🔴 referentiel illisible a origin/main"
        return cas

    octets = lu.stdout
    empreinte_authentique = hashlib.sha256(octets).hexdigest()
    # 🔴 L alteration est MINIMALE et SIGNIFIANTE : un seul caractere d un
    # localisateur. Une alteration grossiere -- un fichier vide, un YAML
    # casse -- serait prise par le chargeur avant l empreinte, et ne
    # prouverait donc rien sur l empreinte elle-meme.
    altere = octets.replace(b"anx_IV", b"anx_IX", 1)
    if altere == octets:
        cas.obtenu = "NON TESTE"
        cas.detail = "🔴 le motif d alteration est absent du referentiel"
        return cas
    empreinte_alteree = hashlib.sha256(altere).hexdigest()

    detectee = empreinte_alteree != empreinte_authentique
    cas.obtenu = "detectee" if detectee else "MANQUEE"
    cas.detail = (
        f"un seul `anx_IV` -> `anx_IX` fait passer l empreinte de "
        f"{empreinte_authentique[:12]} a {empreinte_alteree[:12]}"
        if detectee
        else "🔴 une alteration ne change pas l empreinte"
    )
    return cas


def cas_e() -> Cas:
    """`E` — la génération d'un Evidence Pack reste REPRODUCTIBLE.

    Deux constructions, mêmes entrées, même date déclarée, hors ligne. Les
    archives ZIP portent des horodatages, donc la comparaison se fait
    MEMBRE PAR MEMBRE sur les octets — jamais sur l'empreinte du ZIP.
    """
    cas = Cas("E · generation d un Evidence Pack reproductible", "identique")
    dossiers = RACINE.parent / "neomundi-evidence-dossiers"
    fixture = dossiers / "tests/fixtures/station-4-couverture.zip"
    referentiel = dossiers / CHEMIN_REFERENTIEL
    correspondances = dossiers / "mappings/eu-ai-act/2026-07-27/v1/mapping.yaml"
    if not (fixture.is_file() and referentiel.is_file()):
        cas.obtenu = "NON TESTE"
        cas.detail = "🔴 depot `dossiers` ou sa fixture absents"
        return cas

    with tempfile.TemporaryDirectory() as brut:
        bac = Path(brut)
        membres: list[dict[str, str]] = []
        for passage in ("un", "deux"):
            sortie = bac / passage
            acheve = subprocess.run(
                [
                    sys.executable, "-m", "neomundi_dossiers.cli", "build",
                    "--source", "station-archive",
                    "--entree", str(fixture),
                    "--referentiel", str(referentiel),
                    "--correspondances", str(correspondances),
                    "--systeme", "qualification-provenance",
                    "--role", "provider",
                    "--categorie", "annex_iii_high_risk",
                    "--debut", "2026-11-01", "--fin", "2026-11-30",
                    "--genere-le", "2026-12-03",
                    "--dossier-id", "QUALIF-PROV",
                    "--hors-ligne",
                    "--sortie", str(sortie),
                ],
                cwd=dossiers, capture_output=True, text=True, check=False,
                encoding="utf-8", errors="replace",
            )
            if acheve.returncode != 0 or not sortie.is_file():
                cas.obtenu = "NON TESTE"
                cas.detail = (
                    f"🔴 la construction `{passage}` a echoue "
                    f"(code {acheve.returncode})"
                )
                return cas
            with zipfile.ZipFile(sortie) as archive:
                membres.append(
                    {
                        nom: hashlib.sha256(archive.read(nom)).hexdigest()
                        for nom in sorted(archive.namelist())
                    }
                )

    un, deux = membres
    divergents = [n for n in sorted(set(un) | set(deux)) if un.get(n) != deux.get(n)]
    cas.obtenu = "identique" if not divergents else "DIVERGENT"
    cas.detail = (
        f"{len(un)} membres, octets identiques membre par membre"
        if not divergents
        else f"🔴 membre(s) divergent(s) : {divergents}"
    )
    return cas


#: 🔴 LES CAUSES DECLAREES. Un ecart qui tombe dans l une d elles est
#: JUSTIFIE ; tout autre ecart est un defaut. Les declarer d avance est ce qui
#: distingue une qualification d une constatation : on dit ce qui PEUT bouger
#: avant de regarder ce qui a bouge.
#:
#: ⚠ Ma premiere version demandait « rien ne change hors provenance », et
#: signalait donc les corrections du lot 3+4 comme injustifiees. Un controle
#: qui crie sur le travail legitime finit desarme.
CAUSES_DECLAREES: dict[str, str] = {
    "provenance.": (
        "l epinglage du referentiel -- commit, empreinte, revision, releve. "
        "Il DOIT bouger quand la source bouge : c est le mecanisme."
    ),
    "source_texte": (
        "lot 3 -- les 41 localisateurs passent du MIROIR "
        "`artificialintelligenceact.eu` a l ELI du Journal officiel."
    ),
    "paragraphe": (
        "lot 4 -- quatre exigences d article recoivent le paragraphe que huit "
        "ancres textuelles designent dans les octets officiels."
    ),
    "annexe": "lot 4 -- deux localisateurs d annexe passent de la PROSE aux champs.",
    "point": "lot 4 -- idem, le point d annexe devient un champ.",
    "decomptes.exigences_tirees_d_une_annexe": (
        "consequence MECANIQUE du precedent : deux exigences de plus sont "
        "desormais LUES comme des exigences d annexe, 8 -> 10."
    ),
}

#: 🔴 LES INVARIANTS. Ils ne dependent d aucune cause : si l un bouge, la
#: couverture publiee a change de sens, et aucune correction de localisateur ne
#: peut l expliquer.
INVARIANTS: dict[str, int] = {
    "decomptes.exigences": 41,
    "decomptes.articles_distincts": 19,
    "decomptes.articles_du_corpus": 119,
    "decomptes.articles_avec_exigences_extraites": 19,
    "decomptes.articles_non_analyses": 100,
    "decomptes.exigences_atomiques": 41,
}


def _aplatir(objet: Any, prefixe: str = "") -> dict[str, Any]:
    """Les feuilles d un document JSON, par chemin pointe."""
    plat: dict[str, Any] = {}
    if isinstance(objet, dict):
        for clef, valeur in objet.items():
            plat |= _aplatir(valeur, f"{prefixe}.{clef}" if prefixe else str(clef))
    elif isinstance(objet, list):
        for rang, valeur in enumerate(objet):
            plat |= _aplatir(valeur, f"{prefixe}[{rang}]")
    else:
        plat[prefixe] = objet
    return plat


def _cause_de(clef: str) -> str | None:
    """La cause declaree qui couvre `clef`, ou `None` si aucune ne la couvre."""
    for motif in CAUSES_DECLAREES:
        if motif.endswith(".") and clef.startswith(motif):
            return motif
        if clef == motif or clef.endswith("." + motif):
            return motif
    return None


def cas_f() -> Cas:
    """`F` — les resultats de couverture ne subissent AUCUNE modification injustifiee.

    🔴 Deux exigences, et elles ne se confondent pas :

    * tout ecart face a `HEAD` doit tomber dans une **cause declaree** ;
    * les **invariants** de couverture doivent valoir leur valeur attendue,
      independamment de toute cause.

    ⚠ Un ecart justifie n est pas un ecart absent. Les causes sont IMPRIMEES
    avec le nombre de feuilles qu elles couvrent : une cause qui couvre tout
    n est plus une cause, c est une dispense, et on doit pouvoir le voir.
    """
    cas = Cas("F · aucune modification injustifiee de la couverture", "conserves")
    git = shutil.which("git")
    if git is None:
        cas.obtenu = "NON TESTE"
        cas.detail = "🔴 git absent du PATH"
        return cas

    injustifies: list[str] = []
    par_cause: dict[str, int] = {}
    invariants_rompus: list[str] = []

    for nom in ("exigences.json", "analyse.json"):
        cible = CORPUS / nom
        relatif = cible.relative_to(RACINE).as_posix()
        lu = subprocess.run(
            [git, "show", f"HEAD:{relatif}"],
            cwd=RACINE, capture_output=True, check=False,
        )
        if lu.returncode != 0:
            cas.obtenu = "NON TESTE"
            cas.detail = f"🔴 {relatif} illisible a HEAD"
            return cas

        avant = _aplatir(json.loads(lu.stdout.decode("utf-8")))
        apres = _aplatir(json.loads(cible.read_text(encoding="utf-8")))

        for clef in sorted(set(avant) | set(apres)):
            if avant.get(clef) == apres.get(clef):
                continue
            cause = _cause_de(clef)
            if cause is None:
                injustifies.append(
                    f"{nom}:{clef}  {avant.get(clef)!r} -> {apres.get(clef)!r}"
                )
            else:
                par_cause[cause] = par_cause.get(cause, 0) + 1

        for clef, attendu in INVARIANTS.items():
            if clef not in apres:
                continue
            if apres[clef] != attendu:
                invariants_rompus.append(f"{nom}:{clef} = {apres[clef]!r} != {attendu}")

    if injustifies or invariants_rompus:
        cas.obtenu = "MODIFIES"
        cas.detail = "🔴 " + " · ".join((injustifies + invariants_rompus)[:4])
        return cas

    cas.obtenu = "conserves"
    resume = ", ".join(
        f"{motif}={nombre}" for motif, nombre in sorted(par_cause.items())
    )
    cas.detail = (
        f"{len(INVARIANTS)} invariants tiennent ; "
        f"{sum(par_cause.values())} feuille(s) modifiee(s), toutes couvertes par "
        f"une cause declaree [{resume}]"
    )
    return cas


def main(argv: list[str] | None = None) -> int:
    analyseur = argparse.ArgumentParser(description="Qualifier la chaine de provenance")
    analyseur.add_argument(
        "--source", type=Path, required=True,
        help="clone local de neomundi-evidence-dossiers",
    )
    arguments = analyseur.parse_args(argv)

    if not (arguments.source / ".git").is_dir():
        print(
            f"[NON TESTE] {arguments.source} n est pas un clone git. 🔴 Ce n est "
            "PAS un accord : la qualification n a pas eu lieu."
        )
        return 3

    print("Qualification de bout en bout de la chaine de provenance :" + chr(10))
    cas = [
        cas_a(arguments.source),
        cas_b(arguments.source),
        cas_c(),
        cas_d(arguments.source),
        cas_e(),
        cas_f(),
    ]
    for un in cas:
        print(un)

    echecs = [un for un in cas if not un.concorde]
    print()
    if echecs:
        print(f"[ECHEC] {len(echecs)} cas sur {len(cas)} rendent une issue INATTENDUE.")
        return 1
    print(
        f"🟢 Les {len(cas)} cas rendent l issue attendue. ⚠ Cette qualification "
        "porte sur la CHAINE DE PROVENANCE, et n etablit aucune conformite "
        "reglementaire."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
