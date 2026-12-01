"""Engendrer l inventaire du corpus reglementaire depuis les octets OFFICIELS.

## 🔴 Ce que ce script produit, et ce qu il ne produit pas

Il produit l **inventaire du corpus** : chaque article et chaque annexe du
texte, avec son intitule officiel VERBATIM, son chapitre, sa section, son
origine et ce que l acte modificatif lui a fait. C est le **denominateur de
l axe d exhaustivite**, et il n existait nulle part.

Il ne produit **aucun etat d analyse** et **aucune exigence atomique**. Ce sont
des JUGEMENTS -- les notres --, pas des faits du texte. Les melanger dans un
fichier engendre ferait passer une interpretation pour une lecture :

| objet | nature | ou il vit |
|---|---|---|
| `articles.json` | **derive des octets officiels**, reproductible | ici, engendre |
| etat d analyse par article | **notre jugement**, revisable | artefact declare, a venir |
| exigences atomiques | **notre jugement**, a faire relire par un juriste | referentiel de la couche 3 |

## Reproductibilite

Les octets d entree sont archives sous `sources/` et leur sha256 est declare
dans `SOURCES.json`. 🔴 L empreinte est verifiee **avant** toute analyse :
analyser d abord, ce serait faire confiance a des octets dont on n a pas encore
etabli qu ils sont les bons.

Deux executions sur les memes octets rendent le **meme fichier**. La CI le
mesure en regenerant et en comparant.

## Usage

    python scripts/construire_corpus.py --corpus corpus/eu-ai-act/2026-07-27
    python scripts/construire_corpus.py --corpus corpus/eu-ai-act/2026-07-27 --verifier

`--verifier` n ecrit rien : il regenere en memoire et compare au fichier
suivi. Code `0` si identique, `1` sinon.
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any

if hasattr(sys.stdout, "reconfigure"):
    # 🔴 COV-001 : la console Windows est en cp1252 et les emoji la font lever.
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

#: Guillemets dont le JO entoure un texte INSERE. Ils appartiennent a l acte
#: modificatif, pas au numero d article, et un `Article 4a` sorti avec son
#: guillemet ouvrant ne se rapprocherait d aucun article du texte de base.
GUILLEMETS = '“”‘’"«»'


class CorpusRefuse(Exception):
    """Les octets d entree sont absents, alteres, ou ne portent pas ce qu ils annoncent."""


def _plat(fragment: str) -> str:
    """Texte nu d un fragment de balisage, espaces normalises.

    🔴 `\\xa0` -> espace ordinaire : le JO separe « Article » de son numero par
    une espace INSECABLE. La garder ferait de `Article\\xa01` une cle qui ne
    s apparie avec aucune saisie humaine.
    """
    nu = html.unescape(re.sub(r"<[^>]+>", " ", fragment))
    nu = unicodedata.normalize("NFC", nu).replace("\xa0", " ")
    return re.sub(r"\s+", " ", nu).strip()


def _cle_de_tri(numero: str) -> tuple[int, str]:
    """`4a` vient apres `4`, et `60a` apres `60` -- jamais apres `6`.

    Un tri lexical placerait `100` avant `2`, et `4a` avant `4`. Les deux
    erreurs rendraient un inventaire qui PARAIT complet et qui est desordonne.
    """
    trouve = re.match(r"^(\d+)([a-z]*)$", numero)
    if not trouve:
        msg = f"numero d article inattendu : {numero!r}"
        raise CorpusRefuse(msg)
    return int(trouve.group(1)), trouve.group(2)


#: Les chiffres romains des chapitres, dans l ordre du reglement.
_ROMAINS = [
    "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII",
    "XIII", "XIV",
]


def _cle_de_structure(eli_id: str) -> tuple[int, int]:
    """Trier `cpt_IX` apres `cpt_VIII`, et non alphabetiquement.

    Un tri alphabetique rangerait `cpt_IX` avant `cpt_V` et `cpt_X` avant
    `cpt_XIII` : la table paraitrait ordonnee et suivrait un ordre qui n est
    celui d aucun texte.
    """
    trouve = re.match(r"^cpt_([IVX]+)(?:\.sct_(\d+))?$", eli_id)
    if not trouve:  # pragma: no cover - garde de programmation
        msg = f"identifiant de structure inattendu : {eli_id!r}"
        raise CorpusRefuse(msg)
    romain = trouve.group(1)
    if romain not in _ROMAINS:
        msg = f"chiffre romain hors table : {romain!r}"
        raise CorpusRefuse(msg)
    return _ROMAINS.index(romain), int(trouve.group(2) or 0)


def _empreinte(octets: bytes) -> str:
    return hashlib.sha256(octets).hexdigest()


def _lire_source(racine: Path, declaration: dict[str, Any]) -> str:
    """Lire une source officielle, apres avoir etabli que ce sont les bons octets."""
    cible = racine / "sources" / str(declaration["fichier"])
    if not cible.is_file():
        msg = f"source officielle absente : {cible}"
        raise CorpusRefuse(msg)

    octets = cible.read_bytes()
    obtenue = _empreinte(octets)
    attendue = str(declaration["sha256"])
    if obtenue != attendue:
        msg = (
            f"{cible.name} ne porte pas l empreinte declaree -- attendue "
            f"{attendue}, obtenue {obtenue}"
        )
        raise CorpusRefuse(msg)

    declares = int(declaration["octets"])
    if declares != len(octets):
        msg = f"{cible.name} pese {len(octets)} octets, la declaration en dit {declares}"
        raise CorpusRefuse(msg)

    # 🔴 Decodage STRICT. Un `errors="replace"` ici remplacerait un octet
    # illegal par `?` et l intitule officiel sortirait mutile sans que rien ne
    # le signale -- une alteration silencieuse d un texte de loi.
    return octets.decode("utf-8")


def _offsets_structure(texte: str) -> list[tuple[int, str, str]]:
    """Les chapitres et sections, dans l ordre du document, avec leur position.

    L appartenance d un article a son chapitre est deduite de l ORDRE du
    document : l inventaire suit le texte, donc le dernier chapitre ouvert
    avant un article est le sien. C est plus sur qu un comptage de balises
    fermantes sur un document de 1,2 Mo.
    """
    reperes: list[tuple[int, str, str]] = []
    for trouve in re.finditer(r'<div[^>]*\sid="(cpt_[IVX]+)"', texte):
        reperes.append((trouve.start(), "chapitre", trouve.group(1)))
    for trouve in re.finditer(r'<div[^>]*\sid="(cpt_[IVX]+\.sct_\d+)"', texte):
        reperes.append((trouve.start(), "section", trouve.group(1)))
    reperes.sort()
    return reperes


def _intitules_de_structure(texte: str) -> dict[str, str]:
    """L intitule officiel de chaque chapitre et de chaque section."""
    intitules: dict[str, str] = {}
    for trouve in re.finditer(
        r'<div[^>]*\sid="((?:cpt_[IVX]+)(?:\.sct_\d+)?)\.tit_1"[^>]*>(.*?)</div>',
        texte,
        re.S,
    ):
        intitules[trouve.group(1)] = _plat(trouve.group(2))
    return intitules


def _articles_du_texte_de_base(texte: str) -> list[dict[str, Any]]:
    """Les articles de l acte de base, avec chapitre, section et intitule verbatim."""
    reperes = _offsets_structure(texte)
    intitules = _intitules_de_structure(texte)

    articles: list[dict[str, Any]] = []
    for trouve in re.finditer(
        r'<div[^>]*\sid="art_(\d+)"[^>]*>\s*'
        r'<p[^>]*class="oj-ti-art"[^>]*>(.*?)</p>.*?'
        r'class="oj-sti-art"[^>]*>(.*?)</p>',
        texte,
        re.S,
    ):
        position = trouve.start()
        chapitre = section = None
        for debut, genre, identifiant in reperes:
            if debut > position:
                break
            if genre == "chapitre":
                chapitre, section = identifiant, None
            else:
                section = identifiant

        libelle = _plat(trouve.group(2))
        numero = libelle.removeprefix("Article").strip().strip(GUILLEMETS)
        if numero != trouve.group(1):
            msg = (
                f"desaccord entre l identifiant ELI art_{trouve.group(1)} et le "
                f"libelle {libelle!r} -- l inventaire ne peut pas trancher"
            )
            raise CorpusRefuse(msg)

        articles.append(
            {
                "numero": numero,
                "eli_id": f"art_{numero}",
                "intitule_officiel": _plat(trouve.group(3)),
                "chapitre": chapitre,
                "chapitre_intitule": intitules.get(chapitre or "", None),
                "section": section,
                "section_intitule": intitules.get(section or "", None),
                "origine": "acte_de_base",
            }
        )
    return articles


def _annexes_du_texte_de_base(texte: str) -> list[dict[str, Any]]:
    """Les annexes de l acte de base, numero et intitule officiel.

    🔴 Le bornage est la REGION entre deux divs d annexe, pas une fenetre de
    N caracteres. Une premiere version bornait sur le premier `</table>` dans
    4 000 caracteres : l annexe VI n en porte pas, elle a donc ete PERDUE, et
    le decompte est sorti a **12 au lieu de 13** sans qu une seule ligne ne
    rougisse.

    C est pourquoi le rapprochement ci-dessous existe : il compare le nombre
    d annexes extraites au nombre de divs `anx_` du document. Un extracteur qui
    en perd une LEVE desormais, au lieu de rendre un inventaire qui parait
    complet.
    """
    bornes = [
        (trouve.start(), trouve.group(1))
        for trouve in re.finditer(r'<div[^>]*\sid="anx_([IVX]+)"', texte)
    ]
    annexes: list[dict[str, Any]] = []
    for rang, (debut, numero) in enumerate(bornes):
        fin = bornes[rang + 1][0] if rang + 1 < len(bornes) else len(texte)
        titres = [
            _plat(x)
            for x in re.findall(
                r'class="oj-doc-ti"[^>]*>(.*?)</p>', texte[debut:fin], re.S
            )
        ]
        # Le premier titre est « ANNEX <n> », le second son objet.
        annexes.append(
            {
                "numero": numero,
                "eli_id": f"anx_{numero}",
                "intitule_officiel": titres[1] if len(titres) > 1 else None,
                "origine": "acte_de_base",
            }
        )

    if len(annexes) != len(bornes):  # pragma: no cover - garde de programmation
        msg = f"{len(bornes)} annexes annoncees, {len(annexes)} extraites"
        raise CorpusRefuse(msg)
    sans_intitule = [a["numero"] for a in annexes if not a["intitule_officiel"]]
    if sans_intitule:
        msg = f"annexes sans intitule officiel extrait : {sans_intitule}"
        raise CorpusRefuse(msg)
    return annexes


def _items_d_amendement(texte: str) -> list[dict[str, Any]]:
    """Les items de premier niveau de l article qui modifie l acte de base.

    🔴 La selection est une SEQUENCE CROISSANTE, pas une expression reguliere
    seule. Le corps porte des `(a)`, `(b)` imbriques et des `(1)` cites DANS
    des citations : seule la suite `(1) (2) (3) ...` sans trou identifie les
    items de premier niveau. Un comptage naif en trouverait des dizaines de
    trop, et le decompte paraitrait precis.
    """
    nu = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", texte)))
    nu = unicodedata.normalize("NFC", nu).replace("\xa0", " ")

    debut = nu.find("Regulation (EU) 2024/1689 is amended as follows:")
    fin = nu.find("Amendments to Regulation (EU) 2018/1139")
    if debut < 0 or fin <= debut:
        msg = "l article modificatif de 2024/1689 n a pas ete localise"
        raise CorpusRefuse(msg)
    corps = nu[debut:fin]

    bornes: list[tuple[int, int, int]] = []
    attendu = 1
    for trouve in re.finditer(r"\((\d{1,3})\)\s", corps):
        if int(trouve.group(1)) == attendu:
            bornes.append((attendu, trouve.start(), trouve.end()))
            attendu += 1

    items: list[dict[str, Any]] = []
    for rang, (numero, _, apres) in enumerate(bornes):
        termine = bornes[rang + 1][1] if rang + 1 < len(bornes) else len(corps)
        items.append(
            {
                "item": numero,
                "texte": corps[apres:termine].strip(),
            }
        )
    return items


def _dispositions_touchees(item_texte: str) -> dict[str, Any]:
    """La disposition que l item MODIFIE, et comment.

    🔴 La cible, pas les citations. Une premiere version prenait tous les
    `Article N` des deux cents premiers caracteres : elle a flague **41**
    articles comme modifies, la ou le texte en touche **36**. Les cinq de trop,
    mesures :

    | article | pourquoi il etait flague a tort |
    |---|---|
    | **7** | seulement CITE dans le texte remplacant de l item 37, qui enumere les habilitations a prendre des actes delegues |
    | **12** | seulement CITE dans le paragraphe ajoute par l item 18 |
    | `4a`, `60a`, `75a` | **crees**, pas modifies -- les compter comme modifies ferait compter deux fois la meme nouveaute |

    Un champ nomme « modifie par » qui signifie « cite quelque part » est pire
    qu absent : il se lit comme un fait et il est faux.

    La regle qui tranche : **couper l item au premier guillemet ouvrant**. Le
    JO entoure de guillemets le texte INSERE ou REMPLACANT, et c est la, et
    seulement la, que vivent les renvois a d autres articles. Ce qui precede le
    premier guillemet est la phrase d attaque, qui nomme la cible.
    """
    coupe = re.split(r"[‘“«]", item_texte, maxsplit=1)[0]

    articles = [m.group(1) for m in re.finditer(r"\bArticle (\d+[a-z]?)\b", coupe)]
    annexes = [m.group(1) for m in re.finditer(r"\bAnnex ([IVX]+)\b", coupe)]

    if re.search(r"following [Aa]rticles? (?:is|are) inserted", coupe):
        nature = "insertion_d_article"
    elif re.search(r"following [Aa]nnex is added", coupe):
        nature = "ajout_d_annexe"
    elif re.search(r"\bis replaced by the following\b", coupe):
        nature = "remplacement"
    elif re.search(r"\b(?:is|are) deleted\b", coupe):
        nature = "suppression"
    elif re.search(r"\b(?:is|are) added\b", coupe):
        nature = "ajout"
    elif re.search(r"\b(?:is|are) amended as follows\b", coupe):
        nature = "modification"
    elif re.search(r"\b(?:is|are) inserted\b", coupe):
        # ⚠ A DISTINGUER de `insertion_d_article`, et l ordre des branches le
        # fait : « the following paragraphs are inserted » ajoute des
        # paragraphes DANS un article existant -- l item 8 et l article 6. Un
        # article cree et un article complete ne se comptent pas ensemble.
        nature = "insertion_dans_la_disposition"
    else:
        nature = "non_qualifie"

    # Une insertion ou un ajout ne MODIFIE aucun article existant : il en cree
    # un. Lui attribuer une cible ferait compter deux fois la meme nouveaute.
    cree = nature in ("insertion_d_article", "ajout_d_annexe")
    return {
        "nature": nature,
        "article_cible": None if cree or not articles else articles[0],
        "annexe_cible": None if cree or not annexes else annexes[0],
    }


def _articles_inseres(texte: str) -> list[dict[str, Any]]:
    """Les articles que l acte modificatif INSERE dans l acte de base.

    Ils sont marques dans l acte modificatif comme des articles ordinaires,
    guillemet ouvrant du JO compris. Ne sont retenus que ceux dont le numero
    porte un SUFFIXE de lettre -- `4a`, `60a`, `75a` --, parce qu un numero nu
    dans l acte modificatif designe un de SES propres articles.
    """
    inseres: list[dict[str, Any]] = []
    for trouve in re.finditer(
        r'class="oj-ti-art"[^>]*>(.*?)</p>.*?class="oj-sti-art"[^>]*>(.*?)</p>',
        texte,
        re.S,
    ):
        libelle = _plat(trouve.group(1)).strip(GUILLEMETS)
        numero = libelle.removeprefix("Article").strip().strip(GUILLEMETS)
        if not re.match(r"^\d+[a-z]+$", numero):
            continue
        inseres.append(
            {
                "numero": numero,
                "eli_id": f"art_{numero}",
                "intitule_officiel": _plat(trouve.group(2)),
                "chapitre": None,
                "chapitre_intitule": None,
                "section": None,
                "section_intitule": None,
                "origine": "insere_par_2026_1744",
            }
        )
    inseres.sort(key=lambda a: _cle_de_tri(str(a["numero"])))
    return inseres


def _annexes_ajoutees(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Les annexes que l acte modificatif AJOUTE."""
    ajoutees: list[dict[str, Any]] = []
    for item in items:
        trouve = re.search(
            r"following Annex is added:\s*.?Annex ([IVX]+)\s+(.{0,160})",
            str(item["texte"]),
        )
        if trouve:
            ajoutees.append(
                {
                    "numero": trouve.group(1),
                    "eli_id": f"anx_{trouve.group(1)}",
                    "intitule_officiel": trouve.group(2).strip().rstrip(".").strip(),
                    "origine": "ajoute_par_2026_1744",
                    "item_d_amendement": item["item"],
                }
            )
    return ajoutees


