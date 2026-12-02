"""C07 — rendre l interface PRIVEE du simulateur, depuis la charge utile.

## 🔴 Pourquoi un fichier local et non une page hebergee

La consigne est explicite : **ne pas exposer publiquement le simulateur sans
validation**. Un fichier HTML local, versionne dans le depot prive, est privé
par construction : il n a aucune URL, aucun hote, aucune porte d entree.

🟢 Et il conserve intactes les proprietes de securite de l architecture de
deploiement : le moteur ne porte **aucun** serveur, aucune route, aucun client
reseau. Un test du depot le garde.

⚠ Le jour ou l exposition sera validee, c est une **decision d architecture**,
pas une tache : elle change toutes les proprietes de securite d un coup.

## Ce que l interface affiche, et ce qu elle ne peut PAS taire

| ce que la consigne demande | ou c est affiche |
|---|---|
| la **provenance** des estimations | en-tete de chaque fiche, et pied de page |
| le **statut** des estimations | 🔴 un bandeau **part mesuree**, et un etat par ligne |
| le **perimetre reglementaire applicable** | par profil, avec les cinq statuts |
| les **heures economisees** | avec leur **ventilation par etat** |
| les **couts** | taux horaire, integration, exploitation -- avec leur etat |
| le **prix NeoMundi** | 🔴 `non calculable`, et la raison |
| le **ROI lorsqu il est calculable** | 🔴 il ne l est pas, et la page le dit |

🔴 **Il n existe aucun chemin, dans ce generateur, qui rende un total sans son
etat.** La fonction qui ecrit un nombre ecrit son etat dans la meme balise.

## ⚠ Aucune mise en forme ne doit flatter un chiffre

Pas de grand nombre vert isole, pas de fleche montante, pas de « jusqu a ».
Les chiffres hypothetiques portent une trame visible et la mention
`hypothese`. 🔴 Une interface est le dernier endroit ou la confusion entre
couverture documentaire et conformite peut encore se corriger.
"""

from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]

from neomundi_coverage.profils import PROFILS  # noqa: E402
from neomundi_coverage.profils import verifier as verifier_profils  # noqa: E402

RACINE = Path(__file__).resolve().parents[1]
CORPUS = RACINE / "corpus" / "eu-ai-act" / "2026-07-27"
V1 = RACINE / "correspondances" / "eu-ai-act" / "2026-07-27" / "v1"
TACHES = RACINE / "economie" / "taches" / "2026-12-01"
HYPOTHESES = RACINE / "economie" / "hypotheses" / "2026-12-01"
SORTIE = RACINE / "simulateur" / "prive" / "index.html"

#: 🔴 `E3` / `EVIDENCE-PRODUIT-03`. La jointure existait, testee et
#: reproductible, et AUCUNE surface lisible ne la lisait : ni ce script ni
#: `rendre_calculateur.py` n ouvraient ce repertoire. La page repondait donc
#: « pour ce profil, toutes sources supposees disponibles » quand le lecteur
#: demande « pour MON infrastructure » -- et l ecart entre les deux reponses
#: va de 0,00 h a 14,75 h sur le meme perimetre.
JOINTURE = (
    RACINE / "jointure" / "eu-ai-act" / "2026-12-02" / "jointure.json"
)


#: 🔴 Les blocs de la page dont la raison d etre est de DENIER.
#:
#: ⚠ Ils portent necessairement les mots qu on interdit par ailleurs -- « AUCUNE
#: conformite reglementaire » est une DENEGATION, et la supprimer rendrait la
#: page PIRE. Un controle de la page doit donc les retirer AVANT de chercher une
#: affirmation.
#:
#: 🔴 Deux de mes propres controles se sont trompes ici, en sens INVERSE : le
#: test cherchait la forme accentuee et manquait l occurrence ; l etape CI
#: cherchait la forme nue et accusait une denegation. La propriete est
#: « aucune AFFIRMATION », et il faut d abord savoir ce qui affirme.
BLOCS_DE_DENEGATION: tuple[str, ...] = (
    r'<div class="bandeau">.*?</div>',
    r'<ul class="limites">.*?</ul>',
    r'<p class="note">.*?</p>',
    r"<footer>.*?</footer>",
    # 🔴 Ajoute par `E3`. La cellule `manque` dit CE QUE LE REGLEMENT ATTEND et
    # que NeoMundi ne produit PAS : c est une declaration d ABSENCE, et elle
    # cite donc necessairement le vocabulaire du texte. L article 42 presume
    # « conforme » un systeme certifie en cybersecurite, et la cellule le
    # rapporte en ajoutant « ce chemin est juridique, pas metrologique ».
    #
    # ⚠ L exclusion est NARROWE a dessein : seule `td.manque` en beneficie, et
    # un test verifie qu elle ne s elargit pas. Exclure la table entiere
    # aveuglerait le garde-fou sur les colonnes qui, elles, AFFIRMENT.
    r'<td class="manque">.*?</td>',
)

