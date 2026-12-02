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

🔴 Elle ne **joint** aucun dépôt. Elle ne dit donc pas si la source a bougé —
c'est le travail de `reconcilier_contrat_l3.py` et `rapprocher_analyse.py`, qui
sont des opérations **humaines**. Elle dit si nos artefacts sont **d'accord
entre eux**, et c'est précisément ce qui manquait : la dérive constatée n'était
pas une dérive de la source, c'était un **désaccord interne**.

LES CODES DE RETOUR

| code | sens |
|---|---|
| `0` | tous les artefacts actifs s'accordent |
| `1` | **désaccord** — nommé artefact par artefact |
| `2` | un artefact actif ne déclare **aucune** provenance |
| `3` | **NON TESTÉ** : moins de deux artefacts à comparer. 🔴 Ce n'est PAS un accord |

⚠ `3` et non `0` quand il n'y a rien à comparer : un contrôle qui passe parce
qu'il n'a pas pu s'exécuter est pire qu'absent.

L'EXCLUSION DE `v0`, DÉCLARÉE PLUTÔT QUE SILENCIEUSE

`correspondances/…/v0/` est l'**état antérieur** et le déclare
(`statut_de_version`). Il porte donc légitimement une autre provenance, et
l'inclure ferait crier la porte à tort — ce qui finit par la faire désarmer.
🔴 Mais l'exclusion est **imprimée** à chaque exécution : une exclusion qu'on ne
voit pas est une couverture qu'on surestime.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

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


def verifier(corpus: Path, correspondances: Path) -> tuple[int, list[str]]:
    """Rend un code de sortie et les lignes à imprimer."""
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
        f"[A JOUR] {len(actifs)} artefacts actifs, provenances CONCORDANTES."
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

        shutil.rmtree(bac, ignore_errors=True)

    if echecs:
        print(f"\n[ECHEC] {echecs} controle(s) de contre-epreuve en defaut.")
        return 1
    print(
        "\n🟢 Les 6 cas de contre-epreuve rendent le code attendu, et la sortie "
        "NOMME le desaccord comme l exclusion."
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

    code, lignes = verifier(arguments.corpus, arguments.correspondances)
    for ligne in lignes:
        print(ligne)
    return code


if __name__ == "__main__":
    sys.exit(main())
