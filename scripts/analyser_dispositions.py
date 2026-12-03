"""Analyser les dispositions normatives du corpus -- niveau 2 des quatre.

## 🔴 Les quatre niveaux, et ce script tient le deuxieme

| niveau | ce qu il etablit | ou il vit | reproductible ? |
|---|---|---|---|
| **1. inventaire** | l article existe, avec son intitule officiel | `articles.json` | 🟢 oui, depuis les octets du JO |
| **2. analyse** | l article porte N phrases normatives, adressees a telles classes | **`dispositions.json`** | 🟢 oui, depuis les memes octets |
| **3. interpretation** | ces phrases se decomposent en telles exigences atomiques | referentiel de la couche 3 | 🔴 non -- c est un jugement |
| **4. validation juridique** | un juriste a pris position | nulle part a ce jour | 🔴 non -- c est un acte |

⚠ **Confondre le niveau 2 et le niveau 3 est la faute que ce decoupage existe
pour empecher.** Compter des phrases normatives n est pas les decomposer en
exigences : l article 72(2) porte UNE phrase et TROIS verbes -- « collecter,
documenter et analyser » --, dont NeoMundi n en couvre que deux. Un decompte de
phrases la compte une fois.

## L unite est la PHRASE, et le chiffre brut est different

Les 113 articles de l acte de base portent **868** occurrences du marqueur
`shall`, reparties sur **781** phrases : quatre-vingt-sept phrases en portent
plusieurs. L unite retenue est la **phrase**, parce qu une phrase est
l expression d une disposition, alors qu une occurrence de `shall` peut n etre
que la coordination de deux verbes.

🔴 Les deux nombres sont publies. Ne publier que l un des deux laisserait
croire a une precision qui n existe pas.

## 🔴 Le classement du destinataire, et la methode qui a ete ECARTEE

Une premiere version prenait **le segment capitalise precedant immediatement**
le marqueur. Elle a ete mesuree, puis jetee, parce qu elle captait la FIN d un
groupe nominal et non son sujet : *« Providers of high-risk AI systems referred
to in Annex III shall... »* y rendait `Annex III`, et *« ...of this Regulation
shall... »* rendait `Regulation` -- vingt-et-une fois.

**Effet mesure sur le resultat, et il n etait pas marginal :**

| | methode ecartee | methode retenue |
|---|---|---|
| phrases normatives | 650 | **781** |
| dispositions `operateur` | 74 | **132** |
| articles portant une obligation d operateur | 32 | **44** |

Elle sous-comptait donc le perimetre applicable de **douze articles sur
quarante-quatre**, soit plus du quart -- et dans le sens qui arrange, celui qui
reduit le travail a faire. C est `COV-006`.

La methode retenue cherche les mots de role dans **tout le prefixe de la
phrase**, avant le marqueur. Quand plusieurs classes y figurent, la phrase est
classee `plusieurs_classes` -- jamais attribuee a l une d elles.

🔴 **La classe `indetermine` n est pas un echec de l extracteur, c est le
resultat le plus honnete qu il puisse rendre.** Le reglement ecrit souvent
*« High-risk AI systems shall comply with... »* : le sujet est une CHOSE, et
savoir qui en porte l obligation exige de lire les articles d attribution.
Attribuer d office au fournisseur serait une interpretation deguisee en
extraction.

## Usage

    python scripts/analyser_dispositions.py --corpus corpus/eu-ai-act/2026-07-27
    python scripts/analyser_dispositions.py --corpus ... --verifier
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

#: Longueur maximale d un extrait conserve. 🔴 Borne ANNONCEE : recopier les
#: phrases entieres ferait de ce fichier une seconde copie du JO.
BORNE_EXTRAIT = 200

#: 🔴 Les classes d adressataire, domaine FERME, du plus specifique au plus
#: general. L ordre ne sert PAS a trancher -- une phrase ou plusieurs classes
#: figurent est classee `plusieurs_classes`, jamais attribuee a la premiere.
#: Il sert a rendre les motifs lisibles.
#:
#: ⚠ Il n existe PAS de classe `autre`. Une classe fourre-tout aurait absorbe
#: en silence des sujets qu il faut regarder ; `indetermine` conserve le prefixe
#: borne pour qu un humain le voie.
CLASSES: tuple[tuple[str, str], ...] = (
    (
        "operateur",
        r"(?:providers?|deployers?|importers?|distributors?"
        r"|authorised representatives?|prospective providers?|operators?)",
    ),
    (
        "organisme_notifie",
        r"(?:notified bod(?:y|ies)|notifying authorit(?:y|ies)"
        r"|conformity assessment bod(?:y|ies))",
    ),
    (
        "autorite_nationale",
        r"(?:national competent authorit(?:y|ies)"
        r"|market surveillance authorit(?:y|ies)|competent authorit(?:y|ies)"
        r"|data protection authorit(?:y|ies))",
    ),
    (
        "institution_union",
        r"(?:the commission|ai office|the board|advisory forum|scientific panel"
        r"|european data protection supervisor)",
    ),
    ("etat_membre", r"(?:member states?)"),
)

#: Les classes que le classement peut rendre, au-dela de `CLASSES`.
CLASSES_SUPPLEMENTAIRES: tuple[str, ...] = ("plusieurs_classes", "indetermine")


class AnalyseRefusee(Exception):
    """Les octets d entree sont absents, alteres, ou l analyse ne se rapproche pas."""


def _plat(fragment: str) -> str:
    nu = html.unescape(re.sub(r"<[^>]+>", " ", fragment))
    nu = unicodedata.normalize("NFC", nu).replace("\xa0", " ")
    return re.sub(r"\s+", " ", nu).strip()


def _empreinte(octets: bytes) -> str:
    return hashlib.sha256(octets).hexdigest()


def _classer(prefixe: str) -> tuple[str, list[str]]:
    """La classe d une phrase, d apres les roles cites AVANT le marqueur.

    🔴 Plusieurs classes dans le prefixe ne se tranchent pas : la phrase est
    `plusieurs_classes` et les classes trouvees sont conservees. Choisir la
    premiere serait une attribution, et une attribution est une lecture
    juridique.
    """
    bas = prefixe.lower()
    trouvees = [
        nom for nom, motif in CLASSES if re.search(rf"\b{motif}\b", bas)
    ]
    if len(trouvees) == 1:
        return trouvees[0], trouvees
    if len(trouvees) > 1:
        return "plusieurs_classes", trouvees
    return "indetermine", []


def _articles_du_texte(texte: str) -> list[tuple[str, str]]:
    """Le corps plat de chaque article, borne par le suivant -- ou par l ANNEXE.

    🔴 LE DERNIER ARTICLE NE S ARRETE PAS A LA FIN DU DOCUMENT. Apres le
    dernier article du dispositif viennent les ANNEXES, et une borne a
    `len(texte)` les avale toutes.

    ⚠ Defaut MESURE le 2026-12-03 sur l acte de base :

        art. 113   61 507 caracteres captures   -- 32x la mediane (1 927)
                   contenait les TREIZE annexes

    Consequence : les phrases classees `operateur` de l article 113 venaient
    des annexes VII et VIII -- « ANNEX VIII Information to be submitted upon
    the registration » y figurait litteralement. Avec **9** obligations
    d operateur ainsi comptees, l article 113 -- « Entry into force and
    application », qui ne porte AUCUNE obligation substantielle -- arrivait
    **premier** de la file de travail STRICT. L instruction aurait commence
    par le mauvais article.

    🔴 Et c est la MEME faute que pour les articles inseres, au niveau
    general : une borne de fin prise « jusqu au prochain repere du meme type »
    ignore qu un autre type de repere peut survenir avant. Corriger le cas
    particulier sans poser la regle au niveau general laisse le defaut
    ailleurs -- c est `R1`, pour la quatrieme fois.
    """
    bornes = [
        (trouve.start(), trouve.group(1))
        for trouve in re.finditer(r'<div[^>]*\sid="art_(\d+)"', texte)
    ]
    if not bornes:
        msg = "aucun article localise dans les octets fournis"
        raise AnalyseRefusee(msg)

    # 🔴 La premiere ANNEXE borne le dernier article. Meme idiome d ancre que
    # les articles -- `<div id="anx_...">` --, pour que deux lecteurs du meme
    # texte n en aient pas deux decoupages.
    annexes = [t.start() for t in re.finditer(r'<div[^>]*\sid="anx_', texte)]
    fin_du_dispositif = min(annexes) if annexes else len(texte)

    corps: list[tuple[str, str]] = []
    for rang, (debut, numero) in enumerate(bornes):
        fin = bornes[rang + 1][0] if rang + 1 < len(bornes) else fin_du_dispositif
        # ⚠ Un article qui commencerait APRES la premiere annexe serait une
        # anomalie de structure : on ne le tronque pas en silence.
        if fin <= debut:
            msg = (
                f"l article {numero} commence apres la premiere annexe "
                f"(position {debut} > {fin_du_dispositif}) : la structure du "
                "document n est pas celle qu on attend"
            )
            raise AnalyseRefusee(msg)
        corps.append((numero, _plat(texte[debut:fin])))
    return corps


def _phrases(corps: str) -> list[str]:
    """Decoupe en phrases : un point ou point-virgule, puis une majuscule.

    ⚠ Heuristique, et elle se trompe sur les abreviations. Le reglement en
    emploie peu dans ses dispositions ; le choix est declare plutot que
    presente comme une analyse de langue.
    """
    return re.split(r"(?<=[.;])\s+(?=[A-Z0-9])", corps)


def _dispositions(corps: str) -> tuple[list[dict[str, Any]], int]:
    """Les phrases normatives d un article, et le nombre brut de marqueurs."""
    brut = len(re.findall(r"\bshall\b", corps))
    trouvees: list[dict[str, Any]] = []
    for phrase in _phrases(corps):
        marqueur = re.search(r"\bshall(\s+not)?\b", phrase)
        if not marqueur:
            continue
        prefixe = phrase[: marqueur.start()]
        classe, classes = _classer(prefixe)
        trouvees.append(
            {
                "classe": classe,
                "classes_trouvees": classes,
                "nature": "interdiction" if marqueur.group(1) else "obligation",
                "marqueurs_dans_la_phrase": len(re.findall(r"\bshall\b", phrase)),
                # 🔴 Extraits BORNES, et la borne est declaree dans la methode.
                "prefixe": prefixe.strip()[-BORNE_EXTRAIT:],
                "extrait": phrase.strip()[:BORNE_EXTRAIT],
            }
        )
    return trouvees, brut


#: 🔴 Un TITRE d article se distingue d un RENVOI par ce qui le SUIT. Mesure
#: sur l item 32 de 2026/1744, qui insere quatre articles : il porte
#: **4 titres** et **10 renvois** a ces memes numeros.
#:
#:     Article 75d  Safeguards and further specification    -> TITRE
#:     Article 75d(3) shall specify the first and second    -> renvoi
#:
#: ⚠ La premiere version gardait la PREMIERE occurrence de chaque numero.
#: Pour `75d`, c etait un renvoi situe DANS l article 75c : le corps extrait
#: commencait au milieu d un autre article. **Un renvoi n est pas une
#: definition** -- c est la meme regle que la coupe au premier guillemet, un
#: cran plus bas.
MOTIF_TITRE_INSERE = r"Article\s+(\d+[a-z]+)(?=\s+[A-Z])"


def _corps_des_articles_inseres(texte_modificatif: str) -> dict[str, str]:
    """Le corps de chaque article insere, borne DANS la citation qui l insere.

    🔴 POURQUOI LA BORNE EST LA CITATION, et non le titre d article suivant.
    Les articles inseres ne sont pas contigus dans l acte modificatif : chacun
    vit dans un item different. Couper de `Article 4a` au titre d article
    SUIVANT avale tous les items intermediaires -- mesure : 27 347 caracteres
    au lieu de 2 709, soit dix fois trop, et le corps de l article 4a
    contenait alors du texte des articles 6, 10 et 57.

    ⚠ L extracteur d items est REUTILISE (`construire_corpus`), jamais
    reecrit : deux lecteurs du meme texte ne doivent pas en avoir deux
    decoupages.
    """
    from construire_corpus import _items_d_amendement

    corps: dict[str, str] = {}
    for item in _items_d_amendement(texte_modificatif):
        texte = str(item["texte"])
        chapeau = re.split(r"[‘“«]", texte, maxsplit=1)[0]
        if not re.search(r"following [Aa]rticles? (?:is|are) inserted", chapeau):
            continue
        titres = [
            (trouve.start(), trouve.group(1))
            for trouve in re.finditer(MOTIF_TITRE_INSERE, texte)
        ]
        for rang, (debut, numero) in enumerate(titres):
            fin = titres[rang + 1][0] if rang + 1 < len(titres) else len(texte)
            corps[numero] = texte[debut:fin]
    return corps


def analyser(racine: Path) -> dict[str, Any]:
    """L analyse des dispositions, derivee des seuls octets officiels archives."""
    sources = json.loads((racine / "SOURCES.json").read_text(encoding="utf-8"))
    par_role = {str(s["role"]): s for s in sources["sources"]}
    declaration = par_role["acte_de_base"]

    def _lire(declaree: dict[str, Any]) -> str:
        """Les octets d une source officielle, APRES verification d empreinte."""
        cible = racine / "sources" / str(declaree["fichier"])
        octets = cible.read_bytes()
        obtenue = _empreinte(octets)
        if obtenue != str(declaree["sha256"]):
            msg = (
                f"{cible.name} ne porte pas l empreinte declaree -- attendue "
                f"{declaree['sha256']}, obtenue {obtenue}"
            )
            raise AnalyseRefusee(msg)
        return octets.decode("utf-8")

    texte = _lire(declaration)
    # 🔴 L acte MODIFICATIF est lu lui aussi, et son empreinte est verifiee de
    # la meme facon : les six articles inseres n existent que la.
    texte_modificatif = _lire(par_role["acte_modificatif"])

    inventaire = json.loads((racine / "articles.json").read_text(encoding="utf-8"))
    inseres = [
        str(a["numero"])
        for a in inventaire["articles"]
        if a["origine"] != "acte_de_base"
    ]

    lignes: list[dict[str, Any]] = []
    par_classe: dict[str, int] = {nom: 0 for nom, _ in CLASSES}
    for nom in CLASSES_SUPPLEMENTAIRES:
        par_classe[nom] = 0
    total = 0
    total_brut = 0

    for numero, corps in _articles_du_texte(texte):
        dispositions, brut = _dispositions(corps)
        total_brut += brut
        decomptes: dict[str, int] = {}
        for disposition in dispositions:
            classe = str(disposition["classe"])
            decomptes[classe] = decomptes.get(classe, 0) + 1
            par_classe[classe] = par_classe.get(classe, 0) + 1
        total += len(dispositions)
        lignes.append(
            {
                "numero": numero,
                "analyse_mecanique": "faite",
                "phrases_normatives": len(dispositions),
                "marqueurs_bruts": brut,
                "par_classe": dict(sorted(decomptes.items())),
                "detail": dispositions,
            }
        )

    # 🔴 Les articles INSERES par l acte modificatif. Leur texte vit a
    # l interieur des guillemets de l acte modificatif, pas dans l acte de
    # base. La version precedente les inscrivait `non_faite` avec la raison, et
    # cette lacune nommee est desormais COMBLEE : ils sont analyses par le MEME
    # extracteur, sur l acte modificatif.
    #
    # ⚠ Six articles sur 119 portaient `phrases_normatives: 0`, et ce sont les
    # articles NOUVEAUX -- donc les plus susceptibles de porter des obligations
    # neuves. Un zero qui vient du lecteur, et non du texte, se lit comme un
    # article sans obligation.
    corps_inseres = _corps_des_articles_inseres(texte_modificatif)

    # 🔴 Le rapprochement AVANT l analyse. Si l extracteur ne retrouve pas
    # exactement les articles que l inventaire annonce comme inseres, le
    # decompte serait faux dans un sens qu aucune epreuve d aval ne verrait.
    if set(corps_inseres) != set(inseres):
        msg = (
            "les articles inseres extraits de l acte modificatif ne concordent "
            f"pas avec l inventaire -- inventaire {sorted(inseres)}, extraits "
            f"{sorted(corps_inseres)}"
        )
        raise AnalyseRefusee(msg)

    for numero in inseres:
        dispositions, brut = _dispositions(corps_inseres[numero])
        total_brut += brut
        decomptes = {}
        for disposition in dispositions:
            classe = str(disposition["classe"])
            decomptes[classe] = decomptes.get(classe, 0) + 1
            par_classe[classe] = par_classe.get(classe, 0) + 1
        total += len(dispositions)
        lignes.append(
            {
                "numero": numero,
                "analyse_mecanique": "faite",
                # 🔴 La SOURCE est declaree, parce qu elle differe : ces six
                # articles ne sont pas dans l acte de base, et un lecteur qui
                # verifierait leur texte la ne le trouverait pas.
                "source": "acte_modificatif",
                "caracteres_du_corps": len(corps_inseres[numero]),
                "phrases_normatives": len(dispositions),
                "marqueurs_bruts": brut,
                "par_classe": dict(sorted(decomptes.items())),
                "detail": dispositions,
            }
        )

    rapproches = {str(x["numero"]) for x in lignes}
    attendus = {str(a["numero"]) for a in inventaire["articles"]}
    if rapproches != attendus:
        msg = (
            f"l analyse ne couvre pas l inventaire -- manquants "
            f"{sorted(attendus - rapproches)}, etrangers "
            f"{sorted(rapproches - attendus)}"
        )
        raise AnalyseRefusee(msg)

    analysees = [x for x in lignes if x["analyse_mecanique"] == "faite"]
    avec_operateur = [x for x in lignes if x["par_classe"].get("operateur")]
    avec_plusieurs = [x for x in lignes if x["par_classe"].get("plusieurs_classes")]

    return {
        "document": "analyse-mecanique-des-dispositions",
        "schema_version": 1,
        "corpus_id": str(inventaire["corpus_id"]),
        "corpus_version": str(inventaire["corpus_version"]),
        "engendre_par": "scripts/analyser_dispositions.py",
        "niveau": 2,
        "ce_que_ce_fichier_est": (
            "Le niveau 2 des quatre : l ANALYSE. Combien de phrases normatives "
            "chaque article porte, et a quelle classe d adressataire chacune "
            "s adresse. Derive des octets du Journal officiel, donc "
            "reproductible. Ce n est NI l inventaire (niveau 1), NI la "
            "decomposition en exigences atomiques (niveau 3), NI une position "
            "juridique (niveau 4)."
        ),
        "methode": {
            "unite": "la PHRASE, pas l occurrence du marqueur",
            "marqueur": "shall / shall not",
            "destinataire": (
                "les mots de role cherches dans TOUT le prefixe de la phrase, "
                "avant le marqueur. Plusieurs classes dans le prefixe rendent "
                "`plusieurs_classes`, jamais une attribution."
            ),
            "decoupe_en_phrases": (
                "un point ou point-virgule suivi d une majuscule. ⚠ Heuristique, "
                "qui se trompe sur les abreviations."
            ),
            "classes": [nom for nom, _ in CLASSES] + list(CLASSES_SUPPLEMENTAIRES),
            "borne_des_extraits": BORNE_EXTRAIT,
            "methode_ECARTEE": (
                "Le segment capitalise precedant immediatement le marqueur. "
                "Mesuree puis jetee : elle captait la FIN d un groupe nominal et "
                "non son sujet, et sous-comptait les obligations d operateur de "
                "74 a 132 et les articles concernes de 32 a 44. C est `COV-006`."
            ),
            "ce_que_la_methode_N_ETABLIT_PAS": [
                "🔴 Que le jeu de motifs soit le bon. Il DECIDE ce qui compte "
                "comme disposition normative, et ce choix n est pas une lecture "
                "juridique. La reproductibilite ne rend pas la methode juste.",
                "🔴 Qui porte l obligation quand le sujet est une chose. "
                "« High-risk AI systems shall comply with... » : l attribution "
                "exige de lire les articles d attribution, et `indetermine` le "
                "dit au lieu de l inventer.",
                "🔴 Qu une phrase vaille une exigence. L article 72(2) porte UNE "
                "phrase et TROIS verbes -- collecter, documenter, ANALYSER --, "
                "dont NeoMundi n en couvre que deux.",
                "⚠ Qu un role cite dans le prefixe soit le SUJET. « The "
                "Commission shall assess whether providers comply... » cite deux "
                "classes et sort en `plusieurs_classes` : la phrase est signalee, "
                "pas resolue.",
                "⚠ Que les permissions (`may`) et les prohibitions exprimees "
                "autrement que par `shall` soient vues. Elles ne le sont pas.",
                "⚠ Que les ANNEXES soient analysees. Elles ne le sont pas dans ce "
                "lot, et l annexe IV porte pourtant des elements documentaires "
                "attendus.",
            ],
        },
        "decomptes": {
            "articles_de_l_inventaire": len(lignes),
            "articles_analyses_mecaniquement": len(analysees),
            "articles_NON_analyses_mecaniquement": len(lignes) - len(analysees),
            "marqueurs_bruts": total_brut,
            "phrases_normatives": total,
            "phrases_par_classe": dict(sorted(par_classe.items())),
            "articles_portant_au_moins_une_obligation_d_operateur": len(
                avec_operateur
            ),
            "articles_portant_au_moins_une_phrase_a_plusieurs_classes": len(
                avec_plusieurs
            ),
        },
        "articles": lignes,
    }


def main(argv: list[str] | None = None) -> int:
    analyseur = argparse.ArgumentParser(description="Analyser les dispositions")
    analyseur.add_argument("--corpus", type=Path, required=True)
    analyseur.add_argument("--verifier", action="store_true")
    arguments = analyseur.parse_args(argv)

    resultat = analyser(arguments.corpus)
    cible = arguments.corpus / "dispositions.json"
    attendus = (
        json.dumps(resultat, ensure_ascii=False, indent=2, sort_keys=False) + "\n"
    ).encode("utf-8")

    if arguments.verifier:
        if not cible.is_file():
            print(f"[ABSENT] {cible}")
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

    cible.write_bytes(attendus)
    print(f"[ECRIT] {cible} -- {len(attendus)} octets")
    for cle, valeur in resultat["decomptes"].items():
        print(f"  {cle:56} {valeur}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