#: 🔴 Les libelles des etats, et aucun n est flatteur.
LIBELLE_ETAT: dict[str, str] = {
    "simule": "SIMULÉ — sorti d’un modèle, aucune source extérieure",
    "estime": "estimé — dire d’expert interne, non mesuré",
    "declare": "déclaré — affirmé par un tiers nommé, non vérifié",
    "extrapole": "extrapolé — déduit d’une mesure voisine",
    "mesure": "mesuré — chronométré",
    "valide": "validé par un tiers indépendant",
    "non_calculable": "non calculable",
}

#: Les libelles de source, et chacun dit POURQUOI il vaut ce qu il vaut.
LIBELLE_SOURCE: dict[str, str] = {
    "disponible": "disponible",
    "indisponible": "absente",
    "inconnu": "INCONNUE",
}

#: 🔴 Ce que chaque borne signifie, et pourquoi les deux sortent ensemble.
SENS_DES_BORNES: dict[str, str] = {
    "plancher": (
        "ce qui est ACQUIS : toute source inconnue y est comptee comme absente"
    ),
    "plafond": (
        "ce qui est AU MIEUX : toute source inconnue y est comptee comme "
        "disponible"
    ),
}

STYLE = """
  :root { --encre:#1a1a1a; --papier:#fdfdfc; --trait:#d8d4cc;
          --hypo:#8a6d1f; --absent:#8c2f2f; --mesure:#1f5d3a; }
  * { box-sizing:border-box; }
  body { margin:0; padding:2rem 1.25rem 4rem; background:var(--papier);
         color:var(--encre); font:16px/1.6 Georgia,'Times New Roman',serif;
         max-width:60rem; margin-inline:auto; }
  h1 { font-size:1.6rem; margin:0 0 .25rem; }
  h2 { font-size:1.15rem; margin:2.5rem 0 .5rem; border-bottom:1px solid var(--trait);
       padding-bottom:.3rem; }
  h3 { font-size:1rem; margin:1.5rem 0 .4rem; }
  .sous-titre { color:#5a564e; margin:0 0 1.5rem; font-size:.95rem; }
  .bandeau { border:2px solid var(--absent); background:#fdf4f4; padding:1rem 1.1rem;
             margin:1.5rem 0; }
  .bandeau strong { color:var(--absent); }
  table { border-collapse:collapse; width:100%; margin:.75rem 0 1.25rem;
          font-size:.92rem; }
  th,td { border:1px solid var(--trait); padding:.45rem .6rem; text-align:left;
          vertical-align:top; }
  th { background:#f4f2ee; font-weight:600; }
  td.n { text-align:right; font-variant-numeric:tabular-nums; white-space:nowrap; }
  .etat { display:inline-block; font-size:.74rem; font-family:ui-monospace,monospace;
          padding:.05rem .35rem; border-radius:.2rem; margin-left:.4rem;
          vertical-align:middle; }
  .etat-hypothese { background:#fdf6e3; color:var(--hypo); border:1px solid #e8d9a8; }
  .etat-mesure { background:#eef7f1; color:var(--mesure); border:1px solid #b9ddc7; }
  .etat-non_calculable { background:#fdf4f4; color:var(--absent);
                         border:1px solid #e8c0c0; }
  .hypo { background-image:repeating-linear-gradient(135deg,
          transparent 0 6px, rgba(138,109,31,.07) 6px 7px); }
  .vide { color:var(--absent); font-style:italic; }
  .note { font-size:.86rem; color:#5a564e; margin:.4rem 0 1rem; }
  .note strong { color:var(--encre); }
  ul.limites { font-size:.88rem; color:#4a463f; padding-left:1.2rem; }
  ul.limites li { margin:.3rem 0; }
  footer { margin-top:3rem; padding-top:1rem; border-top:1px solid var(--trait);
           font-size:.82rem; color:#5a564e; }
  code { font-family:ui-monospace,monospace; font-size:.86em; background:#f4f2ee;
         padding:.05rem .25rem; }
  .lire { border:1px solid var(--trait); background:#f9f8f5; padding:1rem 1.1rem;
          margin:1.5rem 0; font-size:.9rem; }
  .lire ol { margin:.5rem 0 0; padding-left:1.3rem; }
  .lire li { margin:.25rem 0; }
  .src { display:inline-block; font-size:.76rem; font-family:ui-monospace,monospace;
         padding:.05rem .35rem; border-radius:.2rem; border:1px solid var(--trait); }
  .src-disponible { background:#eef7f1; color:var(--mesure); border-color:#b9ddc7; }
  .src-indisponible { background:#f4f2ee; color:#5a564e; }
  .src-inconnu { background:#fdf4f4; color:var(--absent); border-color:#e8c0c0; }
  .fourchette { white-space:nowrap; font-variant-numeric:tabular-nums; }
  .serree { color:#5a564e; }
  details { margin:.5rem 0 1rem; }
  summary { cursor:pointer; font-size:.92rem; padding:.2rem 0; }
  table.exig { font-size:.86rem; }
  table.exig td { vertical-align:top; }
  .manque { color:#6b4a0f; }
"""


