#!/usr/bin/env python3
"""Confronte ce qu une surface DECLARE a ce qu elle SERT.

🔴 CE QUE CE CONTROLE NE FAIT PAS, et c est deliberé. Il ne recalcule PAS
l empreinte des octets servis. Ce travail existe deja, il est en service, et il
vit du bon cote de la frontiere : `tests/test_demo_publique.py` de
`neomundi-evidence-gateway` exige le suivi git, l egalite d ensembles entre
annonce et present, l absence de liens morts et les denegations obligatoires.
Le refaire ici creerait deux verites sur la meme question.

Ce controle repond aux DEUX questions que personne ne posait, mesurees le
2026-12-04 :

  1. ce qui est servi est-il dans le PERIMETRE declare publiable ?
     -- aucune liste close n existait ; le perimetre vivait dans une
        proposition de diagnostic, et le silence valait autorisation ;

  2. ce qui est servi est-il PERIME ?
     -- zero `schedule` dans les deux travaux du depot public, et un
        manifeste servi date du 2026-11-30 sans qu aucune borne ne dise si
        quatre jours sont acceptables.

🔴 LA DATE NE SE LIT PAS SUR L HORLOGE. `--a-la-date` est OBLIGATOIRE. Un
controle qui appellerait `date.today()` deviendrait rouge a minuit sans qu une
ligne ne change, et son verdict ne serait pas rejouable.

🔴 DEUX CAUSES, DEUX CODES. « perime » sort en 1 et « hors perimetre » en 4.
Les confondre sous un seul palier rendrait un compte juste et une lecture
fausse.

Codes de sortie -- la taxonomie de la maison :
  0  CONFORME          les quatre declarations tiennent
  1  PERIME            la borne de fraicheur declaree est depassee
  2  USAGE / ALTEREE   contrat ou declaration illisible, incomplet, champ inconnu
  3  NON TESTE         la surface n a pas pu etre atteinte -- aucun verdict
  4  HORS PERIMETRE    un objet servi ne figure pas dans la liste publiable

Usage :
  python scripts/verifier_contrat_publication.py \
      --declaration <declaration-de-surface.json> \
      --manifeste   <manifeste-servi.json> \
      --a-la-date   2026-12-04
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

# 🔴 La console Windows en cp1252 fait planter un emoji sur stdout, et c est
# precisement le chemin qui annonce un ecart. Defaut `COV-001` de ce depot.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

RACINE = Path(__file__).resolve().parent.parent
CONTRAT = RACINE / "contrat-publication" / "neomundi.publication-1.contrat.json"

CONFORME, PERIME, USAGE, NON_TESTE, HORS_PERIMETRE = 0, 1, 2, 3, 4

# 🔴 EXACTEMENT ces quatre blocs. Un de moins n est pas une conformite
# partielle, et un de plus est un champ que personne ne verifie.
DECLARATIONS = ("publiable", "format", "provenance", "actualisation")

DEGRES = ("autoportant", "resolvable_publiquement", "resolvable_en_prive")


def _dire(titre: str, *lignes: str) -> None:
    print("[" + titre + "]")
    for ligne in lignes:
        print("    " + ligne)


def _lire(chemin: Path) -> dict | None:
    try:
        return json.loads(chemin.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def _dans_le_perimetre(chemin: str, entrees: list[dict]) -> bool:
    """Un chemin est couvert par une entree EXACTE ou par un prefixe de dossier.

    🔴 Un prefixe doit se terminer par `/`. Sans cette regle, une entree
    `data` couvrirait `database-interne.json`, et le perimetre fuirait par un
    prefixe de nom plutot que par un dossier.
    """
    for e in entrees:
        declare = e.get("chemin", "")
        if not declare:
            continue
        if declare == chemin:
            return True
        if declare.endswith("/") and chemin.startswith(declare):
            return True
    return False


def _controler(contrat: dict, decl: dict, manifeste: dict, a_la_date: date) -> int:
    # ---- bloc FORMAT, et bloc PRESENCE des quatre declarations
    inconnus = sorted(set(decl) - set(DECLARATIONS))
    manquants = [d for d in DECLARATIONS if d not in decl]
    if manquants or inconnus:
        _dire(
            "DECLARATION ALTEREE",
            "attendu EXACTEMENT : " + ", ".join(DECLARATIONS),
            "manquants : " + (", ".join(manquants) or "aucun"),
            "inconnus  : " + (", ".join(inconnus) or "aucun"),
            "🔴 un champ inconnu est un champ que personne ne verifie.",
        )
        return USAGE

    attendu_forme = contrat["les_quatre_declarations_obligatoires"]["format"][
        "contrat_reference"
    ]
    if decl["format"] != attendu_forme:
        _dire(
            "DECLARATION ALTEREE",
            "contrat de forme declare : " + repr(decl["format"]),
            "contrat de forme attendu : " + repr(attendu_forme),
            "🔴 une surface qui declare un contrat de forme inconnu, ou sans",
            "   version, ne dit pas a quoi elle se conforme.",
        )
        return USAGE

    # ---- bloc PROVENANCE
    prov = decl["provenance"]
    if not isinstance(prov, dict) or prov.get("degre") not in DEGRES:
        _dire(
            "DECLARATION ALTEREE",
            "degre de provenance : " + repr(prov.get("degre") if isinstance(prov, dict) else prov),
            "domaine ferme : " + ", ".join(DEGRES),
        )
        return USAGE
    if prov["degre"] == "resolvable_en_prive" and not prov.get("limite_declaree"):
        _dire(
            "DECLARATION ALTEREE",
            "degre `resolvable_en_prive` SANS `limite_declaree`.",
            "🔴 un tiers lirait un identifiant de revision qu il ne peut pas",
            "   resoudre, et rien ne le lui dirait.",
        )
        return USAGE

    # ---- bloc ACTUALISATION. La date est DECLAREE, jamais lue sur l horloge.
    act = decl["actualisation"]
    borne = act.get("fraicheur_max_jours") if isinstance(act, dict) else None
    champ = act.get("declare_le") if isinstance(act, dict) else None
    if not isinstance(borne, int) or borne <= 0 or not champ:
        _dire(
            "DECLARATION ALTEREE",
            "fraicheur_max_jours : " + repr(borne),
            "declare_le          : " + repr(champ),
            "🔴 une surface sans borne de fraicheur ne peut pas etre perimee :",
            "   elle est indefiniment presentable.",
        )
        return USAGE

    brut = manifeste.get(champ)
    try:
        genere_le = date.fromisoformat(str(brut))
    except (TypeError, ValueError):
        _dire(
            "DECLARATION ALTEREE",
            "le manifeste servi ne porte pas de date lisible en `" + str(champ) + "`",
            "valeur lue : " + repr(brut),
        )
        return USAGE

    # ---- bloc PUBLIABLE, confronte aux octets SERVIS
    entrees = decl["publiable"]
    if not isinstance(entrees, list) or not entrees:
        _dire(
            "DECLARATION ALTEREE",
            "la liste `publiable` est vide ou absente.",
            "🔴 un perimetre vide est un REFUS, jamais un accord tacite.",
        )
        return USAGE
    if any(str(e.get("chemin", "")).strip() in ("*", "/", "**") for e in entrees):
        _dire(
            "DECLARATION ALTEREE",
            "une entree `publiable` ouvre tout le perimetre.",
            "🔴 une liste ouverte deplace la decision vers celui qui publie,",
            "   au moment ou il publie.",
        )
        return USAGE

    servis = [str(e.get("file", "")) for e in manifeste.get("files", [])]
    hors = sorted(c for c in servis if not _dans_le_perimetre(c, entrees))
    if hors:
        _dire(
            "HORS PERIMETRE",
            "objets servis hors de la liste `publiable` : " + str(len(hors)),
            *("    " + c for c in hors[:20]),
            "🔴 le silence n est pas une autorisation.",
        )
        return HORS_PERIMETRE

    # ---- la fraicheur, en DERNIER : un objet hors perimetre est plus grave
    # qu un objet perime, et le code rendu doit nommer la cause la plus grave.
    age = (a_la_date - genere_le).days
    if age > borne:
        _dire(
            "PERIME",
            "genere le " + genere_le.isoformat() + ", lu le " + a_la_date.isoformat(),
            "age " + str(age) + " jour(s), borne declaree " + str(borne),
            "⚠ la surface est servie et coherente ; elle est PERIMEE, ce qui",
            "  n est pas la meme chose qu une divergence.",
        )
        return PERIME

    _dire(
        "CONFORME",
        str(len(servis)) + " objet(s) servi(s), tous dans le perimetre declare",
        "forme : " + decl["format"],
        "provenance : " + prov["degre"],
        "age " + str(age) + " jour(s) pour une borne de " + str(borne),
    )
    return CONFORME


def principal(argv: list[str] | None = None) -> int:
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--declaration", required=True, type=Path)
    a.add_argument("--manifeste", required=True, type=Path)
    a.add_argument(
        "--a-la-date",
        required=True,
        help="date de lecture, au format AAAA-MM-JJ. 🔴 OBLIGATOIRE : un "
        "controle qui lirait l horloge deviendrait rouge a minuit.",
    )
    a.add_argument("--contrat", type=Path, default=CONTRAT)
    o = a.parse_args(argv)

    try:
        a_la_date = date.fromisoformat(o.a_la_date)
    except ValueError:
        _dire("USAGE", "--a-la-date n est pas une date ISO : " + repr(o.a_la_date))
        return USAGE

    contrat = _lire(o.contrat)
    if contrat is None or "les_quatre_declarations_obligatoires" not in contrat:
        _dire("USAGE", "contrat illisible ou incomplet : " + str(o.contrat))
        return USAGE

    decl = _lire(o.declaration)
    manifeste = _lire(o.manifeste)
    if decl is None or manifeste is None:
        # 🔴 NON TESTE, pas un echec : une surface injoignable ne rend aucun
        # verdict. Le compter comme un refus ferait croire a un ecart.
        _dire(
            "NON TESTE",
            "declaration lisible : " + ("oui" if decl is not None else "NON"),
            "manifeste lisible   : " + ("oui" if manifeste is not None else "NON"),
            "aucun verdict n est rendu.",
        )
        return NON_TESTE

    return _controler(contrat, decl, manifeste, a_la_date)


if __name__ == "__main__":
    raise SystemExit(principal())
