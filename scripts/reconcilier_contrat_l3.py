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


AUTORITE_ATTENDUE = "neomundi-io/neomundi-evidence-dossiers"
TYPE_DECLARATION_ATTENDU = "https://in-toto.io/Statement/v1"


def _reference_est_suivie_par_git(chemin: Path) -> bool:
    """La reference est-elle un fichier VERSIONNE de ce depot ?

    🔴 En cas de doute, on repond OUI -- donc on refuse. Un refus se corrige ;
    un accord accorde a tort ne se voit pas.
    """
    try:
        relatif = chemin.resolve().relative_to(RACINE)
    except ValueError:
        # Hors de l arbre : aucun commit d ici ne peut l atteindre.
        return False
    try:
        acheve = subprocess.run(
            ["git", "-C", str(RACINE), "ls-files", "--error-unmatch", str(relatif)],
            capture_output=True,
            check=False,
        )
    except OSError:
        # 🔴 Sans git, on ne PEUT PAS repondre. On refuse plutot que de
        # supposer : c est la meme regle que « une reconciliation sans source
        # rend NON TESTE, jamais un accord ».
        return True
    return acheve.returncode == 0


def _reference_est_independante(chemin: Path) -> bool:
    """La reference peut-elle etre alteree par un commit de CE depot ?

    🔴 L EXIGENCE QUI FONDE CE CONTROLE, posee le 2026-12-03 : « une empreinte
    modifiable conjointement avec la copie qu elle controle ne constitue pas
    une protection independante suffisante ». C est exactement l etat
    anterieur : `contrat-l3/PROVENANCE.json` declare l empreinte, et il vit
    dans le MEME depot que la copie -- un seul commit change les deux, et
    aucun controle ne peut le voir.

    🔴 CORRECTION DU 2026-12-04, trouvee par la CI et pas par moi. La premiere
    version testait l APPARTENANCE AU REPERTOIRE : « le chemin est-il sous la
    racine ? ». C est un proxy, et il etait faux.
    L execution `47281650720` l a montre : le travail quotidien tire la
    declaration depuis GHCR vers `amont/`, **dans l espace de travail** --
    parce que c est la que `actions/checkout` place le depot. Le garde a donc
    refuse une reference parfaitement legitime, `[REFUS] ... vit DANS ce
    depot`, code 3. Un garde qui refuse dans le cas NORMAL finit desarme : la
    meme lecon que `_commit_connu` porte quelques lignes plus bas.

    🟢 La bonne question n est pas « ou est ce fichier ? » mais « un commit de
    ce depot peut-il le changer ? », et elle se mesure : un fichier SUIVI par
    git l est, un fichier non suivi ne l est pas. Le fichier tire du registre
    est non suivi ; `contrat-l3/PROVENANCE.json` est suivi, et reste refuse.

    ⚠ CE QUE CE GARDE N ETABLIT PAS. Il rend impossible d alterer la reference
    PAR LE MEME COMMIT que la copie. Il ne protege ni d une etape de workflow
    qui ecrirait un faux fichier dans l espace de travail, ni d une
    substitution deliberee dans le registre : l une et l autre demandent une
    signature, et elles restent des limites ouvertes, jamais supposees
    acquises.
    """
    return not _reference_est_suivie_par_git(chemin)