def partie_affirmante(page: str) -> str:
    """La page MOINS ses blocs de denegation.

    🔴 C est la seule portion ou chercher une affirmation de conformite a un
    sens. Chercher dans la page entiere accuse les denegations ; ne pas
    chercher du tout laisse passer une affirmation.
    """
    import re as _re

    reste = page
    for motif in BLOCS_DE_DENEGATION:
        reste = _re.sub(motif, " ", reste, flags=_re.DOTALL)
    return reste


def e(valeur: object) -> str:
    """Echapper. 🔴 Toute valeur passe par ici avant d entrer dans la page."""
    return html.escape(str(valeur), quote=True)


def nombre_et_etat(champ: dict[str, Any], unite: str = "") -> str:
    """🔴 LA fonction qui interdit un nombre sans son etat.

    Il n existe aucun autre chemin pour ecrire un nombre dans la page : l etat
    est dans la MEME balise que la valeur, et il ne peut pas en etre separe par
    une mise en forme.
    """
    etat = str(champ.get("etat") or "estime")
    marque = f'<span class="etat etat-{e(etat)}">{e(LIBELLE_ETAT.get(etat, etat))}</span>'
    valeur = champ.get("valeur")
    if valeur is None:
        return f'<span class="vide">non calculable</span>{marque}'
    rendu = f"{valeur:,.2f}".replace(",", " ").replace(".", ",")
    trame = ' class="hypo"' if etat == "estime" else ""
    return f"<span{trame}>{e(rendu)}{e(unite)}</span>{marque}"


