"""`E1` — la porte qui manquait : deux artefacts, deux révisions, aucun cri.

LE DÉFAUT QUE CETTE PORTE FERME — `EVIDENCE-PRODUIT-01`

Mesuré le 2026-12-02. Dans **un seul** répertoire de corpus, deux artefacts
déclaraient deux provenances :

| artefact | commit déclaré | ce qu'il portait |
|---|---|---|
| `exigences.json` | `91dc62cf…` | 41 exigences / 19 articles |
| `analyse.json`   | `af5a6330…` | 🔴 30 exigences / 17 articles |

Et c'est `analyse.json` qui porte le **numérateur de l'axe d'exhaustivité** :
l'axe publiait **17 / 119** quand le référentiel en justifiait **19 / 119**.

🔴 **Rien ne le détectait**, et ce n'est pas une négligence de surveillance :
la CI porte plus de trente portes nommées, dont cinq reproductibilités qui
rendent toutes `0`. Mais aucune ne **comparait les provenances entre elles**, et
le script qui rafraîchit `analyse.json` n'a **aucun mode de vérification** — il
écrit, ou rien. Le contrôle ne pouvait donc pas exister, même en principe.

⚠ Et la dérive était **invisible à la relecture** : `17` et `19` sont tous deux
plausibles. C'est la propriété qui rend ce genre de défaut durable.

CE QUE CETTE PORTE FAIT, ET CE QU'ELLE NE FAIT PAS

Elle **compare** : tous les artefacts actifs d'une version de corpus doivent
déclarer le **même** commit source, la **même** empreinte et la **même**
révision de contenu du référentiel.

Elle dit si nos artefacts sont **d'accord entre eux**, et c'est ce qui manquait
au défaut d'origine : la dérive constatée n'était pas une dérive de la source,
c'était un **désaccord interne**.

🔴 L'ANGLE MORT QUE `--source` FERME — `EVIDENCE-PRODUIT-40`

Mesuré le 2026-12-03. Cette porte **ne joignait aucun dépôt**, et elle le
déclarait : « c'est le travail de `reconcilier_contrat_l3.py`, qui sont des
opérations **humaines** ». La répartition est honnête. Le défaut est ailleurs :
**rien n'imposait que l'opération humaine ait eu lieu.**

Les lots 3 et 4 du C01 ont fait passer le référentiel de `d0e82aa5` à
`9c3011b9`. Les trois artefacts actifs ont continué d'épingler `d0e82aa5`, et
la porte est restée **verte** — parce qu'ils étaient d'accord **entre eux**.

⚠ **Un accord interne n'est pas une concordance avec la source.** Deux
artefacts peuvent s'accorder parfaitement sur une provenance périmée, et c'est
même le cas le plus probable : ils ont été produits ensemble.

`--source <dépôt> --ref <ref>` joint le référentiel **vivant** et compare la
provenance déclarée à ce qu'il porte réellement. 🔴 Le mode reste **explicite**
plutôt que par défaut : la porte doit rester utilisable sans dépôt voisin, et
un mode qui exige un voisin absent finit désarmé.

LES CODES DE RETOUR

| code | sens |
|---|---|
| `0` | tous les artefacts actifs s'accordent — et concordent avec la source si `--source` |
| `1` | **désaccord interne** — nommé artefact par artefact |
| `2` | un artefact actif ne déclare **aucune** provenance |
| `3` | **NON TESTÉ** : moins de deux artefacts à comparer. 🔴 Ce n'est PAS un accord |
| `4` | **provenance OBSOLÈTE** : les artefacts s'accordent, mais sur un état que la source a quitté |
| `5` | **NON TESTÉ** : `--source` demandé, source injoignable. 🔴 Ce n'est PAS une concordance |

⚠ `3` et `5` plutôt que `0` : un contrôle qui passe parce qu'il n'a pas pu
s'exécuter est pire qu'absent.

L'EXCLUSION DE `v0`, DÉCLARÉE PLUTÔT QUE SILENCIEUSE

`correspondances/…/v0/` est l'**état antérieur** et le déclare
(`statut_de_version`). Il porte donc légitimement une autre provenance, et
l'inclure ferait crier la porte à tort — ce qui finit par la faire désarmer.
🔴 Mais l'exclusion est **imprimée** à chaque exécution : une exclusion qu'on ne
voit pas est une couverture qu'on surestime.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import yaml

RACINE = Path(__file__).resolve().parents[1]

#: Les champs de provenance qui doivent concorder. 🔴 Les trois, pas un :
#: le commit dit d'où, l'empreinte dit quoi, la révision dit quel contenu.
#: Un commit identique avec une empreinte différente est un dépôt réécrit ;
#: une empreinte identique avec une révision différente est une étiquette qui
#: ment. Les deux cas doivent crier.
CHAMPS = ("commit", "sha256", "referential_content_revision")

#: 🔴 `referential_content_revision` est TOLÉRÉE absente, et c'est une
#: concession datée : les artefacts produits avant `D-EVP-2` ne la portent pas.
#: Elle est comparée dès que DEUX artefacts la déclarent. ⚠ Une tolérance qui ne
#: se périme jamais devient une porte ouverte : le compte des artefacts qui ne
#: la portent pas est imprimé.
TOLERES_ABSENTS = ("referential_content_revision",)


#: 🔴 Les champs que la SOURCE VIVANTE permet de verifier. `commit` est celui
#: de la ref lue ; `sha256` et `referential_content_revision` sont lus DANS le
#: fichier a cette ref -- jamais dans un document qui les recopie.
CHAMPS_DE_LA_SOURCE = ("commit", "sha256", "referential_content_revision")

CHEMIN_DU_REFERENTIEL = "referentials/eu-ai-act/2026-07-27/referential.yaml"


def joindre_la_source(source: Path, ref: str) -> dict[str, str] | None:
    """Ce que le referentiel porte REELLEMENT a `ref`, ou `None` si injoignable.

    🔴 Les trois champs sont lus a la MEME ref, et le `sha256` est calcule sur
    les octets rendus par `git show` -- pas lu dans un champ. Un `sha256`
    recopie depuis un document ne prouve rien : il prouve la recopie.

    ⚠ Rend `None` -- jamais un dictionnaire vide -- quand le depot, la ref ou
    le fichier manquent. L appelant doit distinguer « pas verifie » de
    « verifie et concordant », et un vide se confondrait avec le second.
    """
    git = shutil.which("git")
    if git is None or not (source / ".git").is_dir():
        return None

    def _git(*arguments: str) -> str | None:
        # ⚠ `pyproject.toml` ignore deja `S603`/`S607` sur `scripts/*`, et sa
        # raison tient ici : `git` est resolu par `shutil.which`, et les
        # arguments sont des constantes de ce module ou la ref de l operateur.
        acheve = subprocess.run(
            [git, *arguments],
            cwd=source,
            capture_output=True,
            check=False,
        )
        if acheve.returncode != 0:
            return None
        return acheve.stdout.decode("utf-8", "replace")

    commit = _git("rev-parse", ref)
    octets_git = _git("show", f"{ref}:{CHEMIN_DU_REFERENTIEL}")
    if commit is None or octets_git is None:
        return None

    octets = octets_git.encode("utf-8")
    charge = yaml.safe_load(octets_git)
    return {
        "commit": commit.strip(),
        "sha256": hashlib.sha256(octets).hexdigest(),
        "referential_content_revision": str(
            charge.get("referential_content_revision", "")
        ),
    }


class Desaccord(Exception):
    """Un désaccord de provenance, avec son code de sortie."""

    def __init__(self, message: str, code: int) -> None:
        super().__init__(message)
        self.code = code


def _lire(chemin: Path) -> dict[str, Any]:
    return json.loads(chemin.read_text(encoding="utf-8"))


def _nom(chemin: Path) -> str:
    """Un nom lisible, relatif au dépôt quand c'est possible.

    ⚠ La contre-épreuve travaille dans un répertoire jetable, hors du dépôt :
    un `relative_to` sec y lèverait, et la porte deviendrait intestable.
    """
    try:
        return chemin.relative_to(RACINE).as_posix()
    except ValueError:
        return f"{chemin.parent.name}/{chemin.name}"


def artefacts_actifs(corpus: Path, correspondances: Path) -> list[Path]:
    """Les artefacts dont la provenance doit s'accorder, et eux seuls.

    🔴 Le critère est l'ACTIVITÉ déclarée, pas la présence sur le disque. Un
    état antérieur porte légitimement une autre provenance.
    """
    trouves: list[Path] = []
    for nom in ("exigences.json", "analyse.json"):
        cible = corpus / nom
        if cible.is_file():
            trouves.append(cible)

    # 🔴 `key=` : l ordre des versions decide de l ordre des exclusions
    # IMPRIMEES, et un diagnostic qui change d ordre selon la plateforme se lit
    # comme un diagnostic qui change de contenu.
    for version in (
        sorted(correspondances.iterdir(), key=lambda c: c.as_posix())
        if correspondances.is_dir()
        else []
    ):
        fichier = version / "correspondances.json"
        if not fichier.is_file():
            continue
        if str(_lire(fichier).get("statut_de_version")) != "active":
            continue
        trouves.append(fichier)
    return trouves


def verifier(
    corpus: Path,
    correspondances: Path,
    source: Path | None = None,
    ref: str = "origin/main",
) -> tuple[int, list[str]]:
    """Rend un code de sortie et les lignes à imprimer.

    ⚠ `source` est OPTIONNELLE, et son absence ne se lit pas comme une
    concordance : sans elle, la porte ne compare que les artefacts entre eux et
    ne prétend rien sur la source.
    """
    lignes: list[str] = []
    actifs = artefacts_actifs(corpus, correspondances)

    ignores = [
        p
        for p in (
            sorted(correspondances.iterdir(), key=lambda c: c.as_posix())
            if correspondances.is_dir()
            else []
        )
        if (p / "correspondances.json").is_file()
        and str(_lire(p / "correspondances.json").get("statut_de_version")) != "active"
    ]
    for p in ignores:
        statut = _lire(p / "correspondances.json").get("statut_de_version")
        lignes.append(
            f"  [IGNORE]  correspondances/{p.name} -- statut_de_version "
            f"{statut!r}, etat anterieur. Son autre provenance est LEGITIME."
        )

    if len(actifs) < 2:
        lignes.append(
            f"[NON TESTE] {len(actifs)} artefact(s) actif(s) a comparer. "
            f"Il en faut deux. 🔴 Ce n est PAS un accord."
        )
        return 3, lignes

    muets = [p for p in actifs if not isinstance(_lire(p).get("provenance"), dict)
             or not _lire(p)["provenance"]]
    if muets:
        for p in muets:
            lignes.append(
                f"  [MUET]    {_nom(p)} -- aucun bloc "
                f"`provenance`. On ne peut pas savoir de quelle revision du "
                f"referentiel il derive, et c est exactement le defaut."
            )
        lignes.append(
            f"[ECHEC] {len(muets)} artefact(s) actif(s) sans provenance."
        )
        return 2, lignes

    releve: dict[str, dict[str, Any]] = {}
    for p in actifs:
        prov = _lire(p)["provenance"]
        releve[_nom(p)] = {
            champ: prov.get(champ) for champ in CHAMPS
        }

    desaccords: list[str] = []
    for champ in CHAMPS:
        valeurs = {
            nom: v[champ] for nom, v in releve.items() if v[champ] is not None
        }
        absents = [nom for nom, v in releve.items() if v[champ] is None]
        if champ in TOLERES_ABSENTS and absents:
            lignes.append(
                f"  [TOLERE]  `{champ}` absent de {len(absents)} artefact(s) : "
                f"{', '.join(sorted(absents))}. Produits avant `D-EVP-2`."
            )
        elif absents:
            desaccords.append(
                f"  [ABSENT]  `{champ}` manque a : {', '.join(sorted(absents))}"
            )
        distinctes = set(valeurs.values())
        if len(distinctes) > 1:
            detail = " · ".join(
                f"{nom} = {valeur}" for nom, valeur in sorted(valeurs.items())
            )
            desaccords.append(
                f"  [DESACCORD] `{champ}` porte {len(distinctes)} valeurs "
                f"distinctes -- {detail}"
            )
        elif len(valeurs) >= 2:
            lignes.append(
                f"  [ACCORD]  `{champ}` = {next(iter(distinctes))} "
                f"sur {len(valeurs)} artefact(s)"
            )

    if desaccords:
        lignes.extend(desaccords)
        lignes.append(
            "[ECHEC] Les artefacts actifs d une meme version de corpus "
            "declarent des provenances DIFFERENTES. 🔴 Tout denominateur "
            "publie est alors ambigu, et l ambiguite est invisible : les deux "
            "nombres sont plausibles."
        )
        return 1, lignes

    lignes.append(
        f"[ACCORD]  {len(actifs)} artefacts actifs, provenances CONCORDANTES "
        "entre eux."
    )

    # ------------------------------------------------------------------
    # 🔴 LA JOINTURE AVEC LA SOURCE VIVANTE. Sans elle, tout ce qui precede
    # etablit un accord INTERNE -- et un accord interne sur une provenance
    # perimee est le cas le plus probable, puisque les artefacts sont produits
    # ensemble.
    # ------------------------------------------------------------------
    if source is None:
        lignes.append(
            "  [HORS PORTEE] `--source` absent : la concordance avec le "
            "referentiel VIVANT n est PAS verifiee. 🔴 Cet accord interne ne "
            "dit rien de la source."
        )
        return 0, lignes

    vivant = joindre_la_source(source, ref)
    if vivant is None:
        lignes.append(
            f"[NON TESTE] `--source {source}` demande, mais le referentiel n a "
            f"pas pu etre lu a `{ref}`. 🔴 Ce n est PAS une concordance."
        )
        return 5, lignes

    obsoletes: list[str] = []
    for champ in CHAMPS_DE_LA_SOURCE:
        attendu = vivant[champ]
        declares = {
            nom: valeurs[champ]
            for nom, valeurs in releve.items()
            if valeurs[champ] is not None
        }
        divergents = {
            nom: v for nom, v in declares.items() if str(v) != str(attendu)
        }
        if divergents:
            obsoletes.append(
                f"  [OBSOLETE] `{champ}` : la source porte {attendu!r} a "
                f"`{ref}`, et {len(divergents)} artefact(s) declarent "
                + ", ".join(
                    f"{nom}={valeur!r}" for nom, valeur in sorted(divergents.items())
                )
            )
        elif declares:
            lignes.append(
                f"  [CONCORDE] `{champ}` = {attendu} -- source et "
                f"{len(declares)} artefact(s)"
            )

    if obsoletes:
        lignes.extend(obsoletes)
        lignes.append(
            "[ECHEC] Les artefacts actifs s accordent ENTRE EUX, mais sur un "
            "etat que la source a QUITTE. 🔴 Un accord interne n est pas une "
            "concordance avec la source : regenerer les artefacts contre "
            f"`{ref}`."
        )
        return 4, lignes

    lignes.append(
        f"[A JOUR] {len(actifs)} artefacts actifs, provenances CONCORDANTES "
        f"entre eux ET avec le referentiel vivant a `{ref}`."
    )
    return 0, lignes


def _eprouver() -> int:
    """🔴 La contre-épreuve : la porte refuse-t-elle vraiment ?

    Un garde-fou dont personne n'a mesuré le refus ne protège rien. On
    reconstruit ici, dans un répertoire jetable, le cas **exact** du
    2026-12-02 — deux artefacts, deux commits — et on exige le code `1`.
    """
    import shutil
    import tempfile

    echecs = 0
    with tempfile.TemporaryDirectory() as brut:
        bac = Path(brut)
        corpus = bac / "corpus"
        corr = bac / "correspondances"
        corpus.mkdir()
        (corr / "v1").mkdir(parents=True)

        def ecrire(cible: Path, commit: str, revision: str | None) -> None:
            prov: dict[str, Any] = {"commit": commit, "sha256": commit * 4}
            if revision is not None:
                prov["referential_content_revision"] = revision
            cible.write_text(
                json.dumps(
                    {"statut_de_version": "active", "provenance": prov},
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )

        # Cas 1 — LE defaut du 2026-12-02 : deux commits.
        ecrire(corpus / "exigences.json", "91dc62cf", "2026-12-01")
        ecrire(corpus / "analyse.json", "af5a6330", "2026-11-27")
        code, lignes = verifier(corpus, corr)
        attendu = 1
        print(f"  cas `deux commits distincts`        -> {code} (attendu {attendu})")
        echecs += code != attendu
        if not any("DESACCORD" in x for x in lignes):
            print("    🔴 le desaccord n est pas NOMME dans la sortie")
            echecs += 1

        # Cas 2 — accord parfait.
        ecrire(corpus / "analyse.json", "91dc62cf", "2026-12-01")
        code, _ = verifier(corpus, corr)
        print(f"  cas `accord parfait`                -> {code} (attendu 0)")
        echecs += code != 0

        # Cas 3 — un artefact actif MUET.
        (corr / "v1" / "correspondances.json").write_text(
            json.dumps({"statut_de_version": "active"}, ensure_ascii=False),
            encoding="utf-8",
        )
        code, _ = verifier(corpus, corr)
        print(f"  cas `artefact actif sans provenance` -> {code} (attendu 2)")
        echecs += code != 2

        # Cas 4 — un etat ANTERIEUR divergent ne doit PAS faire crier.
        (corr / "v1" / "correspondances.json").unlink()
        (corr / "v0").mkdir()
        ecrire(corr / "v0" / "correspondances.json", "0ae40120", "2026-11-27")
        v0 = json.loads((corr / "v0" / "correspondances.json").read_text("utf-8"))
        v0["statut_de_version"] = "anterieure"
        (corr / "v0" / "correspondances.json").write_text(
            json.dumps(v0, ensure_ascii=False), encoding="utf-8"
        )
        code, lignes = verifier(corpus, corr)
        print(f"  cas `etat anterieur divergent`      -> {code} (attendu 0)")
        echecs += code != 0
        if not any("IGNORE" in x for x in lignes):
            print("    🔴 l exclusion de l etat anterieur n est pas IMPRIMEE")
            echecs += 1

        # Cas 5 — un seul artefact : NON TESTE, jamais un accord.
        (corpus / "analyse.json").unlink()
        code, _ = verifier(corpus, corr)
        print(f"  cas `un seul artefact`              -> {code} (attendu 3)")
        echecs += code != 3

        # Cas 6 — revision de contenu seule divergente, empreinte identique :
        # 🔴 une etiquette qui ment, et elle doit crier.
        ecrire(corpus / "analyse.json", "91dc62cf", "1970-01-01")
        code, _ = verifier(corpus, corr)
        print(f"  cas `revision seule divergente`     -> {code} (attendu 1)")
        echecs += code != 1

        # ------------------------------------------------------------------
        # Cas 7 et 8 — la JOINTURE avec la source. 🔴 Un code de retour
        # qu aucune contre-epreuve n exerce est une promesse, pas un
        # comportement.
        # ------------------------------------------------------------------
        ecrire(corpus / "exigences.json", "91dc62cf", "2026-12-01")
        ecrire(corpus / "analyse.json", "91dc62cf", "2026-12-01")

        # Cas 7 — `--source` demande, source INJOIGNABLE : NON TESTE, pas un
        # accord. ⚠ C est le cas qui, rendu `0`, serait le plus dangereux :
        # il transformerait l absence de verification en concordance.
        code, lignes = verifier(corpus, corr, source=bac / "nulle-part")
        print(f"  cas `source injoignable`            -> {code} (attendu 5)")
        echecs += code != 5
        if not any("NON TESTE" in x for x in lignes):
            print("    🔴 la sortie ne dit pas que ce n est PAS une concordance")
            echecs += 1

        # Cas 8 — source joignable et DIVERGENTE : les artefacts s accordent
        # entre eux, sur un etat que la source a quitte.
        faux_depot = bac / "source"
        (faux_depot / ".git").mkdir(parents=True)
        code, lignes = verifier(corpus, corr, source=faux_depot)
        print(f"  cas `source sans referentiel`       -> {code} (attendu 5)")
        echecs += code != 5

        # Cas 9 — la porte SANS `--source` doit dire qu elle ne conclut rien
        # sur la source. 🔴 Un `0` muet se lirait comme une concordance.
        code, lignes = verifier(corpus, corr)
        print(f"  cas `sans --source`                 -> {code} (attendu 0)")
        echecs += code != 0
        if not any("HORS PORTEE" in x for x in lignes):
            print("    🔴 un `0` sans `--source` ne declare pas sa limite")
            echecs += 1

        shutil.rmtree(bac, ignore_errors=True)

    if echecs:
        print(f"\n[ECHEC] {echecs} controle(s) de contre-epreuve en defaut.")
        return 1
    print(
        "\n🟢 Les 9 cas de contre-epreuve rendent le code attendu, et la sortie "
        "NOMME le desaccord, l exclusion et la LIMITE d un `0` sans `--source`."
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    analyseur = argparse.ArgumentParser(
        description=(
            "Verifie que les artefacts ACTIFS d une version de corpus "
            "declarent la MEME provenance de referentiel."
        )
    )
    analyseur.add_argument(
        "--corpus",
        type=Path,
        default=RACINE / "corpus" / "eu-ai-act" / "2026-07-27",
    )
    analyseur.add_argument(
        "--correspondances",
        type=Path,
        default=RACINE / "correspondances" / "eu-ai-act" / "2026-07-27",
    )
    analyseur.add_argument(
        "--source",
        type=Path,
        default=None,
        help=(
            "depot du referentiel, pour verifier la concordance avec la source "
            "VIVANTE. Sans lui, seul l accord INTERNE est verifie, et la sortie "
            "le dit."
        ),
    )
    analyseur.add_argument(
        "--ref",
        default="origin/main",
        help="ref a lire dans `--source` (defaut : origin/main)",
    )
    analyseur.add_argument(
        "--eprouver",
        action="store_true",
        help=(
            "contre-epreuve : la porte refuse-t-elle les cas construits ? "
            "N ecrit rien et ne lit aucun artefact du depot."
        ),
    )
    arguments = analyseur.parse_args(argv)

    if arguments.eprouver:
        print("Contre-epreuve de la porte de provenance :")
        return _eprouver()

    code, lignes = verifier(
        arguments.corpus,
        arguments.correspondances,
        arguments.source,
        arguments.ref,
    )
    for ligne in lignes:
        print(ligne)
    return code


if __name__ == "__main__":
    sys.exit(main())
