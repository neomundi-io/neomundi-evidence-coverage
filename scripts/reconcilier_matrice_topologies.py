"""Reconcilier la copie de la matrice des topologies -- operation HUMAINE.

## 🔴 Pourquoi ce script existe, et pourquoi il n est PAS dans la CI

`matrice-topologies/` porte une COPIE a l octet de la matrice des topologies de
`neomundi-io/neomundi-capability-registry`. Le depot source est PRIVE, et
l organisation ne porte aucun secret inter-depots : la CI de ce depot ne peut
pas le joindre.

La CI verifie ce qu elle PEUT verifier -- que la copie est intacte. Elle ne peut
pas verifier que la source n a pas bouge. Ce script comble l ecart, et il se
lance depuis un poste qui a acces aux deux depots.

🔴 **C est le `REFUS-LIEN-VIF-SUPPOSE` du contrat de raccord**, applique a
nous-memes : une copie n est pas un lien vif, et la derive est NOMMEE plutot que
supposee absente.

## 🔴 Et le changement le plus grave est le moins visible

Une comparaison d empreintes dit « ca a bouge ». Elle ne dit pas **dans quel
sens**, et un sens compte beaucoup plus que les autres :

> **Une topologie qui passe de `demontre` a `non_teste`** -- parce qu un releve
> a ete retire, ou qu une version d hote a change -- **retire le fondement de
> toute jointure qui s y appuyait.** Le rapport le nomme separement.

## Usage

    python scripts/reconcilier_matrice_topologies.py \\
        --source /chemin/vers/neomundi-capability-registry

    python scripts/reconcilier_matrice_topologies.py \\
        --source /chemin/vers/neomundi-capability-registry --copier

Codes de sortie, et ils se distinguent a dessein :

| code | sens |
|---|---|
| `0` | la copie est a jour -- octets identiques a la source |
| `1` | la source a CHANGE -- la copie est en retard, decision requise |
| `2` | la copie est ALTEREE par rapport a sa propre provenance |
| `3` | la comparaison n a pas pu avoir lieu -- et c est NON TESTE, pas un accord |
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

RACINE = Path(__file__).resolve().parents[1]
COPIE = RACINE / "matrice-topologies"

#: Le depot source de la matrice, et il est PRIVE.
DEPOT = "neomundi-io/neomundi-capability-registry"

#: Les trois artefacts copies, et ce que chacun tient.
#:
#: ⚠ Le schema n est pas une commodite : c est de LUI que `topologies.py` lit
#: les domaines fermes, au lieu de les retaper. C est la lecon `EVPACK-028`,
#: deja payee par le contrat L3.
#: 🔴 La version de la matrice COPIEE. ⚠ Elle n est pas la verite : c est
#: `VERSION_EN_SERVICE` de la source qui l est, et `_version_a_la_source` la
#: lit. Celle-ci ne sert qu a dire ce que la copie porte AUJOURD HUI.
VERSION_COPIEE: str = "2026-12-03"


def chemin_de_la_matrice(version: str) -> str:
    """Le chemin d une version de la matrice, DERIVE et non fige.

    🔴 Il etait fige a `2026-12-01` en deux endroits. Quand la source a publie
    `2026-12-03`, le fichier du 2026-12-01 n a pas bouge -- il reste en place
    a dessein -- et le reconciliateur a annonce `[A JOUR]` alors que
    l autorite avait avance. Il gardait contre la DERIVE d un fichier epingle,
    pas contre l OBSOLESCENCE de l epinglage.
    """
    return f"topologies/neomundi/{version}/topologies.json"


ARTEFACTS: tuple[tuple[str, str, str], ...] = (
    (
        "topologies.json",
        chemin_de_la_matrice(VERSION_COPIEE),
        "la matrice elle-meme : 34 topologies, leur etat et leurs preuves",
    ),
    (
        "neomundi.topologies-1.schema.json",
        "contrats/neomundi.topologies-1.schema.json",
        "le contrat de FORME -- les domaines fermes sont lus ICI, jamais retapes",
    ),
    (
        "neomundi.topologies-raccord-1.contrat.json",
        "contrats/neomundi.topologies-raccord-1.contrat.json",
        "les dix refus obligatoires, LUS et eprouves par le corpus de conformite",
    ),
)

if hasattr(sys.stdout, "reconfigure"):
    # 🔴 COV-001 : la console Windows est en cp1252 et les emoji la font lever.
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")


def _empreinte(octets: bytes) -> str:
    return hashlib.sha256(octets).hexdigest()


def _octets_a_la_source(
    depot: Path, ref: str, chemin: str
) -> tuple[bytes | None, str]:
    """Lire un fichier au commit demande, et rendre AUSSI la cause d un echec.

    🔴 `git show` et non une lecture de fichier : l arbre de travail du depot
    source peut etre sur une branche de chantier, et deux sessions locales
    partagent un arbre sans verrou.

    🔴 `EVIDENCE-PRODUIT-08`. Ce helper ne rendait que les octets, donc l appelant
    ne pouvait dire qu une chose : « illisible a <commit> ». Or `git` echoue ici
    pour DEUX raisons tres differentes :

    | cause | ce que cela veut dire |
    |---|---|
    | le fichier n est pas a ce commit | 🔴 la SOURCE a bouge -- le changement le plus grave que ce script existe pour detecter |
    | `Filename too long`, droits, `git` absent | ⚠ une cause LOCALE, et la source est intacte |

    ⚠ Mesure du 2026-12-02 : sous un chemin de clone profond, `git` rend
    `fatal: ... Filename too long` et le message annoncait la source en cause.
    Un operateur pouvait conclure que la matrice avait derive alors que les
    trois empreintes concordaient -- verifie en lisant le blob directement.

    🟢 Le correctif ne change aucun verdict : il relaie le `stderr` de `git`,
    qui dit deja laquelle des deux causes s applique.
    """
    try:
        acheve = subprocess.run(
            ["git", "-C", str(depot), "show", f"{ref}:{chemin}"],
            capture_output=True,
            check=False,
        )
    except OSError as erreur:
        return None, f"`git` injoignable depuis ce poste : {erreur}"
    if acheve.returncode == 0:
        return acheve.stdout, ""
    return None, acheve.stderr.decode("utf-8", errors="replace").strip()


def _commit(depot: Path, ref: str) -> str | None:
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


def _etats_des_topologies(octets: bytes) -> dict[str, tuple[str, str]]:
    """Par identifiant de topologie : son etat et son niveau de preuve."""
    brut = json.loads(octets.decode("utf-8"))
    rendu: dict[str, tuple[str, str]] = {}
    for entree in brut.get("topologies") or []:
        qualification = entree.get("etat_de_qualification") or {}
        rendu[str(entree["id"])] = (
            str(qualification.get("etat")),
            str(qualification.get("niveau_de_preuve")),
        )
    return rendu


def _copier(depot: Path, ref: str) -> int:
    """Ecrire la copie et sa provenance. 🔴 C est une DECISION d operateur."""
    commit = _commit(depot, ref)
    if commit is None:
        print(f"[NON TESTE] {ref} illisible dans {depot}. Rien n a ete ecrit.")
        return 3

    COPIE.mkdir(parents=True, exist_ok=True)
    artefacts: list[dict[str, Any]] = []
    for nom, chemin_source, tient in ARTEFACTS:
        octets, pourquoi = _octets_a_la_source(depot, ref, chemin_source)
        if octets is None:
            print(
                f"[NON TESTE] {chemin_source} illisible a {ref}. Rien n a ete "
                f"ecrit. Cause rendue par `git` : {pourquoi}"
            )
            return 3
        (COPIE / nom).write_bytes(octets)
        artefacts.append(
            {
                "fichier": nom,
                "chemin_source": chemin_source,
                "ce_qu_il_tient": tient,
                "sha256": _empreinte(octets),
                "octets": len(octets),
            }
        )

    fiche = {
        "document": "provenance-de-la-matrice-des-topologies-consommee",
        "schema_version": 1,
        "pourquoi": (
            "La couche 4 CONSOMME la matrice des topologies ; elle ne la redefinit "
            "pas. 🔴 C est le `REFUS-SECOND-CATALOGUE` du contrat de raccord, "
            "applique a nous-memes : deux matrices divergeraient, et le mot "
            "« canonique » perdrait son sens. La porte des phases est tenue A LA "
            "SOURCE, une seule fois -- la re-tenir ici obligerait a recopier les "
            "releves d execution de dix integrations dans un moteur de couverture "
            "reglementaire."
        ),
        "copie_le": "2026-12-01",
        "source": {
            "depot": DEPOT,
            "visibilite": "prive",
            "ref": ref,
            "commit": commit,
        },
        "ou_la_porte_est_tenue": (
            "A LA SOURCE, une seule fois. La CI du depot de la matrice resout CHAQUE "
            "phase citee contre les octets du releve de qualification copie a "
            "l octet, et refuse une qualification E2 qui ne s adosse a aucune phase "
            "soumise."
        ),
        "ce_que_cette_copie_garantit": [
            "🟢 que les octets sont ceux du commit cite -- sha256 recalcule AVANT "
            "toute interpretation",
            "🟢 que les domaines fermes sont LUS du schema copie, jamais retapes "
            "ici -- c est la lecon `EVPACK-028`",
        ],
        "limites": [
            "🔴 Ceci est une COPIE, pas un lien vif. Le depot source est PRIVE et "
            "l organisation ne porte aucun secret inter-depots : la CI de ce depot "
            "ne peut PAS le joindre. La derive est donc possible, et elle est "
            "NOMMEE ici au lieu d etre supposee absente.",
            "🔴 Ce que cette copie n etablit PAS : que le commit cite soit encore la "
            "tete du depot de la matrice. La reconciliation est une operation "
            "HUMAINE, outillee par scripts/reconcilier_matrice_topologies.py.",
            "🔴 Aucune phase n est re-resolue ici. Une phase cassee a la source "
            "ferait rougir la CI DU DEPOT DE LA MATRICE, pas celle-ci.",
            "⚠ Le changement le plus grave est le moins visible : une topologie qui "
            "passe de `demontre` a `non_teste` retire le fondement de toute jointure "
            "qui s y appuyait. Le script de reconciliation le nomme separement.",
        ],
        "artefacts": artefacts,
    }
    with (COPIE / "PROVENANCE.json").open("w", encoding="utf-8", newline="\n") as flux:
        flux.write(json.dumps(fiche, ensure_ascii=False, indent=1) + "\n")

    print(f"[COPIE] {len(artefacts)} artefacts depuis {DEPOT} a {commit[:12]}")
    for artefact in artefacts:
        print(f"  {artefact['fichier']:46} {artefact['sha256'][:16]}  "
              f"{artefact['octets']} octets")
    return 0


def _version_a_la_source(depot: Path, ref: str) -> str | None:
    """Lire `VERSION_EN_SERVICE` dans le module de la source, au `ref` demande.

    🔴 LU, et non devine. Deduire la version du nom d un repertoire present
    obligerait a choisir entre plusieurs -- les anciennes versions restent en
    place a dessein -- et choisir la plus recente serait une hypothese, pas une
    lecture. La source DECLARE celle qu elle sert ; c est elle qui compte.

    Rend `None` si le module est illisible : alors la version est NON TESTEE,
    et surtout pas supposee egale a celle de la copie.
    """
    # ⚠ `_octets_a_la_source` rend un COUPLE (octets, cause) : lire sa valeur
    # comme des octets levait `AttributeError`. La cause n est pas jetee -- elle
    # est ce qui distingue « illisible » de « absent ».
    octets, _cause = _octets_a_la_source(
        depot, ref, "src/neomundi_capacites/topologies.py"
    )
    if octets is None:
        return None
    for ligne in octets.decode("utf-8", errors="replace").splitlines():
        depouillee = ligne.strip()
        if depouillee.startswith("VERSION_EN_SERVICE"):
            _, _, valeur = depouillee.partition("=")
            return valeur.strip().strip('"').strip("'") or None
    return None


def main(argv: list[str] | None = None) -> int:
    analyseur = argparse.ArgumentParser(description="reconcilier la matrice copiee")
    analyseur.add_argument("--source", type=Path, required=True)
    analyseur.add_argument(
        "--ref",
        default=None,
        help="ref a comparer (defaut : le commit declare dans PROVENANCE.json)",
    )
    analyseur.add_argument(
        "--copier",
        action="store_true",
        help="🔴 ECRIRE la copie et sa provenance. C est une DECISION d operateur.",
    )
    arguments = analyseur.parse_args(argv)

    if arguments.copier:
        return _copier(arguments.source, arguments.ref or "origin/main")

    fiche_sur_disque = COPIE / "PROVENANCE.json"
    if not fiche_sur_disque.is_file():
        print(f"[NON TESTE] {fiche_sur_disque} absent. Ce n est PAS un accord.")
        return 3
    fiche = json.loads(fiche_sur_disque.read_text(encoding="utf-8"))
    commit_declare = str(fiche["source"]["commit"])
    ref = arguments.ref or commit_declare

    # 1. La copie est-elle fidele a sa PROPRE provenance ?
    for artefact in fiche["artefacts"]:
        cible = COPIE / str(artefact["fichier"])
        if not cible.is_file():
            print(f"[ALTEREE] {artefact['fichier']} -- absent")
            return 2
        obtenue = _empreinte(cible.read_bytes())
        if obtenue != str(artefact["sha256"]):
            print(
                f"[ALTEREE] {artefact['fichier']} -- declaree "
                f"{artefact['sha256']}, obtenue {obtenue}"
            )
            return 2

    # 2. La source a-t-elle bouge ?
    en_retard: list[tuple[str, str, str]] = []
    for artefact in fiche["artefacts"]:
        distants, pourquoi = _octets_a_la_source(
            arguments.source, ref, str(artefact["chemin_source"])
        )
        if distants is None:
            # 🔴 `EVIDENCE-PRODUIT-08`. « illisible a <commit> » se lisait comme
            # « la source a bouge », qui est le changement le plus grave que ce
            # script existe pour detecter. La cause rendue par `git` dit
            # laquelle des deux s applique -- par exemple `Filename too long`,
            # qui est LOCAL et laisse la source intacte.
            print(
                f"[NON TESTE] {artefact['chemin_source']} illisible a {ref} dans "
                f"{arguments.source}. Ce n est PAS un accord, et ce n est pas "
                f"non plus une derive de la source tant que la cause n est pas "
                f"lue. Cause rendue par `git` : {pourquoi}"
            )
            return 3
        empreinte_source = _empreinte(distants)
        if empreinte_source != str(artefact["sha256"]):
            en_retard.append(
                (str(artefact["fichier"]), empreinte_source, str(artefact["sha256"]))
            )

    # 🔴 LA VERSION, confrontee AVANT de conclure `[A JOUR]`. L angle mort
    # mesure le 2026-12-03 : la source avait publie `2026-12-03` et le fichier
    # du `2026-12-01` n avait pas bouge d un octet -- il reste en place a
    # dessein. Les empreintes concordaient donc, et ce programme a annonce
    # `[A JOUR] identiques a main` alors que l autorite avait avance.
    #
    # ⚠ Un `[A JOUR]` est exactement ce qu on lit avant de conclure qu il n y a
    # rien a faire. Il ne doit jamais sortir sur une version perimee.
    version_source = _version_a_la_source(arguments.source, ref)
    if version_source is None:
        print(
            "[NON TESTE] `VERSION_EN_SERVICE` illisible a la source : la "
            "VERSION de la matrice n est pas confrontee. 🔴 Les empreintes "
            "peuvent concorder sur une version PERIMEE, et ce programme ne "
            "conclut donc PAS."
        )
        return 3
    if version_source != VERSION_COPIEE:
        print(
            f"[VERSION PERIMEE] la source sert {version_source!r}, la copie "
            f"porte {VERSION_COPIEE!r}. 🔴 Les empreintes du chemin epingle "
            "concordent peut-etre -- l ancienne version reste en place a "
            "dessein -- mais la copie ne porte plus ce que l autorite sert. "
            "Avancer `VERSION_COPIEE`, puis recopier avec `--copier`."
        )
        return 1

    if not en_retard:
        print(
            f"[A JOUR] {len(fiche['artefacts'])} artefacts -- identiques a "
            f"{ref}, version {version_source}"
        )
        return 0

    for nom, a_la_source, en_copie in en_retard:
        print(f"[EN RETARD] {nom} -- source : {a_la_source[:16]}, copie : {en_copie[:16]}")

    # 🔴 Et le detail qui compte : quelles topologies ont bouge, et dans quel
    # SENS. Une topologie qui perd son etat `demontre` retire le fondement de
    # toute jointure qui s y appuyait -- c est le changement le plus grave, et
    # le moins visible dans une comparaison d empreintes.
    locaux = (COPIE / "topologies.json").read_bytes()
    # 🔴 Un COUPLE, comme partout ailleurs. Ce site-ci ne s execute QUE sur un
    # `EN RETARD` -- le chemin qui dit QUELLES topologies ont bouge -- et il
    # n avait donc jamais tourne. Un chemin de rapport qui ne s exerce que
    # dans le cas rare est exactement celui qui casse le jour ou on en a
    # besoin.
    distants, _cause_du_detail = _octets_a_la_source(
        arguments.source, ref, chemin_de_la_matrice(VERSION_COPIEE)
    )
    if distants is not None:
        avant = _etats_des_topologies(locaux)
        apres = _etats_des_topologies(distants)
        perdues = sorted(set(avant) - set(apres))
        gagnees = sorted(set(apres) - set(avant))
        degradees = sorted(
            identifiant
            for identifiant in set(avant) & set(apres)
            if avant[identifiant][0] == "demontre" and apres[identifiant][0] != "demontre"
        )
        promues = sorted(
            identifiant
            for identifiant in set(avant) & set(apres)
            if avant[identifiant][0] != "demontre" and apres[identifiant][0] == "demontre"
        )
        for intitule, ensemble in (
            ("topologies RETIREES", perdues),
            ("topologies AJOUTEES", gagnees),
            (
                "🔴 topologies qui PERDENT leur etat `demontre` (toute jointure qui "
                "s y appuyait perd son fondement)",
                degradees,
            ),
            ("🟢 topologies qui DEVIENNENT `demontre`", promues),
        ):
            if ensemble:
                print(f"  {intitule} : {ensemble}")

    if arguments.ref and arguments.ref != commit_declare:
        print(
            f"⚠ Comparaison conduite sur {ref}, alors que la provenance declare "
            f"{commit_declare}."
        )
    return 1


if __name__ == "__main__":
    sys.exit(main())