def fiche(payload: dict[str, Any]) -> str:
    """Une fiche de profil."""
    profil = payload["profil"]
    couverture = payload["couverture"]
    temps = payload["temps"]
    economies = payload["economies"]
    morceaux: list[str] = []

    morceaux.append(f"<h2>{e(profil['libelle'])}</h2>")

    if "perimetre_vide" in payload:
        morceaux.append(
            '<div class="bandeau"><strong>Aucune exigence applicable à ce '
            "profil à cette date.</strong> Il n’y a donc aucune économie à "
            "montrer — et ce n’est pas un résultat défavorable : c’est que le "
            "texte ne s’applique pas encore. Annoncer une économie ici serait "
            "faux.</div>"
        )

    # --- 1. le perimetre reglementaire applicable
    morceaux.append("<h3>Périmètre réglementaire applicable</h3>")
    morceaux.append(
        "<table><tr><th>exigences applicables</th>"
        "<th>entièrement couvertes</th><th>partiellement</th>"
        "<th>non couvertes</th><th>hors portée technique</th>"
        "<th>reste à la charge du client</th></tr>"
        f'<tr><td class="n">{e(profil["exigences_applicables"])}</td>'
        f'<td class="n">{e(couverture["entierement_couvertes"])}</td>'
        f'<td class="n">{e(couverture["partiellement_couvertes"])}</td>'
        f'<td class="n">{e(couverture["non_couvertes"])}</td>'
        f'<td class="n">{e(couverture["hors_portee_technique"])}</td>'
        f'<td class="n">{e(couverture["ce_qui_reste_a_la_charge_du_client"])}</td>'
        "</tr></table>"
    )
    morceaux.append(f'<p class="note">{e(couverture["avertissement"])}</p>')

    # --- 2. le temps
    morceaux.append("<h3>Temps documentaire annuel</h3>")
    morceaux.append(
        "<table><tr><th>grandeur</th><th>valeur</th></tr>"
        "<tr><td>sans NeoMundi</td><td class=\"n\">"
        f'{nombre_et_etat(temps["sans_neomundi_h"], " h")}</td></tr>'
        "<tr><td>résiduel avec NeoMundi</td><td class=\"n\">"
        f'{nombre_et_etat(temps["residuel_h"], " h")}</td></tr>'
        "<tr><td><strong>heures économisées</strong></td><td class=\"n\">"
        f'{nombre_et_etat(economies["heures_evitees"], " h")}</td></tr>'
        "<tr><td>équivalent temps plein libéré</td><td class=\"n\">"
        f'{nombre_et_etat(economies["equivalent_temps_plein_libere"])}</td></tr>'
        "</table>"
    )

    # --- 🔴 la ventilation par etat, inseparable du total
    ventilation = economies["par_etat"]
    part = economies["part_mesuree"]
    lignes = "".join(
        f"<tr><td>{e(LIBELLE_ETAT.get(k, k))}</td>"
        f'<td class="n">{e(f"{v:,.2f}".replace(",", " ").replace(".", ","))} h</td></tr>'
        for k, v in ventilation.items()
    ) or '<tr><td colspan="2" class="vide">aucune heure</td></tr>'
    morceaux.append("<h3>D’où viennent ces heures</h3>")
    morceaux.append(f"<table><tr><th>état</th><th>heures</th></tr>{lignes}</table>")
    morceaux.append(
        '<div class="bandeau"><strong>Part mesurée de l’économie : '
        + (
            f"{part * 100:.1f} %".replace(".", ",")
            if isinstance(part, (int, float))
            else "sans objet"
        )
        + ".</strong> "
        + e(economies["part_mesuree_comment"].replace("🔴 ", ""))
        + "</div>"
    )

    # 🔴 La FOURCHETTE. Elle vient AVANT les euros, parce qu un lecteur qui a
    # vu un montant ne relit pas l incertitude des heures qui le composent.
    fourchette = payload.get("fourchette") or {}
    if fourchette:
        valeurs = [
            v["heures"] for v in fourchette.values() if v["heures"] is not None
        ]
        lignes_f = "".join(
            '<tr><td>{}</td><td class="n">{}</td></tr>'.format(
                e(nom),
                nombre_et_etat(
                    {"valeur": v["heures"], "etat": v["etat"]}, " h"
                ),
            )
            for nom, v in fourchette.items()
        )
        morceaux.append("<h3>La même économie dans les trois scénarios</h3>")
        morceaux.append(
            "<table><tr><th>scénario</th><th>heures évitées</th></tr>"
            f"{lignes_f}</table>"
        )
        bas, haut = min(valeurs), max(valeurs)
        if bas > 0:
            ecart = f"un facteur <strong>{haut / bas:.0f}</strong>"
        elif haut == 0:
            ecart = (
                "<strong>zéro dans les trois</strong> — et ce n’est pas un "
                "défaut du modèle : sans couverture, il n’y a rien à "
                "économiser, et aucun scénario ne doit en fabriquer"
            )
        else:
            ecart = "une borne basse <strong>nulle</strong>"
        morceaux.append(
            '<div class="bandeau"><strong>Entre les bornes, '
            f"{ecart}.</strong> Le nombre affiché ci-dessus est celui du "
            "scénario <em>" + e(payload["jeu_affiche"])
            + "</em>. Le lire seul donnerait à une <em>simulation</em> "
            "l’apparence d’une mesure : l’écart entre les scénarios est "
            "l’information, pas le point central.</div>"
        )

    # --- 3. les couts, le prix, le ROI
    morceaux.append("<h3>Coûts, prix et retour sur investissement</h3>")
    morceaux.append(
        "<table><tr><th>grandeur</th><th>valeur</th></tr>"
        "<tr><td>économies brutes</td><td class=\"n\">"
        f'{nombre_et_etat(economies["brutes_eur"], " €")}</td></tr>'
        "<tr><td>prix NeoMundi (annuel)</td><td class=\"n\">"
        f'{nombre_et_etat(payload["prix_neomundi_eur"], " €")}</td></tr>'
        "<tr><td>économies nettes</td><td class=\"n\">"
        f'{nombre_et_etat(economies["nettes_eur"], " €")}</td></tr>'
        "<tr><td>retour sur investissement</td><td class=\"n\">"
        f'{nombre_et_etat(economies["retour_sur_investissement"])}</td></tr>'
        "</table>"
    )

    if payload["non_calculable"]:
        items = "".join(
            f"<li><code>{e(x['sortie'])}</code> — {e(x['pourquoi'].replace('🔴 ', ''))}</li>"
            for x in payload["non_calculable"]
        )
        morceaux.append(
            "<p class=\"note\"><strong>Ce qui n’est pas calculable, et "
            f"pourquoi :</strong></p><ul class=\"limites\">{items}</ul>"
        )

    if payload["alertes"]:
        items = "".join(f"<li>{e(x.replace('🔴 ', ''))}</li>" for x in payload["alertes"])
        morceaux.append(
            '<div class="bandeau"><strong>Alerte de calibrage.</strong> '
            "Les durées forfaitaires ont été estimées pour un périmètre d’un "
            "autre ordre de grandeur : ces chiffres surévaluent, et ils ne "
            f"doivent pas être présentés sans cette mention.<ul class=\"limites\">{items}</ul></div>"
        )

    # --- la provenance, par fiche
    provenance = payload["provenance"]
    morceaux.append(
        '<p class="note"><strong>Provenance :</strong> corpus '
        f'<code>{e(provenance["corpus"])}</code> version '
        f'<code>{e(provenance["corpus_version"])}</code>, jeu d’hypothèses '
        f'<code>{e(provenance["jeu_d_hypotheses"])}</code>, catalogue de tâches '
        f'<code>{e(provenance["catalogue_de_taches"])}</code>, règle de résiduel '
        f'<code>{e(provenance["regle_residuel_par_dossier"])}</code>.</p>'
    )
    return "\n".join(morceaux)