def _charger_reference(chemin: Path) -> tuple[dict | None, str | None]:
    """Charger la declaration d empreintes amont, ou dire pourquoi on refuse.

    Aucun des refus ci-dessous ne rend un accord : ils rendent tous un etat
    NON TESTE ou un REFUS nomme. C est la regle de la maison -- « une
    reconciliation sans source rend NON TESTE, jamais un accord ».
    """
    if not _reference_est_independante(chemin):
        return None, (
            f"[REFUS] {chemin} vit DANS ce depot : une empreinte modifiable par "
            "le meme commit que la copie ne protege rien. Reference rejetee."
        )
    if not chemin.is_file():
        return None, (
            f"[NON TESTE] reference introuvable : {chemin}. Ce n est PAS un accord."
        )
    try:
        declaration = json.loads(chemin.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as erreur:
        return None, f"[NON TESTE] reference illisible : {erreur}. Ce n est PAS un accord."

    if declaration.get("_type") != TYPE_DECLARATION_ATTENDU:
        return None, (
            f"[REFUS] la reference ne declare pas {TYPE_DECLARATION_ATTENDU} "
            f"mais {declaration.get('_type')!r}."
        )
    autorite = (declaration.get("predicate") or {}).get("autorite")
    if autorite != AUTORITE_ATTENDUE:
        return None, (
            f"[REFUS] la reference se declare emise par {autorite!r} et non par "
            f"{AUTORITE_ATTENDUE!r} : substitution d autorite refusee."
        )
    sujets = declaration.get("subject")
    if not isinstance(sujets, list) or not sujets:
        return None, "[REFUS] la reference ne porte aucun sujet : un perimetre vide n est pas un accord."
    for sujet in sujets:
        empreinte = ((sujet or {}).get("digest") or {}).get("sha256")
        if not isinstance(empreinte, str) or len(empreinte) != 64:
            return None, (
                f"[REFUS] empreinte malformee pour {(sujet or {}).get('name')!r} : "
                "une valeur qui n est pas un sha256 de 64 caracteres est rejetee."
            )
    return declaration, None


def _empreinte_declaree(declaration: dict, chemin_source: str) -> str | None:
    for sujet in declaration.get("subject", []):
        if sujet.get("name") == chemin_source:
            return str(sujet["digest"]["sha256"])
    return None


def main(argv: list[str] | None = None) -> int:
    analyseur = argparse.ArgumentParser(description=__doc__)
    analyseur.add_argument(
        "--source",
        type=Path,
        default=None,
        help="chemin local du clone de neomundi-evidence-dossiers",
    )
    analyseur.add_argument(
        "--reference",
        type=Path,
        default=None,
        help=(
            "declaration d empreintes emise par le depot d autorite "
            "(in-toto Statement v1). Alternative a --source : elle compare des "
            "EMPREINTES, jamais du contenu, et ne demande donc aucun acces au "
            "contrat prive. 🔴 Refusee si elle vit dans ce depot."
        ),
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

    if (arguments.source is None) == (arguments.reference is None):
        analyseur.error(
            "fournir --source (clone local, compare des OCTETS) ou --reference "
            "(declaration d empreintes amont, compare des EMPREINTES), et un seul des deux"
        )

    reference = None
    if arguments.reference is not None:
        reference, refus = _charger_reference(arguments.reference)
        if reference is None:
            print(refus)
            # 🔴 Un refus de reference ne rend jamais 0. Il rend 3 -- NON TESTE --
            # parce qu aucune comparaison n a eu lieu. L etat est l ignorance,
            # pas le desaccord.
            return 3
        if arguments.actualiser_l_etiquette:
            print(
                "[REFUS] --actualiser-l-etiquette avec --reference : l etiquette "
                "ne se rafraichit que contre une source dont le commit est VERIFIABLE. "
                "Une declaration pourrait annoncer un commit qui n existe pas."
            )
            return 3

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
        if reference is not None:
            # Mode EMPREINTE : aucun octet du contrat prive n est lu ici.
            empreinte_source = _empreinte_declaree(
                reference, str(artefact["chemin_source"])
            )
            if empreinte_source is None:
                print(
                    f"[NON TESTE] {artefact['chemin']} -- "
                    f"{artefact['chemin_source']} n est PAS couvert par la "
                    "reference. Une reference incomplete n est pas un accord."
                )
                code = max(code, 3)
                continue
            if empreinte_source != empreinte_locale:
                print(
                    f"[EN RETARD] {artefact['chemin']} -- amont declare "
                    f"{empreinte_source}, copie : {empreinte_locale}. "
                    "🔴 Verifier si le DOMAINE FERME a change avant de recopier."
                )
                code = max(code, 1)
            else:
                print(f"[A JOUR] {artefact['chemin']} -- {empreinte_locale}")
            continue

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
    if reference is not None:
        # L etiquette en mode EMPREINTE : on compare le commit declare par la
        # provenance a celui que l amont declare. 🔴 On ne peut pas VERIFIER que
        # ce commit existe -- il faudrait la source -- donc l ecart est signale
        # et ne declenche aucune reecriture.
        commit_amont = (reference.get("predicate") or {}).get("commit")
        if not isinstance(commit_amont, str) or len(commit_amont) != 40:
            print(
                "⚠ La reference ne declare pas de commit exploitable : "
                "l etiquette n est pas JUGEABLE. Ce n est ni un accord ni une peremption."
            )
            return code
        if code == 0 and commit_amont != commit_declare:
            print(
                f"[ETIQUETTE PERIMEE] Les {len(provenance['artefacts'])} copie(s) "
                f"sont INTACTES, mais PROVENANCE.json declare "
                f"{commit_declare[:8]} alors que l amont declare "
                f"{commit_amont[:8]}. 🔴 Ce n est PAS un accord : reconcilier "
                "depuis un poste qui voit les deux depots."
            )
            return 4
        return code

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