def construire(racine: Path) -> dict[str, Any]:
    """L inventaire complet, derive des seuls octets officiels archives."""
    fiche = racine / "SOURCES.json"
    if not fiche.is_file():
        msg = f"declaration de sources absente : {fiche}"
        raise CorpusRefuse(msg)
    sources = json.loads(fiche.read_text(encoding="utf-8"))

    par_role = {str(s["role"]): s for s in sources["sources"]}
    texte_base = _lire_source(racine, par_role["acte_de_base"])
    texte_amendement = _lire_source(racine, par_role["acte_modificatif"])

    articles_base = _articles_du_texte_de_base(texte_base)
    annexes_base = _annexes_du_texte_de_base(texte_base)
    inseres = _articles_inseres(texte_amendement)
    items = _items_d_amendement(texte_amendement)
    ajoutees = _annexes_ajoutees(items)

    # Rapprochement : les articles annonces par l acte de base doivent etre
    # tous presents, sans trou dans la numerotation.
    numeros = [int(str(a["numero"])) for a in articles_base]
    attendus = list(range(1, len(numeros) + 1))
    if sorted(numeros) != attendus:
        manquants = sorted(set(attendus) - set(numeros))
        msg = f"trous dans la numerotation de l acte de base : {manquants}"
        raise CorpusRefuse(msg)

    touches: set[str] = set()
    amendements: list[dict[str, Any]] = []
    for item in items:
        qualifie = _dispositions_touchees(str(item["texte"]))
        if qualifie["article_cible"]:
            touches.add(str(qualifie["article_cible"]))
        amendements.append(
            {
                "item": item["item"],
                "nature": qualifie["nature"],
                "article_cible": qualifie["article_cible"],
                "annexe_cible": qualifie["annexe_cible"],
                # 🔴 Un extrait BORNE, et la borne est annoncee. Recopier les
                # 71 ko du corps d amendement ferait de cet inventaire une
                # seconde copie du JO, qui divergerait de la premiere.
                "extrait": str(item["texte"])[:180],
            }
        )

    consolides = sorted(
        articles_base + inseres, key=lambda a: _cle_de_tri(str(a["numero"]))
    )
    # Le rattachement des articles INSERES est DEDUIT de leur voisin numerique
    # -- `4a` suit `4`, `75a` suit `75` --, et le champ `chapitre_source` le
    # declare. 🔴 L acte modificatif ne nomme pas le chapitre d accueil : le
    # deduire est raisonnable, le presenter comme lu serait faux.
    par_numero = {str(a["numero"]): a for a in articles_base}
    for article in consolides:
        article["modifie_par_2026_1744"] = str(article["numero"]) in touches
        if article["origine"] == "acte_de_base":
            article["chapitre_source"] = "texte_officiel"
            continue
        base, _ = _cle_de_tri(str(article["numero"]))
        voisin = par_numero.get(str(base))
        article["chapitre"] = voisin["chapitre"] if voisin else None
        article["chapitre_intitule"] = voisin["chapitre_intitule"] if voisin else None
        article["section"] = voisin["section"] if voisin else None
        article["section_intitule"] = voisin["section_intitule"] if voisin else None
        article["chapitre_source"] = (
            "deduit_du_voisin_numerique" if voisin else "indetermine"
        )

    return {
        "document": "inventaire-corpus-reglementaire",
        "schema_version": 1,
        "corpus_id": str(sources["corpus_id"]),
        "corpus_version": str(sources["corpus_version"]),
        "engendre_par": "scripts/construire_corpus.py",
        "ce_que_ce_fichier_est": (
            "L inventaire du corpus, DERIVE des octets officiels archives sous "
            "sources/ et reproductible a l identique. Il ne porte AUCUN etat "
            "d analyse et AUCUNE exigence atomique : ce sont des jugements, pas "
            "des faits du texte."
        ),
        "sources": sources["sources"],
        "decomptes": {
            "articles_acte_de_base": len(articles_base),
            "articles_inseres": len(inseres),
            "articles_corpus_consolide": len(consolides),
            "annexes_acte_de_base": len(annexes_base),
            "annexes_ajoutees": len(ajoutees),
            "annexes_corpus_consolide": len(annexes_base) + len(ajoutees),
            "items_d_amendement": len(items),
            "articles_touches_par_l_amendement": len(touches),
        },
        # ⚠ `structure` et non `chapitres` : la table porte les chapitres ET
        # les sections. Un champ nomme `chapitres` qui en compte 29 pour
        # treize chapitres se lirait comme un decompte, et serait faux.
        "structure": [
            {
                "eli_id": identifiant,
                "genre": "section" if ".sct_" in identifiant else "chapitre",
                "intitule_officiel": intitule,
            }
            for identifiant, intitule in sorted(
                _intitules_de_structure(texte_base).items(),
                key=lambda couple: _cle_de_structure(couple[0]),
            )
        ],
        "articles": consolides,
        "annexes": annexes_base + ajoutees,
        "amendements": amendements,
    }