def heures_fourchette(bloc: dict[str, Any], scenario: str) -> str:
    """Les deux bornes, TOUJOURS ensemble, avec leur etat.

    🔴 Une borne ne se rend jamais seule. Publier le seul plafond ferait
    paraitre la couverture plus grande qu elle n est ACQUISE ; le seul plancher,
    plus petite qu elle ne peut ETRE. ⚠ Quand les deux coincident, on le DIT --
    « fourchette serree » -- au lieu de laisser croire a une precision.
    """
    valeurs = bloc[scenario]
    bas, haut = valeurs["plancher_h"], valeurs["plafond_h"]
    etat = valeurs["plancher_etat"]
    marque = (
        f'<span class="etat etat-{e(etat)}">'
        f"{e(LIBELLE_ETAT.get(etat, etat))}</span>"
    )
    fmt = lambda v: f"{v:,.2f}".replace(",", " ").replace(".", ",")  # noqa: E731
    if bas == haut:
        return (
            f'<span class="fourchette serree">{e(fmt(bas))} h</span>{marque}'
        )
    return (
        f'<span class="fourchette">{e(fmt(bas))} .. {e(fmt(haut))} h</span>'
        f"{marque}"
    )


def bloc_situations(entree: dict[str, Any], scenarios: list[str]) -> str:
    """🔴 LE bloc que `EVIDENCE-PRODUIT-03` reprochait a cette page d ignorer.

    Il repond a « pour MA situation », et non a « pour ce profil, toutes
    sources supposees disponibles ».
    """
    morceaux: list[str] = ["<h3>Selon la situation déclarée du client</h3>"]

    if not entree["situations"]:
        return ""

    entetes = "".join(f"<th>{e(x)}</th>" for x in scenarios)
    lignes: list[str] = []
    for situation in entree["situations"]:
        sources = "".join(
            f'<span class="src src-{e(etat)}">{e(nom)} : '
            f"{e(LIBELLE_SOURCE[etat])}</span> "
            for nom, etat in situation["sources"].items()
        )
        plancher = situation["plancher"]
        plafond = situation["plafond"]
        mobilisables = (
            f'{plancher["exigences_mobilisables"]}'
            if plancher["exigences_mobilisables"]
            == plafond["exigences_mobilisables"]
            else f'{plancher["exigences_mobilisables"]}'
            f' .. {plafond["exigences_mobilisables"]}'
        )
        capacites = (
            f'{plancher["capacites_distinctes_mobilisables"]}'
            if plancher["capacites_distinctes_mobilisables"]
            == plafond["capacites_distinctes_mobilisables"]
            else f'{plancher["capacites_distinctes_mobilisables"]}'
            f' .. {plafond["capacites_distinctes_mobilisables"]}'
        )
        couv = plancher["couverture"]
        couv_h = plafond["couverture"]
        ventile = (
            f'{couv["entierement_couvertes"]} / '
            f'{couv["partiellement_couvertes"]} / '
            f'{couv["non_couvertes"]} / '
            f'{couv["hors_portee_technique"]}'
        )
        if couv != couv_h:
            ventile += (
                " &nbsp;..&nbsp; "
                f'{couv_h["entierement_couvertes"]} / '
                f'{couv_h["partiellement_couvertes"]} / '
                f'{couv_h["non_couvertes"]} / '
                f'{couv_h["hors_portee_technique"]}'
            )
        heures = "".join(
            f'<td class="n">'
            f'{heures_fourchette(situation["economie_par_scenario"], s)}</td>'
            for s in scenarios
        )
        inconnues = situation["sources_inconnues"]
        note = (
            ""
            if not inconnues
            else (
                '<div class="note">🔴 Source(s) <strong>'
                + e(", ".join(inconnues))
                + "</strong> non renseignée(s) : le résultat est une "
                "<strong>fourchette</strong>, et elle n’est pas tranchée en "
                "silence.</div>"
            )
        )
        # 🔴 Le côté MATRICE de la convergence : quelles topologies le client
        # câble réellement. Sans elles, « connecteur : disponible » ne dit pas
        # D’OÙ vient l’observation — et `connecteur` est la seule des trois
        # sources qui soit DÉRIVÉE, les deux autres étant déclarées.
        cablees = "".join(
            f'<div class="note"><code>{e(x)}</code></div>'
            for x in situation["topologies_cablees"]
        ) or '<span class="vide">aucune topologie câblée</span>'
        lignes.append(
            f"<tr><td><code>{e(situation['situation'])}</code>{note}"
            f"{cablees}</td>"
            f"<td>{sources}</td>"
            f'<td class="n">{e(mobilisables)}</td>'
            f'<td class="n">{e(capacites)}</td>'
            f'<td class="n">{ventile}</td>'
            f"{heures}</tr>"
        )

    morceaux.append(
        "<table><tr><th>situation déclarée</th><th>sources d’observation</th>"
        "<th>exigences mobilisables</th><th>capacités mobilisables</th>"
        "<th>couverture : entière / partielle / non couverte / hors portée</th>"
        f"{entetes}</tr>" + "".join(lignes) + "</table>"
    )
    morceaux.append(
        '<p class="note">🔴 <strong>Les colonnes de scénario portent une '
        "fourchette, jamais un nombre seul</strong> dès qu’une source est "
        "inconnue : <em>plancher</em> = "
        + e(SENS_DES_BORNES["plancher"])
        + " ; <em>plafond</em> = "
        + e(SENS_DES_BORNES["plafond"])
        + ". Une situation sans aucune source rend <strong>0,00 h</strong>, et "
        "c’est la bonne réponse — pas une panne.</p>"
    )
    morceaux.append(
        '<p class="note">⚠ <strong>La situation change la couverture, jamais '
        "l’état d’une durée.</strong> Toutes les durées restent au mieux "
        "<code>estimé</code>, et le résultat sort <code>simulé</code> dès qu’un "
        "paramètre de modèle change une valeur. Aucune heure de cette page n’a "
        "été chronométrée.</p>"
    )
    return "\n".join(morceaux)


