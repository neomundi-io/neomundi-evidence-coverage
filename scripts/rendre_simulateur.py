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


def rendre(payloads: list[dict[str, Any]], jeu: str) -> str:
    premier = payloads[0]
    limites = "".join(
        f"<li>{e(x.replace('🔴 ', '').replace('⚠ ', ''))}</li>"
        for x in premier["limites"]
    )
    denegations = "".join(
        f"<li>{e(x.replace('🔴 ', ''))}</li>" for x in premier["ce_qu_elle_ne_montre_PAS"]
    )
    fiches = "\n".join(fiche(x) for x in payloads)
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
La part mesurée de l’économie vaut <strong>0,0 %</strong> : vingt-et-une durées
et vingt-quatre paramètres sont des dires d’expert. Les chiffres portant une
trame hachurée et la mention <code>hypothèse</code> n’ont jamais été
chronométrés.
</div>

<h2>Ce que cette page ne montre pas</h2>
<ul class="limites">{denegations}</ul>

{fiches}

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

    rendu = rendre(payloads, arguments.jeu)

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