def _ecrire(cible: Path, inventaire: dict[str, Any]) -> bytes:
    """Octets canoniques de l inventaire -- memes entrees, memes octets.

    `sort_keys=False` A DESSEIN : l ordre des cles est celui du document, qui
    se lit de haut en bas. Le determinisme vient de l ordre STABLE des listes,
    pas d un tri alphabetique des cles qui rendrait le fichier illisible.
    """
    octets = (
        json.dumps(inventaire, ensure_ascii=False, indent=2, sort_keys=False) + "\n"
    ).encode("utf-8")
    cible.write_bytes(octets)
    return octets


def main(argv: list[str] | None = None) -> int:
    analyseur = argparse.ArgumentParser(description="Engendrer l inventaire du corpus")
    analyseur.add_argument("--corpus", type=Path, required=True)
    analyseur.add_argument(
        "--verifier",
        action="store_true",
        help="n ecrit rien : regenere et compare au fichier suivi",
    )
    arguments = analyseur.parse_args(argv)

    inventaire = construire(arguments.corpus)
    cible = arguments.corpus / "articles.json"
    attendus = (
        json.dumps(inventaire, ensure_ascii=False, indent=2, sort_keys=False) + "\n"
    ).encode("utf-8")

    if arguments.verifier:
        if not cible.is_file():
            print(f"[ABSENT] {cible} n existe pas")
            return 1
        presents = cible.read_bytes()
        if presents == attendus:
            print(f"[IDENTIQUE] {cible} -- {len(presents)} octets")
            return 0
        print(
            f"[DIVERGENT] {cible} -- suivi {_empreinte(presents)}, "
            f"regenere {_empreinte(attendus)}"
        )
        return 1

    _ecrire(cible, inventaire)
    decomptes = inventaire["decomptes"]
    print(f"[ECRIT] {cible} -- {len(attendus)} octets")
    for cle, valeur in decomptes.items():
        print(f"  {cle:42} {valeur}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