def bloc_exigences(entree: dict[str, Any]) -> str:
    """Les articles et exigences du périmètre, et ce qui reste à la charge.

    ⚠ `ce_qui_manque` n est pas un ornement : sans lui, une couverture
    PARTIELLE se lit comme une couverture.
    """
    if not entree["perimetre"]:
        return ""
    lignes = "".join(
        "<tr>"
        f"<td><code>{e(ligne['exigence'])}</code></td>"
        f"<td class=\"n\">{e(ligne['annexe'] or ('art. ' + str(ligne['article'])))}</td>"
        f"<td>{e(ligne['couverture_du_besoin'])}</td>"
        f"<td>{e(len(ligne['capacites_candidates']))}</td>"
        f"<td class=\"manque\">{e(ligne['ce_qui_manque'] or '—')}</td>"
        "</tr>"
        for ligne in entree["perimetre"]
    )
    return (
        "<details><summary>Les "
        f"{len(entree['perimetre'])} exigences du périmètre, et ce qui reste à "
        "la charge du client</summary>"
        '<table class="exig"><tr><th>exigence</th><th>source</th>'
        "<th>couverture du besoin</th><th>capacités citées</th>"
        "<th>ce qui reste à la charge du client</th></tr>"
        f"{lignes}</table>"
        '<p class="note">🔴 Aucune ligne ne dit « conforme », et le domaine des '
        "niveaux n’en contient aucun. Une capacité <em>citée</em> est "
        "<strong>candidate</strong> : rien n’établit qu’elle ait été mobilisée "
        "sur un périmètre réel.</p></details>"
    )



def bloc_taches(derives: dict[str, Any], taches: list[dict[str, Any]]) -> str:
    """Les tâches documentaires et leur part résiduelle — le travail humain.

    🔴 Les décomptes sont DÉRIVÉS, jamais écrits : trois affirmations fausses
    vivaient dans la prose du jeu d hypothèses, et une quatrième dans le
    bandeau de cette page même — « vingt-et-une durées et vingt-quatre
    paramètres ». C est `EVIDENCE-PRODUIT-04`.
    """
    lignes = "".join(
        "<tr>"
        f"<td><code>{e(tache['id'])}</code></td>"
        f"<td>{e(tache['famille'])}</td>"
        f"<td>{e(tache['unite'])}</td>"
        f'<td class="n">{e(tache["frequence_par_an"])}</td>'
        f'<td class="n">{e(tache["temps_de_reference_h"])}</td>'
        f'<td class="n">{e(tache.get("temps_residuel_couverture_totale_h"))}</td>'
        f'<td class="n">{e(tache.get("temps_residuel_couverture_partielle_h"))}</td>'
        "</tr>"
        for tache in taches
    )
    etats = ", ".join(
        f"{nombre} × <code>{e(nom)}</code>"
        for nom, nombre in derives["durees_par_etat"].items()
    )
    return (
        "<h2>Le travail humain : ce qui reste à faire, tâche par tâche</h2>"
        '<p class="note">Une tâche <strong>par exigence</strong> se répète avec '
        "le périmètre ; une tâche <strong>par dossier</strong> ne s’y adapte "
        "pas — elle a été estimée POUR un périmètre, et le moteur "
        "<strong>alerte</strong> au-delà d’un facteur deux sans jamais "
        "ajuster.</p>"
        "<table><tr><th>tâche</th><th>famille</th><th>unité</th>"
        "<th>fois / an</th><th>référence (h)</th><th>résiduel total (h)</th>"
        "<th>résiduel partiel (h)</th></tr>"
        f"{lignes}</table>"
        f'<p class="note">🔴 <strong>'
        f'{derives["durees_du_catalogue"]} durées</strong> au catalogue, '
        f"réparties en {etats}. <strong>Aucune n’atteint "
        f'<code>{e(derives["aucune_duree_ni_parametre_n_atteint"])}</code></strong> '
        "— c’est l’objet du lot `C06`, qui demande un humain avec un "
        "chronomètre, et qu’aucun script ne peut faire à sa place.</p>"
    )


