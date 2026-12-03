"""Reconcilier la copie du contrat L3 avec sa source -- operation HUMAINE.

## 🔴 Pourquoi ce script existe, et pourquoi il n est PAS dans la CI

`contrat-l3/` porte une COPIE a l octet d artefacts de
`neomundi-io/neomundi-evidence-dossiers`. Le depot source est PRIVE, et
l organisation ne porte aucun secret inter-depots (verifie le 2026-12-01) : la
CI de ce depot ne peut donc pas joindre la source.

La CI verifie ce qu elle PEUT verifier -- que la copie est intacte. Elle ne
peut pas verifier que la source n a pas bouge. Ce script comble l ecart, et il
se lance depuis un poste qui a acces aux deux depots.

🔴 Il ne modifie RIEN. Il compare et il rapporte. Mettre a jour une copie est
une decision : la nouvelle version du schema peut avoir change le domaine
ferme, et c est precisement le genre de changement qui doit etre vu par
quelqu un.

## Usage

    python scripts/reconcilier_contrat_l3.py --source /chemin/vers/neomundi-evidence-dossiers

Codes de sortie, et ils se distinguent a dessein :

| code | sens |
|---|---|
| `0` | la copie est a jour -- octets identiques a la source |
| `1` | la source a CHANGE -- la copie est en retard, decision requise |
| `2` | la copie est ALTEREE par rapport a sa propre provenance |
| `3` | la comparaison n a pas pu avoir lieu -- source introuvable, et c est NON TESTE, pas un accord |
| `4` | la copie est INTACTE mais l ETIQUETTE est perimee -- `--actualiser-l-etiquette` la rafraichit |

## 🔴 L etat `4`, et pourquoi il ne pouvait pas etre un `0` -- `EVIDENCE-PRODUIT-40`

Mesure le 2026-12-03. Les quatre premiers etats ne couvraient pas celui qui
s est produit : **la copie intacte sous une etiquette perimee**. Les octets du
schema etaient identiques a la source, donc le script rendait `0` -- avec un
avertissement. ⚠ Un avertissement sur un code `0` se lit comme un succes, et
c est ce qui a laisse trois artefacts epingler `91db126c` pendant que la
source etait a `ee24a12f`.

Le refus de MODIFIER reste entier pour le CONTENU : « Mettre a jour une copie
est une decision », parce que le domaine ferme du schema peut avoir change.
Mais rafraichir une ETIQUETTE sur des octets identiques n est pas une
decision -- c est un geste mecanique. `--actualiser-l-etiquette` ne s applique
donc QUE lorsque toutes les copies sont deja a jour : il ne peut pas servir a
faire taire un `1`, un `2` ou un `3`.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
CONTRAT = RACINE / "contrat-l3"

# 🔴 COV-001, mesure le 2026-12-01 sur le poste de travail. La console Windows
# est en `cp1252`, et le premier message porteur d un emoji a fait PLANTER le
# script par `UnicodeEncodeError` -- en plein milieu du seul cas qui compte,
# celui ou la source a change. Le defaut etait invisible sous Linux, donc
# invisible en CI : seul un lancement sur le poste l a montre.
#
# Et le repli importe : `errors="replace"` et non `"ignore"`. Un caractere
# remplace par `?` se voit ; un caractere SILENCIEUSEMENT supprime laisserait
# lire une phrase amputee comme une phrase entiere.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")


def _empreinte(octets: bytes) -> str:
    return hashlib.sha256(octets).hexdigest()


def _octets_a_la_source(depot: Path, commit: str, chemin: str) -> bytes | None:
    """Lire un fichier au commit demande, sans toucher a l arbre de travail.

    🔴 `git show` et non une lecture de fichier : l arbre de travail du depot
    source peut etre sur une branche de chantier, et deux sessions locales
    partagent un arbre sans verrou. Lire l arbre comparerait a autre chose que
    ce que le commit porte.
    """
    try:
        acheve = subprocess.run(
            ["git", "-C", str(depot), "show", f"{commit}:{chemin}"],
            capture_output=True,
            check=False,
        )
    except (OSError, FileNotFoundError):
        return None
    return acheve.stdout if acheve.returncode == 0 else None



def _commit_connu(depot: Path, commit: str) -> bool:
    """La source porte-t-elle ce commit ?

    🔴 POURQUOI CETTE QUESTION, et ce que son absence a coute. L etat
    `ETIQUETTE PERIMEE` compare le commit declare a la ref resolue. Mais si la
    source est un AUTRE depot -- une source jetable d epreuve, un clone
    partiel, un mauvais chemin -- la ref resout un commit d une autre lignee,
    et « l etiquette est perimee » est le MAUVAIS verdict : le bon est « on ne
    peut pas juger l etiquette ».

    ⚠ Sans ce garde, mon premier etat 4 criait sur une epreuve ou la copie
    etait justement A JOUR face a sa source. Un controle qui crie dans le cas
    normal finit desarme.
    """
    try:
        acheve = subprocess.run(
            ["git", "-C", str(depot), "cat-file", "-e", f"{commit}^{{commit}}"],
            capture_output=True,
            check=False,
        )
    except OSError:
        return False
    return acheve.returncode == 0


def _commit_resolu(depot: Path, ref: str) -> str | None:
    """Resoudre une reference en empreinte, pour comparer ce qui se compare.

    🔴 Comparer `"origin/main"` a une empreinte de 40 caracteres rend TOUJOURS
    « different », et l avertissement qui en decoule crie a tort. Une reference
    se resout avant d etre comparee.
    """
    try:
        acheve = subprocess.run(
            ["git", "-C", str(depot), "rev-parse", ref],
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError:
        return None
    return acheve.stdout.strip() if acheve.returncode == 0 else None


def main(argv: list[str] | None = None) -> int:
    analyseur = argparse.ArgumentParser(description=__doc__)
    analyseur.add_argument(
        "--source",
        type=Path,
        required=True,
        help="chemin local du clone de neomundi-evidence-dossiers",
    )
    analyseur.add_argument(
        "--ref",
        default=None,
        help="ref a comparer (defaut : le commit declare dans PROVENANCE.json)",
    )
    analyseur.add_argument(
        "--actualiser-l-etiquette",
        action="store_true",
        help=(
            "reecrit le commit declare dans PROVENANCE.json quand les copies "
            "sont INTACTES et que la ref resolue designe un autre commit. "
            "🔴 Ne touche AUCUN octet de copie, et refuse d agir si une copie "
            "est en retard, alteree ou non comparee."
        ),
    )
    arguments = analyseur.parse_args(argv)

    provenance = json.loads((CONTRAT / "PROVENANCE.json").read_text(encoding="utf-8"))
    commit_declare = str(provenance["source"]["commit"])
    ref = arguments.ref or commit_declare

    code = 0
    for artefact in provenance["artefacts"]:
        local = CONTRAT / str(artefact["chemin"])
        octets_locaux = local.read_bytes()
        empreinte_locale = _empreinte(octets_locaux)

        # 1. La copie est-elle fidele a sa PROPRE provenance ?
        if empreinte_locale != str(artefact["sha256"]):
            print(
                f"[ALTEREE] {artefact['chemin']} -- declaree "
                f"{artefact['sha256']}, obtenue {empreinte_locale}"
            )
            code = max(code, 2)
            continue

        # 2. La source a-t-elle bouge ?
        octets_source = _octets_a_la_source(
            arguments.source, ref, str(artefact["chemin_source"])
        )
        if octets_source is None:
            print(
                f"[NON TESTE] {artefact['chemin']} -- {artefact['chemin_source']} "
                f"illisible a {ref} dans {arguments.source}. Ce n est PAS un accord."
            )
            code = max(code, 3)
            continue

        empreinte_source = _empreinte(octets_source)
        if empreinte_source != empreinte_locale:
            print(
                f"[EN RETARD] {artefact['chemin']} -- source a {ref} : "
                f"{empreinte_source}, copie : {empreinte_locale}. "
                "🔴 Verifier si le DOMAINE FERME a change avant de recopier."
            )
            code = max(code, 1)
        else:
            print(f"[A JOUR] {artefact['chemin']} -- {empreinte_locale}")

    # 🔴 Defaut de la meme famille que `EVIDENCE-PRODUIT-08`, releve le
    # 2026-12-02. Cette comparaison opposait la CHAINE `"origin/main"` a une
    # EMPREINTE de 40 caracteres : elle etait donc vraie a chaque fois qu un
    # `--ref` etait passe, meme quand `origin/main` DESIGNAIT exactement le
    # commit declare. L avertissement criait donc a tort dans le cas normal --
    # et un avertissement qui crie a tort finit ignore, ce qui le rendrait muet
    # le jour ou il dirait vrai.
    #
    # 🟢 Le correctif RESOUT la reference avant de comparer. ⚠ Et si elle ne se
    # resout pas, on le DIT au lieu de supposer un accord.
    resolu = _commit_resolu(arguments.source, ref) if arguments.ref else None
    if arguments.ref and resolu is None:
        print(
            f"⚠ La reference {arguments.ref!r} ne se resout pas dans "
            f"{arguments.source} : impossible de dire si elle designe le commit "
            f"declare {commit_declare[:8]}. Ce n est pas un accord."
        )
    elif resolu is not None and resolu != commit_declare:
        print(
            f"⚠ Comparaison conduite sur {arguments.ref} = {resolu[:8]}, alors "
            f"que la provenance declare {commit_declare[:8]}."
        )

    # ------------------------------------------------------------------
    # 🔴 L ETIQUETTE PERIMEE SUR UNE COPIE INTACTE. Avant ce bloc, ce cas
    # rendait `0` avec un avertissement -- donc vert. Il rend `4`.
    # ------------------------------------------------------------------
    if code != 0 or resolu is None or resolu == commit_declare:
        return code

    # 🔴 La source porte-t-elle le commit DECLARE ? Si non, elle n est pas la
    # meme lignee, et l ecart ne dit rien de l etiquette.
    if not _commit_connu(arguments.source, commit_declare):
        print(
            f"⚠ {arguments.source} ne porte PAS le commit declare "
            f"{commit_declare[:8]} : l etiquette n est pas JUGEABLE depuis "
            "cette source. Ce n est ni un accord ni une peremption."
        )
        return code

    if not arguments.actualiser_l_etiquette:
        print(
            f"[ETIQUETTE PERIMEE] Les {len(provenance['artefacts'])} copie(s) "
            f"sont INTACTES, mais PROVENANCE.json declare "
            f"{commit_declare[:8]} alors que {arguments.ref} resout "
            f"{resolu[:8]}. 🔴 Ce n est PAS un accord : relancer avec "
            "`--actualiser-l-etiquette`."
        )
        return 4

    # 🔴 On ne reecrit QUE le commit, et seulement parce que `code == 0`
    # garantit que chaque copie est fidele a sa provenance ET identique a la
    # source. Aucun octet de copie n est touche, aucune empreinte recalculee :
    # si une empreinte devait changer, c est que les octets auraient change --
    # et ce serait un `1`, qui ne parvient pas jusqu ici.
    chemin = CONTRAT / "PROVENANCE.json"
    brut = chemin.read_text(encoding="utf-8")
    if f'"{commit_declare}"' not in brut:
        print(
            f"[REFUS] le commit declare {commit_declare[:8]} ne se retrouve pas "
            "litteralement dans PROVENANCE.json : reecriture ABANDONNEE plutot "
            "qu approximative."
        )
        return 4
    chemin.write_text(
        brut.replace(f'"{commit_declare}"', f'"{resolu}"'),
        encoding="utf-8",
        newline=chr(10),
    )
    print(
        f"[ETIQUETTE ACTUALISEE] PROVENANCE.json : {commit_declare[:8]} -> "
        f"{resolu[:8]}. ⚠ Aucun octet de copie n a ete touche."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
