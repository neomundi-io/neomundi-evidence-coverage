"""C06 — importer une grille chronometree remplie, SANS changer l architecture.

## 🔴 Ce que cet import prouve avant que la donnee existe

Le modele attend des mesures. Ce script montre que le **chemin** fonctionne :
une grille remplie entre, les durees basculent de `estime` a `mesure`, duree
par duree, et aucun artefact n est restructure.

🟢 **Il est donc testable aujourd hui**, sur une grille synthetique -- et le
test dit explicitement que ses durees ne sont PAS des mesures.

⚠ Eprouver un chemin d import APRES avoir recu les donnees, c est decouvrir ses
defauts quand la donnee est rare et chere. Avant, c est gratuit.

## Ce que l import REFUSE

| refus | pourquoi |
|---|---|
| une duree **vide** | une case vide est une information : elle reste `estime` |
| `equivalence_tenue` a **non** | l ecart de temps ne mesure alors PAS un gain |
| un **bras** inconnu | le domaine est ferme |
| une **tache** inconnue du catalogue | elle ne se rattacherait a rien |
| moins de **trois** seances pour une duree | une mesure sans etendue n est qu une observation |
| un **nom de personne** en clair | la grille porte des durees, pas des identites |
| une colonne **inconnue** | une colonne ajoutee a la main porte souvent du contenu |
| un **ordre de bras** hors domaine | `manuel_d_abord`, `assiste_d_abord`, `contrebalance` |
| une **equivalence contredite** par les decomptes | `elements_produits < elements_attendus` dementait le `oui` |
| une **tache hors du perimetre** de la campagne | la campagne declare ce qu elle mesure |

## 🔴 Le plafond d etat, et pourquoi il manquait

Une campagne declare sa **nature**, et la nature **plafonne** l etat :
`simule` pour une `synthetique`, `mesure` pour une campagne de `terrain`.

⚠ **Mesure le 2026-12-02, sur cette grille meme** : sans ce plafond, l import
tamponnait `mesure` sur des durees INVENTEES des que trois seances etaient
atteintes. Le decompte de seances mesure l **etendue** ; il ne dit rien de la
PROVENANCE des nombres.

🔴 **Et il ne touche JAMAIS au catalogue.** Il produit un artefact de mesures ;
basculer une duree du catalogue de `estime` a `mesure` reste une **decision
humaine**, parce que c est une affirmation sur la realite. 🟢 Depuis `E6`, cette
decision est **outillee** par `scripts/integrer_mesures_au_catalogue.py`, qui
propose et n applique qu avec `--appliquer`.

## 🟢 Ce que le lot `E6` a ajoute ici

**Une enveloppe.** Une grille arrivait avec un `--source` en texte libre : rien
ne disait sur quel **perimetre**, dans quelles **conditions**, par des
participants de quelle **competence**. L import exige desormais une
**campagne declaree** (`--campagne`), et refuse une grille qui porte une tache
hors de son perimetre.

**Une empreinte.** L artefact de mesures porte le `sha256` de la grille **et**
celui de la declaration de campagne. Sans elles, un resultat n est pas rejouable.

**Et trois colonnes enfin LUES.** `ordre_des_bras`, `elements_attendus` et
`elements_produits` etaient exigees par le domaine ferme, puis **jamais
relues** :

| colonne | ce qu elle vaut | ce qu elle ne faisait pas |
|---|---|---|
| `ordre_des_bras` | la seule defense contre l effet d apprentissage | 🔴 acceptee, jamais controlee |
| `elements_attendus` / `elements_produits` | de quoi **controler** l equivalence | 🔴 acceptees, jamais comparees |

🔴 **Une colonne exigee puis ignoree est pire qu une colonne absente** : elle
fait croire a l operateur que l information sert. `equivalence_tenue` restait un
`oui` auto-declare, alors que les deux decomptes le contredisent parfois.

## ⚠ Ce que l import ne peut pas verifier

Qu une duree saisie a bien ete chronometree. Un operateur qui remplirait la
grille de memoire produirait des `mesure` fausses, et aucun controle mecanique
ne les distinguerait. 🔴 C est la limite propre a toute donnee declarative, et
le protocole la nomme : « une case vide est une information ; une case remplie
de memoire est une FAUSSE MESURE ».
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import statistics
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]

RACINE = Path(__file__).resolve().parents[1]
TACHES = RACINE / "economie" / "taches" / "2026-12-01"
SORTIE = RACINE / "experimentation" / "c06" / "2026-12-01" / "mesures-humaines.json"

#: 🔴 Les ordres de bras, lus du module de campagne plutot que redeclares.
#: ⚠ Deux domaines fermes du meme nom divergeraient — et le jour ou ils
#: divergent, l un des deux a raison et personne ne sait lequel.
from neomundi_coverage.campagne import (  # noqa: E402
    ORDRES_DES_BRAS,
    ORDRES_QUI_CONTREBALANCENT,
)
from neomundi_coverage.campagne import charger as charger_campagne  # noqa: E402
from neomundi_coverage.economie import ETATS  # noqa: E402

#: Les colonnes attendues. 🔴 Domaine FERME : une colonne inconnue est
#: refusee, parce qu une colonne ajoutee a la main porte souvent du contenu.
COLONNES: tuple[str, ...] = (
    "date",
    "operateur",
    "exigence",
    "tache",
    "bras",
    "unite",
    "exigences_du_perimetre",
    "humain_actif_min",
    "ecoule_min",
    "machine_s",
    "equivalence_tenue",
    "elements_attendus",
    "elements_produits",
    "ordre_des_bras",
    "incident",
    "remarque",
)

BRAS: tuple[str, ...] = ("manuel", "assiste")

#: 🔴 Le minimum de seances pour qu une duree se declare `mesure`.
#: ⚠ Une mesure sans etendue n est qu une observation -- c est la meme regle
#: que le chargeur du protocole applique aux repetitions machine.
SEANCES_MINIMALES = 3

#: ⚠ Un identifiant d operateur, pas un nom. Un prenom suivi d un nom de
#: famille est refuse : la grille peut circuler, une identite non.
LONGUEUR_OPERATEUR_MAX = 24


class ImportRefuse(Exception):
    """La grille ne se tient pas, ou elle porte ce qu elle ne doit pas porter."""


def _exiger(condition: bool, message: str) -> None:
    if not condition:
        raise ImportRefuse(message)


def lire(chemin: Path) -> list[dict[str, str]]:
    """Lire la grille, en tolerant l entete de consignes qui la precede."""
    _exiger(chemin.is_file(), f"grille absente : {chemin}")
    octets = chemin.read_bytes()
    # ⚠ Une feuille exportee par Google Sheets porte souvent un BOM.
    texte = octets.decode("utf-8-sig")
    # Le separateur : la grille deposee emploie la virgule, mais une feuille
    # re-exportee peut employer le point-virgule. 🔴 On le DETECTE, on ne le
    # suppose pas -- un separateur suppose coupe la prose au mauvais endroit.
    premiere = next(
        (x for x in texte.splitlines() if x.startswith("date")), ""
    )
    _exiger(
        bool(premiere),
        f"{chemin.name} : aucune ligne d entete commencant par `date`. "
        "⚠ La grille porte des lignes de consigne avant l entete, et l import "
        "les saute -- mais il lui faut l entete pour savoir ou commencer.",
    )
    separateur = ";" if premiere.count(";") > premiere.count(",") else ","
    depart = texte.index(premiere)
    lecteur = csv.DictReader(texte[depart:].splitlines(), delimiter=separateur)
    colonnes = tuple(x.strip() for x in (lecteur.fieldnames or []))
    inconnues = [x for x in colonnes if x and x not in COLONNES]
    _exiger(
        not inconnues,
        f"{chemin.name} : colonnes inconnues {inconnues}. 🔴 Le domaine est "
        "ferme : une colonne ajoutee a la main porte souvent du contenu, et un "
        "artefact de mesure doit pouvoir circuler.",
    )
    manquantes = [x for x in COLONNES if x not in colonnes]
    _exiger(
        not manquantes,
        f"{chemin.name} : colonnes manquantes {manquantes}",
    )
    return [dict(x) for x in lecteur]


def _duree(valeur: str) -> float | None:
    """Une duree en minutes, ou `None` si la case est VIDE.

    🔴 Une case vide est une INFORMATION : la duree reste `estime`. Elle ne
    vaut jamais zero.
    """
    brut = (valeur or "").strip().replace(",", ".")
    if not brut:
        return None
    try:
        nombre = float(brut)
    except ValueError as erreur:
        msg = f"duree illisible : {valeur!r}"
        raise ImportRefuse(msg) from erreur
    _exiger(nombre >= 0, f"duree negative : {valeur!r}")
    return nombre


def _entier(valeur: str) -> int | None:
    """Un decompte d elements, ou `None` — jamais zero par defaut.

    ⚠ Zero par defaut serait la pire valeur : il ferait croire qu aucun
    element n etait attendu, et le controle d equivalence passerait toujours.
    """
    brut = (valeur or "").strip()
    if not brut:
        return None
    try:
        nombre = int(brut)
    except ValueError as erreur:
        raise ImportRefuse(
            f"decompte d elements {brut!r} illisible : un entier est attendu."
        ) from erreur
    _exiger(
        nombre >= 0,
        f"decompte d elements negatif ({nombre}).",
    )
    return nombre


def importer(grille: Path, source: str, campagne: Any) -> dict[str, Any]:
    """Transformer une grille remplie en artefact de mesures humaines.

    🔴 `campagne` est l **enveloppe** : elle dit le perimetre, les
    conditions, les competences et les exclusions. Des durees sans elle ne sont
    pas un resultat experimental — ce sont des nombres.
    """
    from neomundi_coverage.economie import charger_catalogue

    catalogue = charger_catalogue(TACHES)
    taches_connues = {t.identifiant: t for t in catalogue.taches}
    verdict, raisons = campagne.recevabilite()
    _exiger(
        verdict != "irrecevable",
        f"campagne {campagne.identifiant!r} : IRRECEVABLE. "
        + " ".join(raisons)
        + " 🔴 Rien n est importe : une campagne dont une condition "
        "indispensable manque n a pas mesure.",
    )
    perimetre = set(campagne.taches)

    lignes = lire(grille)
    _exiger(bool(lignes), f"{grille.name} ne porte aucune ligne de donnee")

    retenues: list[dict[str, Any]] = []
    ecartees: list[dict[str, str]] = []
    for numero, ligne in enumerate(lignes, start=1):
        tache = (ligne.get("tache") or "").strip()
        bras = (ligne.get("bras") or "").strip()
        if not tache and not bras:
            continue  # ligne vide de la feuille
        _exiger(
            tache in taches_connues,
            f"ligne {numero} : tache {tache!r} inconnue du catalogue "
            f"({catalogue.version}). Elle ne se rattacherait a rien.",
        )
        # 🔴 `E6` : la campagne declare ce qu elle mesure. Une tache hors de son
        # perimetre est une seance qui n appartient a aucune campagne — donc
        # sans conditions declarees, donc sans valeur experimentale.
        _exiger(
            tache in perimetre,
            f"ligne {numero} : tache {tache!r} HORS du perimetre declare de la "
            f"campagne {campagne.identifiant!r} ({', '.join(sorted(perimetre))})"
            f". ⚠ Elargir le perimetre est une decision de campagne, pas un "
            f"effet de bord d un import.",
        )
        _exiger(
            bras in BRAS,
            f"ligne {numero} : bras {bras!r} hors du domaine ferme "
            f"({', '.join(BRAS)})",
        )
        operateur = (ligne.get("operateur") or "").strip()
        _exiger(
            len(operateur) <= LONGUEUR_OPERATEUR_MAX,
            f"ligne {numero} : `operateur` fait {len(operateur)} caracteres. "
            "🔴 Un identifiant de ROLE suffit : la grille peut circuler, une "
            "identite non.",
        )
        _exiger(
            " " not in operateur,
            f"ligne {numero} : `operateur` contient une espace ({operateur!r}). "
            "⚠ Un prenom suivi d un nom est une identite ; un identifiant de "
            "role n en est pas une.",
        )

        # 🔴 `E6` : l ordre des bras est enfin LU, et controle contre le
        # domaine ferme. ⚠ Il doit aussi concorder avec celui que la campagne
        # declare : une ligne qui dirait `assiste_d_abord` dans une campagne
        # `contrebalance` ruinerait precisement la neutralisation.
        ordre = (ligne.get("ordre_des_bras") or "").strip()
        _exiger(
            ordre in ORDRES_DES_BRAS,
            f"ligne {numero} : `ordre_des_bras` {ordre!r} hors du domaine "
            f"ferme ({', '.join(ORDRES_DES_BRAS)}). 🔴 C est la seule defense "
            f"contre l effet d apprentissage, et elle etait acceptee sans "
            f"jamais etre relue avant le lot `E6`.",
        )
        _exiger(
            ordre == campagne.ordre_des_bras
            or campagne.ordre_des_bras in ORDRES_QUI_CONTREBALANCENT,
            f"ligne {numero} : ordre {ordre!r} alors que la campagne declare "
            f"{campagne.ordre_des_bras!r}. ⚠ Hors contrebalancement, les deux "
            f"doivent concorder — sinon le sens du biais n est plus connu.",
        )

        actif = _duree(ligne.get("humain_actif_min", ""))
        ecoule = _duree(ligne.get("ecoule_min", ""))
        equivalence = (ligne.get("equivalence_tenue") or "").strip().lower()
        attendus = _entier(ligne.get("elements_attendus", ""))
        produits = _entier(ligne.get("elements_produits", ""))

        if actif is None:
            ecartees.append(
                {
                    "ligne": str(numero),
                    "tache": tache,
                    "bras": bras,
                    "raison": (
                        "`humain_actif_min` est vide. 🔴 Une case vide est une "
                        "information : la duree reste `estime`."
                    ),
                }
            )
            continue
        if equivalence not in ("oui", "o", "yes", "true", "1"):
            ecartees.append(
                {
                    "ligne": str(numero),
                    "tache": tache,
                    "bras": bras,
                    "raison": (
                        f"`equivalence_tenue` vaut {equivalence!r}. 🔴 Si les "
                        "deux bras n ont pas produit l equivalent, l ecart de "
                        "temps ne mesure PAS un gain."
                    ),
                }
            )
            continue
        # 🔴 `E6` : l equivalence est CONTROLEE, plus seulement crue. Les deux
        # decomptes existaient dans la grille et n etaient jamais compares — un
        # `oui` auto-declare pesait donc autant qu une verification.
        if attendus is not None and produits is not None and produits < attendus:
            ecartees.append(
                {
                    "ligne": str(numero),
                    "tache": tache,
                    "bras": bras,
                    "raison": (
                        f"`equivalence_tenue` dit `oui`, et les decomptes la "
                        f"DEMENTENT : {produits} element(s) produit(s) sur "
                        f"{attendus} attendu(s). 🔴 Un livrable incomplet "
                        f"rend l ecart de temps incomparable."
                    ),
                }
            )
            continue
        if ecoule is not None:
            _exiger(
                ecoule >= actif,
                f"ligne {numero} : ecoule ({ecoule}) < actif ({actif}). 🔴 Le "
                "temps ECOULE majore le temps ACTIF par definition : l ecart "
                "est l attente.",
            )

        retenues.append(
            {
                "tache": tache,
                "bras": bras,
                "exigence": (ligne.get("exigence") or "").strip(),
                "operateur": operateur,
                "humain_actif_min": actif,
                "ecoule_min": ecoule,
                "machine_s": _duree(ligne.get("machine_s", "")),
                "incident": bool((ligne.get("incident") or "").strip()),
                "ordre_des_bras": ordre,
                "elements_attendus": attendus,
                "elements_produits": produits,
            }
        )

    # Regrouper par (tache, bras) et ne declarer `mesure` qu avec assez de
    # seances. 🔴 Une mesure sans etendue n est qu une observation.
    groupes: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for ligne in retenues:
        groupes[(str(ligne["tache"]), str(ligne["bras"]))].append(ligne)

    # 🔴 Le plafond de la campagne, applique a CHAQUE etat produit. Le
    # decompte de seances mesure l ETENDUE ; la nature de la campagne dit la
    # PROVENANCE des nombres, et c est elle qui plafonne.
    plafond = campagne.plafond_d_etat()
    rang_du_plafond = ETATS.index(plafond)

    mesures: list[dict[str, Any]] = []
    insuffisantes: list[dict[str, Any]] = []
    plafonnees: list[dict[str, Any]] = []
    for (tache, bras), entrees in sorted(groupes.items()):
        valeurs = [float(x["humain_actif_min"]) for x in entrees]
        # 🔴 Deux conditions, et elles repondent a deux questions distinctes :
        # l ETENDUE (assez de repetitions ?) et la PROVENANCE (des nombres
        # reels ?). Le minimum des deux, jamais l une a la place de l autre.
        selon_l_etendue = (
            "mesure" if len(valeurs) >= SEANCES_MINIMALES else "declare"
        )
        etat = ETATS[min(ETATS.index(selon_l_etendue), rang_du_plafond)]
        if etat != selon_l_etendue:
            plafonnees.append(
                {
                    "tache": tache,
                    "bras": bras,
                    "etat_selon_l_etendue": selon_l_etendue,
                    "etat_retenu": etat,
                    "raison": campagne.pourquoi_ce_plafond(),
                }
            )
        bloc = {
            "outil": f"{tache}::{bras}",
            "tache_assistee": tache,
            "bras": bras,
            "composante": "humain_actif",
            "repetitions": len(valeurs),
            "mediane_s": round(statistics.median(valeurs) * 60, 3),
            "min_s": round(min(valeurs) * 60, 3),
            "max_s": round(max(valeurs) * 60, 3),
            "code_de_retour": 0,
            "code_stable": True,
            "etat": etat,
            "ce_qu_il_fait": f"temps humain actif chronometre, bras {bras}",
            "ce_qu_il_ne_fait_pas": (
                "il ne dit pas si la duree a REELLEMENT ete chronometree -- "
                "une grille remplie de memoire produit la meme forme"
            ),
        }
        if len(valeurs) < SEANCES_MINIMALES:
            insuffisantes.append(
                {
                    "tache": tache,
                    "bras": bras,
                    "seances": len(valeurs),
                    "raison": (
                        f"{len(valeurs)} seance(s) sur {SEANCES_MINIMALES} "
                        "requises. 🔴 Declaree `declare` et non `mesure` : une "
                        "mesure sans etendue n est qu une observation."
                    ),
                }
            )
        mesures.append(bloc)

    _exiger(
        bool(mesures),
        f"{grille.name} : aucune ligne retenue. {len(ecartees)} ecartee(s) -- "
        "et chacune dit pourquoi.",
    )

    verdict, raisons = campagne.recevabilite()
    return {
        "document": "mesures-humaines-c06",
        # 🔴 `2` : le document porte desormais une CAMPAGNE et des
        # empreintes. Un schema qui change de contenu change de version.
        "schema_version": 2,
        "protocole_version": "2026-12-01",
        "terrain": source,
        # 🟢 `E6` : l enveloppe, et l integrite de ce qui l a produite.
        "campagne": campagne.pour_restitution(),
        "recevabilite_de_la_campagne": verdict,
        "provenance": {
            "grille": grille.name,
            "grille_sha256": hashlib.sha256(grille.read_bytes()).hexdigest(),
            "campagne_fichier": campagne.provenance.get("fichier"),
            "campagne_sha256": campagne.provenance.get("sha256"),
            "catalogue_version": catalogue.version,
            "ce_que_cette_provenance_N_ETABLIT_PAS": (
                "🔴 Que les durees aient ete chronometrees. Elle etablit que "
                "CES octets-la ont produit CE resultat-la — la reproductibilite, "
                "pas la veracite."
            ),
        },
        "ce_que_ce_fichier_est": (
            "Le temps HUMAIN ACTIF chronometre, par tache et par bras, importe "
            "d une grille de collecte remplie."
        ),
        "ce_que_ce_fichier_N_EST_PAS": [
            "🔴 Ce n est PAS le catalogue des taches. Basculer une duree du "
            "catalogue de `estime` a `mesure` reste une OPERATION HUMAINE : "
            "c est une affirmation sur la realite, pas un effet de bord d un "
            "import.",
            "⚠ Ce n est pas une preuve que les durees ont ete chronometrees. "
            "Une grille remplie de memoire produit exactement la meme forme, "
            "et aucun controle mecanique ne les distingue.",
        ],
        "decomptes": {
            "lignes_lues": len(lignes),
            "lignes_retenues": len(retenues),
            "lignes_ecartees": len(ecartees),
            "couples_tache_bras": len(mesures),
            "couples_insuffisants": len(insuffisantes),
            "seances_minimales": SEANCES_MINIMALES,
        },
        "mesures": mesures,
        "lignes_ecartees": ecartees,
        "couples_insuffisants": insuffisantes,
        # 🔴 Les couples dont l etat a ete RABAISSE par la nature de la
        # campagne, avec la raison. ⚠ Un plafonnement invisible se lirait comme
        # une faiblesse des donnees, alors que c est une propriete de la
        # campagne.
        "couples_plafonnes_par_la_nature": plafonnees,
        "reste_a_mesurer": [
            {
                "duree": "reference",
                "bras": "manuel",
                "composante": "ecoule",
                "pourquoi": (
                    "le delai de bout en bout de la production manuelle, "
                    "attentes comprises -- il ne coute rien et il decale une "
                    "date."
                ),
            }
        ],
        "limites": [
            f"🔴 {len(ecartees)} ligne(s) ecartee(s), chacune avec sa raison. "
            "Une case vide reste `estime` : elle ne vaut jamais zero.",
            "🔴 L import ne touche JAMAIS au catalogue des taches. La bascule "
            "est outillee par `integrer_mesures_au_catalogue.py`, et reste une "
            "DECISION humaine : c est une affirmation sur la realite.",
            "⚠ Un couple tache x bras sous le minimum de seances sort "
            "`declare`, pas `mesure`.",
            f"🔴 Plafond d etat de cette campagne : `{plafond}`. "
            + campagne.pourquoi_ce_plafond(),
        ]
        + (
            [
                f"🔴 {len(plafonnees)} couple(s) RABAISSE(S) par la nature de "
                f"la campagne : l etendue en autorisait davantage, la "
                f"provenance des nombres non."
            ]
            if plafonnees
            else []
        )
        + (
            [
                f"⚠ Campagne DEGRADEE, et son affaiblissement voyage avec ses "
                f"resultats : {' '.join(raisons)}"
            ]
            if verdict == "degradee"
            else []
        ),
    }


def main() -> int:
    analyseur = argparse.ArgumentParser(description=__doc__)
    analyseur.add_argument("--grille", type=Path, required=True)
    analyseur.add_argument(
        "--campagne",
        type=Path,
        required=True,
        help=(
            "la declaration de campagne. 🔴 OBLIGATOIRE depuis `E6` : des "
            "durees sans perimetre, conditions ni competences declarees ne "
            "sont pas un resultat experimental."
        ),
    )
    analyseur.add_argument(
        "--source",
        default="grille de collecte remplie",
        help="Le terrain d ou vient la grille. ⚠ Jamais un nom de personne.",
    )
    analyseur.add_argument("--ecrire", action="store_true")
    arguments = analyseur.parse_args()

    campagne = charger_campagne(arguments.campagne)
    verdict, raisons = campagne.recevabilite()
    print(f"  campagne {campagne.identifiant} -- {verdict.upper()}")
    for raison in raisons:
        print(f"    {raison}")

    document = importer(arguments.grille, arguments.source, campagne)
    decomptes = document["decomptes"]
    for cle, valeur in decomptes.items():  # type: ignore[union-attr]
        print(f"  {cle:26} {valeur}")
    for bloc in document["mesures"]:  # type: ignore[union-attr]
        print(
            f"    {bloc['outil']:44} {bloc['repetitions']} seance(s) "
            f"mediane {bloc['mediane_s'] / 60:.1f} min  [{bloc['etat']}]"
        )
    if document["lignes_ecartees"]:  # type: ignore[index]
        print("\n  lignes ECARTEES :")
        for x in document["lignes_ecartees"][:5]:  # type: ignore[index]
            print(f"    ligne {x['ligne']} {x['tache']}/{x['bras']} : {x['raison'][:88]}")

    if not arguments.ecrire:
        print("\n⚠ Rien n a ete ecrit. Relancer avec --ecrire pour archiver.")
        return 0
    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    SORTIE.write_text(
        json.dumps(document, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(f"\necrit : {SORTIE.relative_to(RACINE)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