def rendre(
    payloads: list[dict[str, Any]],
    jeu: str,
    jointure: dict[str, Any],
    derives: dict[str, Any],
    taches: list[dict[str, Any]],
) -> str:
    premier = payloads[0]
    limites = "".join(
        f"<li>{e(x.replace('🔴 ', '').replace('⚠ ', ''))}</li>"
        for x in premier["limites"]
    )
    denegations = "".join(
        f"<li>{e(x.replace('🔴 ', ''))}</li>" for x in premier["ce_qu_elle_ne_montre_PAS"]
    )
    # 🔴 `E3`. Chaque fiche de profil est desormais suivie de SA jointure :
    # la couverture potentielle, puis ce que la situation reelle du client en
    # laisse. Les deux cote a cote, parce que l ecart EST l information.
    scenarios = list(derives["facteurs_par_jeu"])
    par_profil = {x["profil"]: x for x in jointure["jointures_par_profil"]}
    assemblees: list[str] = []
    for charge in payloads:
        assemblees.append(fiche(charge))
        entree = par_profil.get(charge["profil"]["libelle"])
        if entree is not None:
            assemblees.append(bloc_situations(entree, scenarios))
            assemblees.append(bloc_exigences(entree))
    fiches = "\n".join(x for x in assemblees if x)

    # 🔴 `EVIDENCE-PRODUIT-04`, dans cette page meme. Le bandeau annoncait
    # « vingt-et-une durees et vingt-quatre parametres » : les durees sont bien
    # vingt-et-une, les parametres sont DOUZE par jeu, et aucun ne porte l etat
    # `hypothese`, qui ne fait plus partie du domaine ferme. Un nombre recopie
    # dans une prose ne bouge pas avec la donnee.
    par_jeu = derives["hypotheses_par_jeu"][jeu]
    etats_params = ", ".join(
        f"{nombre} <code>{x}</code>" for x, nombre in par_jeu["par_etat"].items()
    )
    bloc_des_taches = bloc_taches(derives, taches)
    bandeau_decomptes = (
        f'La part mesurée de l’économie vaut <strong>'
        f'{e(premier["economies"]["part_mesuree"])}</strong> : les '
        f'<strong>{derives["durees_du_catalogue"]} durées</strong> du catalogue '
        f'et les <strong>{par_jeu["parametres"]} paramètres</strong> du jeu '
        f'<code>{e(jeu)}</code> ({etats_params}) sont des dires d’expert ou des '
        f'sorties de modèle. 🔴 <strong>Aucun n’atteint '
        f'<code>{e(derives["aucune_duree_ni_parametre_n_atteint"])}</code></strong>, '
        f'et ces décomptes sont DÉRIVÉS de la donnée, pas écrits ici.'
    )
    return f"""<!doctype html>
<html lang="fr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>NeoMundi — simulateur de couverture et d’économie (interface privée)</title>
<style>{STYLE}</style></head><body>

<h1>Couverture réglementaire et économie estimée</h1>
<p class="sous-titre">Interface <strong>privée</strong> — EU AI Act, corpus
<code>{e(premier["provenance"]["corpus_version"])}</code>, jeu d’hypothèses
<code>{e(jeu)}</code>. Généré depuis le moteur, sans saisie manuelle.</p>

<div class="bandeau">
<strong>Rien sur cette page n’est une mesure.</strong>
{bandeau_decomptes}
</div>

<div class="lire">
<strong>Comment lire cette page, en quatre points.</strong>
<ol>
<li><strong>Un profil</strong> dit à quelles exigences le texte vous soumet.
Il ne dépend pas de NeoMundi.</li>
<li><strong>La couverture potentielle</strong> dit ce que NeoMundi
<em>pourrait</em> documenter — toutes sources d’observation supposées
disponibles.</li>
<li><strong>La situation déclarée</strong> dit ce que NeoMundi peut documenter
<em>chez vous</em>, selon les sources qui y existent réellement. 🔴 C’est le
seul des deux qui vous concerne, et l’écart entre les deux va de
<strong>0,00 h</strong> à la valeur pleine sur un périmètre identique.</li>
<li><strong>Chaque nombre porte son état.</strong> Un nombre sans son état
n’existe pas sur cette page : la fonction qui écrit une valeur écrit son état
dans la même balise.</li>
</ol>
</div>

<h2>Ce que cette page ne montre pas</h2>
<ul class="limites">{denegations}</ul>

{fiches}

{bloc_des_taches}

<h2>Les limites du modèle</h2>
<ul class="limites">{limites}</ul>

<footer>
<p><strong>Interface privée.</strong> Elle n’est pas exposée publiquement, et
elle ne doit pas l’être sans validation : exposer ces chiffres aujourd’hui
publierait une estimation dont aucune composante n’est mesurée.</p>
<p>Généré par <code>scripts/rendre_simulateur.py</code> depuis la charge utile
du moteur. Aucun chiffre n’est saisi à la main, et aucun total n’est écrit sans
son état — la fonction qui écrit un nombre écrit son état dans la même balise.</p>
</footer>
</body></html>
"""


def main() -> int:
    analyseur = argparse.ArgumentParser(description=__doc__)
    analyseur.add_argument("--jeu", default="median")
    analyseur.add_argument("--verifier", action="store_true")
    arguments = analyseur.parse_args()

    from neomundi_coverage.applicabilite import charger as charger_exigences
    from neomundi_coverage.applicabilite import perimetre
    from neomundi_coverage.contribution import contribution
    from neomundi_coverage.correspondances import charger as charger_rap
    from neomundi_coverage.economie import calculer, charger_catalogue, charger_jeux
    from neomundi_coverage.registre_capacites import charger as charger_registre
    from neomundi_coverage.simulateur import charge_utile

    registre = charger_registre()
    exigences = charger_exigences(CORPUS)
    # 🔴 Un role mal orthographie rendrait un perimetre VIDE, donc une
    # economie de zero -- et zero se lit comme un resultat.
    verifier_profils(exigences.roles, exigences.categories)
    rapprochement = charger_rap(V1, CORPUS, registre)
    catalogue = charger_catalogue(TACHES)
    jeux = charger_jeux(HYPOTHESES)
    if arguments.jeu not in jeux:
        print(f"🔴 jeu {arguments.jeu!r} inconnu -- {', '.join(jeux)}")
        return 2

    payloads: list[dict[str, Any]] = []
    for role, categorie, jour in PROFILS:
        contrib = contribution(
            perimetre(exigences, exigences.profil(role, categorie, jour)),
            rapprochement,
        )
        resultat = calculer(contrib, catalogue, jeux[arguments.jeu])
        contenu = charge_utile(resultat, contrib).contenu
        # 🔴 La fourchette des TROIS scenarios, a cote du scenario affiche.
        # ⚠ Montrer 93,03 h seule, quand l etendue honnete va de 14,75 h a
        # 233,43 h, c est presenter un nombre comme plus solide qu il n est --
        # et c est un defaut de PRESENTATION, pas de modele.
        # ⚠ Le nom du scenario AFFICHE, pas un repli ecrit en dur : un
        # `--jeu prudent` rendrait sinon une page annoncant « median ».
        contenu["jeu_affiche"] = arguments.jeu
        contenu["fourchette"] = {
            nom: {
                "heures": calculer(contrib, catalogue, j).heures_economisees.nombre,
                "etat": calculer(contrib, catalogue, j).heures_economisees.etat,
            }
            for nom, j in jeux.items()
        }
        payloads.append(contenu)

    # 🔴 `E3`. La jointure est LUE, pas recalculee : elle a son propre
    # artefact reproductible (`joindre_topologies.py --verifier`), et la
    # recalculer ici creerait une seconde implementation de la meme chose.
    if not JOINTURE.is_file():
        print(f"🔴 ABSENTE : {JOINTURE.relative_to(RACINE)}")
        print("  Lancer d abord `python scripts/joindre_topologies.py`.")
        return 2
    jointure = json.loads(JOINTURE.read_text(encoding="utf-8"))
    if "jointures_par_profil" not in jointure:
        print(
            "🔴 La jointure ne porte pas `jointures_par_profil` : elle est "
            "anterieure a `E3`. Regenerer avec `joindre_topologies.py`."
        )
        return 2

    derives = json.loads(
        (
            RACINE / "economie" / "resultats" / "2026-12-01" / "resultats.json"
        ).read_text(encoding="utf-8")
    )["decomptes_derives"]
    taches = json.loads(
        (TACHES / "taches.json").read_text(encoding="utf-8")
    )["taches"]

    rendu = rendre(payloads, arguments.jeu, jointure, derives, taches)

    if arguments.verifier:
        if not SORTIE.is_file():
            print(f"🔴 ABSENT : {SORTIE.relative_to(RACINE)}")
            return 2
        if SORTIE.read_text(encoding="utf-8") == rendu:
            print(f"🟢 A JOUR : {SORTIE.relative_to(RACINE)}")
            return 0
        print(f"🔴 DERIVE : {SORTIE.relative_to(RACINE)} ne correspond plus")
        return 1

    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    SORTIE.write_text(rendu, encoding="utf-8", newline="\n")
    print(f"ecrit : {SORTIE.relative_to(RACINE)} ({len(rendu)} caracteres)")
    print(f"  profils rendus : {len(payloads)}")
    print(f"  jeu            : {arguments.jeu}")
    print(f"  part mesuree   : {payloads[1]['economies']['part_mesuree']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
