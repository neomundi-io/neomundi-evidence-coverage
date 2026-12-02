"""`E4` — la surface PRIVÉE du diagnostic, lisible par un non-spécialiste.

## 🔴 Trois colonnes, et les confondre serait la faute

La mission le demande explicitement, et c'est aussi la seule façon honnête de
présenter ces chiffres :

| colonne | ce qu'elle dit | état |
|---|---|---|
| **potentiel théorique** | ce que NeoMundi *pourrait* documenter pour ce profil, toutes sources supposées disponibles | borne haute du catalogue |
| **situation déclarée** | ce qu'il peut documenter *chez vous*, d'après vos six réponses | `declare` et `derive` |
| **effectivement observé** | ce qui a été *constaté* chez vous | `inspecte` — lot `E5` |

🔴 **Ce que `E5` a changé, et ce qu'il n'a pas changé.** La troisième colonne
n'est plus vide *par construction* — mais elle n'est remplie que là où un
constat existe **et porte sur ce client**. Sur la flotte de qualification,
c'est **une infrastructure sur huit**. Les sept autres la voient toujours
vide, et la raison est écrite à chaque fois : un constat sur un autre sujet,
ou aucun constat du tout.

⚠ Vide ou pleine, elle est **affichée**. La supprimer laisserait croire que la
deuxième colonne est un constat ; la pré-remplir laisserait croire qu'un
constat existe partout.

## Ce que « simple » veut dire ici

Une réponse d'abord, le détail ensuite. Chaque infrastructure ouvre sur **une
phrase** et **trois nombres** ; tout le reste est replié. 🔴 Mais rien n'est
caché : un nombre replié reste un nombre présent, et chacun porte son état.

⚠ Et aucune mise en forme ne flatte : pas de grand nombre vert isolé, pas de
flèche montante, pas de « jusqu'à ». Les fourchettes sortent entières.
"""

from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path
from typing import Any

# 🔴 Sans cette ligne, `--verifier` sortait **1 sur une page CONFORME** : la
# console Windows est en `cp1252`, et le 🟢 du message de succès levait un
# `UnicodeEncodeError` APRÈS la comparaison. Un code 1 se lit « la page a
# dérivé » — ici il ne disait rien de la page. ⚠ Les tests ne l avaient pas vu :
# `pytest` capture en UTF-8, donc l appel en procédure réussissait là où la
# ligne de commande échouait. Le reste du dépôt porte déjà cette ligne.
sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]

RACINE = Path(__file__).resolve().parents[1]
SOURCE = RACINE / "diagnostic" / "resultats" / "2026-12-02" / "diagnostics.json"
SORTIE = RACINE / "simulateur" / "prive" / "diagnostic.html"

#: Les six questions, dans l'ordre où on les pose. ⚠ Six, et le dire : un
#: prospect qui voit la liste sait qu'elle finit.
QUESTIONS: tuple[tuple[str, str], ...] = (
    ("role", "Quel est votre rôle au regard du règlement ?"),
    ("categorie", "De quelle catégorie relève votre système d’IA ?"),
    ("date_d_evaluation", "À quelle date vous situez-vous ?"),
    ("integrations", "Quelles intégrations sont présentes chez vous ?"),
    ("campagne", "Une campagne de mesure est-elle en cours ?"),
    ("dossier", "Un dossier de preuves est-il assemblé ?"),
)

LIBELLE_NIVEAU: dict[str, str] = {
    "declare": "déclaré — vous l’avez dit, et c’est contestable auprès de vous",
    "derive": "dérivé — établi depuis un artefact à empreinte vérifiée",
    # 🟢 `E5` : atteint, et seulement par un témoin nommé.
    "inspecte": "inspecté — constaté sur un artefact, témoin nommé",
    "mesure": "mesuré — INATTEIGNABLE aujourd’hui",
}

#: Le nom lisible d'une source d'observation. ⚠ `connecteur` n'y figure pas :
#: aucun constat ne le surclasse, l'attribution d'une observation à une
#: intégration n'existant pas dans un dossier (0 sur 248, mesuré).
LIBELLE_CHAMP: dict[str, str] = {
    "campagne": "votre campagne de mesure",
    "dossier": "votre dossier de preuves",
}

LIBELLE_SOURCE: dict[str, str] = {
    "disponible": "disponible",
    "indisponible": "absente",
    "inconnu": "INCONNUE",
}

STYLE = """
  :root { --encre:#1a1a1a; --papier:#fdfdfc; --trait:#d8d4cc; --doux:#5a564e;
          --fond:#f6f4f0; --hypo:#8a6d1f; --absent:#8c2f2f; --acquis:#1f5d3a; }
  * { box-sizing:border-box; }
  body { margin:0; padding:2.5rem 1.25rem 5rem; background:var(--papier);
         color:var(--encre); font:17px/1.65 Georgia,'Times New Roman',serif;
         max-width:62rem; margin-inline:auto; }
  h1 { font-size:1.75rem; margin:0 0 .5rem; letter-spacing:-.01em; }
  h2 { font-size:1.2rem; margin:3rem 0 .4rem; border-bottom:1px solid var(--trait);
       padding-bottom:.35rem; }
  h3 { font-size:1rem; margin:1.4rem 0 .4rem; }
  p { margin:0 0 .8rem; }
  .st { color:var(--doux); font-size:.95rem; margin:0 0 1.5rem; }
  .bandeau { border:2px solid var(--absent); background:#fdf4f4;
             padding:1rem 1.1rem; margin:1.4rem 0; }
  .bandeau strong { color:var(--absent); }
  .bandeau.neutre { border-color:var(--trait); background:var(--fond); }
  .bandeau.neutre strong { color:var(--encre); }
  table { border-collapse:collapse; width:100%; margin:.6rem 0 1.1rem;
          font-size:.9rem; }
  th,td { border:1px solid var(--trait); padding:.45rem .6rem; text-align:left;
          vertical-align:top; }
  th { background:var(--fond); font-weight:600; font-size:.82rem; }
  td.n,th.n { text-align:right; font-variant-numeric:tabular-nums;
              white-space:nowrap; }
  .rail { overflow-x:auto; }
  .etat { display:inline-block; font-size:.72rem;
          font-family:ui-monospace,monospace; padding:.05rem .35rem;
          border:1px solid currentColor; margin-left:.3rem; }
  .n-declare { color:var(--hypo); background:#fdf6e3; }
  .n-derive { color:var(--acquis); background:#eef7f1; }
  .n-vide { color:var(--absent); background:#fdf4f4; }
  .src { display:inline-block; font-size:.74rem;
         font-family:ui-monospace,monospace; padding:.05rem .35rem;
         border:1px solid var(--trait); }
  .s-disponible { color:var(--acquis); background:#eef7f1; border-color:#b9ddc7; }
  .s-indisponible { color:var(--doux); background:var(--fond); }
  .s-inconnu { color:var(--absent); background:#fdf4f4; border-color:#e8c0c0; }
  .reponse { border:1px solid var(--trait); padding:1rem 1.15rem;
             margin:1rem 0 1.4rem; background:var(--fond); }
  .reponse .gros { font-size:1.08rem; margin:0 0 .5rem; }
  .trois { display:grid; grid-template-columns:repeat(3,1fr); gap:1px;
           background:var(--trait); border:1px solid var(--trait);
           margin:1rem 0 1.2rem; }
  .trois > div { background:var(--papier); padding:.85rem 1rem; }
  .trois .titre { font-size:.76rem; font-family:ui-monospace,monospace;
                  text-transform:uppercase; letter-spacing:.06em;
                  color:var(--doux); margin:0 0 .4rem; }
  .trois .chiffre { font-size:1.25rem; font-variant-numeric:tabular-nums; }
  .trois .quoi { font-size:.85rem; color:var(--doux); margin:.3rem 0 0; }
  .trois .vide { color:var(--absent); font-style:italic; font-size:.95rem; }
  /* ⚠ Une liste de constats, pas un badge de reussite : meme corps, meme
     couleur que le reste. Un vert isole se lirait comme un argument. */
  .trois .constats { margin:.35rem 0 .5rem; padding-left:1.1rem; font-size:.95rem; }
  .trois .constats li { margin:.15rem 0; }
  .trois .constats code { font-size:.82rem; word-break:break-all; }
  details { margin:.5rem 0; border-top:1px solid var(--trait);
            padding-top:.5rem; }
  summary { cursor:pointer; font-size:.93rem; }
  code { font-family:ui-monospace,monospace; font-size:.86em;
         background:var(--fond); padding:.05rem .25rem; }
  ul { padding-left:1.15rem; margin:.4rem 0 .8rem; }
  li { margin:.3rem 0; }
  .note { font-size:.86rem; color:var(--doux); margin:.35rem 0 .9rem; }
  .note strong { color:var(--encre); }
  footer { margin-top:3.5rem; padding-top:1rem; border-top:1px solid var(--trait);
           font-size:.85rem; color:var(--doux); }
  @media (max-width:46rem) {
    body { padding:1.75rem 1rem 3.5rem; font-size:16px; }
    .trois { grid-template-columns:1fr; }
  }
"""


def e(valeur: object) -> str:
    return html.escape(str(valeur), quote=True)


def _h(valeur: Any) -> str:
    if valeur is None:
        return "non calculable"
    return f"{valeur:,.2f}".replace(",", " ").replace(".", ",")


def _fourchette(scenario: dict[str, Any]) -> str:
    bas = scenario["plancher_heures_evitees"]
    haut = scenario["plafond_heures_evitees"]
    etat = scenario["plancher_heures_evitees_etat"]
    marque = f'<span class="etat n-vide">{e(etat)}</span>'
    if bas == haut:
        return f"{e(_h(bas))} h{marque}"
    return f"{e(_h(bas))} .. {e(_h(haut))} h{marque}"


def _reponses(declaration: dict[str, Any]) -> str:
    lignes = []
    for cle, question in QUESTIONS:
        champ = declaration["champs"][cle]
        valeur = champ["valeur"]
        if valeur is None:
            rendu = '<em class="vide">non renseigné</em>'
        elif isinstance(valeur, list):
            rendu = (
                ", ".join(f"<code>{e(x)}</code>" for x in valeur)
                if valeur
                else "<em>aucune</em>"
            )
        elif cle in ("campagne", "dossier"):
            rendu = (
                f'<span class="src s-{e(valeur)}">'
                f"{e(LIBELLE_SOURCE.get(str(valeur), str(valeur)))}</span>"
            )
        else:
            rendu = f"<code>{e(valeur)}</code>"
        niveau = champ["niveau"]
        lignes.append(
            f"<tr><td>{e(question)}</td><td>{rendu}</td>"
            f'<td><span class="etat n-{e(niveau)}">'
            f"{e(LIBELLE_NIVEAU.get(niveau, niveau))}</span></td>"
            f'<td class="note">{e(champ["source"])}</td></tr>'
        )
    return (
        '<div class="rail"><table><tr><th>la question</th><th>votre réponse</th>'
        "<th>comment nous le savons</th><th>d’où cela vient</th></tr>"
        + "".join(lignes)
        + "</table></div>"
    )


def _trois_colonnes(diag: dict[str, Any]) -> str:
    potentiel = diag["potentiel_theorique"]
    plancher = diag["plancher"]
    plafond = diag["plafond"]
    mob = (
        f'{plancher["exigences_mobilisables"]}'
        if plancher["exigences_mobilisables"]
        == plafond["exigences_mobilisables"]
        else f'{plancher["exigences_mobilisables"]}'
        f' .. {plafond["exigences_mobilisables"]}'
    )
    return f"""<div class="trois">
<div><p class="titre">potentiel théorique</p>
<p class="chiffre">{e(potentiel["capacites_distinctes_mobilisables"])} capacités</p>
<p class="quoi">Ce que NeoMundi <em>pourrait</em> documenter pour ce profil,
toutes sources supposées disponibles. C’est la borne haute du catalogue, et
<strong>ce n’est pas votre situation</strong>.</p></div>
<div><p class="titre">situation déclarée</p>
<p class="chiffre">{e(mob)} exigences mobilisables</p>
<p class="quoi">Ce qu’il peut documenter <strong>chez vous</strong>, d’après vos
six réponses. Niveaux atteints : <code>déclaré</code> et <code>dérivé</code>.</p></div>
{_colonne_observee(diag)}
</div>"""


def _colonne_observee(diag: dict[str, Any]) -> str:
    """🔴 La troisième colonne — remplie **seulement** par un constat.

    ⚠ Et jamais par déduction. Quand aucun constat ne porte sur ce client, la
    colonne reste vide et dit **pourquoi** : « un constat existe, il parle
    d'autre chose » n'est pas la même absence que « aucun constat n'existe ».
    """
    inspection = diag["inspection"]
    montees = inspection["surclassees"]
    desaccords = inspection["contradictions_declaration_constat"]
    ecartes = len(inspection["constats_ecartes"])

    if montees:
        lignes = "".join(
            f"<li><strong>{e(LIBELLE_CHAMP.get(source, source))}</strong> : "
            f"constaté, témoin <code>{e(temoin)}</code></li>"
            for source, temoin in sorted(montees.items())
        )
        return f"""<div><p class="titre">effectivement observé</p>
<p class="chiffre">{len(montees)} source constatée</p>
<ul class="constats">{lignes}</ul>
<p class="quoi">🟢 Établi sur un artefact, pas sur une réponse. ⚠ Et c’est un
<strong>échantillon</strong> : la route ne permet pas d’énumérer une période,
donc rien ici n’affirme « sur tout le trimestre ».</p></div>"""

    if desaccords:
        return """<div><p class="titre">effectivement observé</p>
<p class="vide">un désaccord, non tranché</p>
<p class="quoi">🔴 Un constat existe et <strong>contredit</strong> votre
réponse. Nous ne choisissons pas : la source repasse en inconnue, donc en
fourchette, et les deux versions sont conservées plus bas.</p></div>"""

    return f"""<div><p class="titre">effectivement observé</p>
<p class="vide">rien — aucun constat sur vous</p>
<p class="quoi">🔴 Cette colonne est <strong>vide</strong>, et elle est affichée
quand même : la supprimer laisserait croire que la colonne du milieu est un
constat. ⚠ {ecartes} constat(s) ont été <strong>écartés</strong> — ils portent
sur notre banc d’essai ou sur un autre sujet, et ne disent rien de vous.</p></div>"""


def _bandeaux(diag: dict[str, Any]) -> str:
    """Les trois sortes de réserve, et jamais mélangées.

    ⚠ Une contradiction **déclarative** oppose deux de vos réponses ; un
    désaccord d'**inspection** oppose votre réponse à un constat. La seconde
    porte un témoin opposable, la première non — les afficher du même ton
    ferait perdre laquelle est laquelle.
    """
    declaration = diag["declaration"]
    morceaux = []
    for contradiction in declaration["contradictions"]:
        morceaux.append(
            '<div class="bandeau"><strong>Vos réponses se contredisent.</strong> '
            f"{e(contradiction)}</div>"
        )
    for desaccord in diag["inspection"]["contradictions_declaration_constat"]:
        morceaux.append(
            '<div class="bandeau"><strong>Votre réponse et un constat ne '
            "s’accordent pas.</strong> "
            f"{e(desaccord)}</div>"
        )
    for reserve in declaration["reserves"]:
        morceaux.append(
            '<div class="bandeau"><strong>Déclarée présente n’est pas '
            f"opérationnelle.</strong> {e(reserve)}</div>"
        )
    return "".join(morceaux)


def _exigences(diag: dict[str, Any]) -> str:
    lignes = "".join(
        "<tr>"
        f'<td><code>{e(x["exigence"])}</code></td>'
        f'<td class="n">{e(x["annexe"] or ("art. " + str(x["article"])))}</td>'
        f'<td>{e(x["couverture_du_besoin"])}</td>'
        f'<td class="n">{e(len(x["capacites_candidates"]))}</td>'
        f'<td>{e(x["ce_qui_reste_a_votre_charge"] or "—")}</td>'
        "</tr>"
        for x in diag["exigences"]
    )
    return (
        f"<details><summary>Les {len(diag['exigences'])} exigences de votre "
        "périmètre, et ce qui reste à votre charge</summary>"
        '<div class="rail"><table><tr><th>exigence</th><th>source</th>'
        "<th>contribution possible</th><th>capacités citées</th>"
        "<th>ce qui reste à votre charge</th></tr>"
        f"{lignes}</table></div>"
        '<p class="note">🔴 Aucune ligne ne dit « conforme », et le vocabulaire '
        "n’en contient aucun. Une capacité <em>citée</em> est "
        "<strong>candidate</strong> : rien n’établit qu’elle ait été mobilisée "
        "sur un périmètre réel.</p></details>"
    )


def _taches(diag: dict[str, Any]) -> str:
    lignes = "".join(
        "<tr>"
        f'<td>{e(x["libelle"])}</td>'
        f'<td class="n">{e(x["frequence_par_an"])}</td>'
        f'<td class="n">{e(x["heures_de_reference"])}</td>'
        f'<td class="n">{e(x["heures_residuelles_couverture_partielle"])}</td>'
        f'<td><span class="etat n-declare">'
        f'{e(sorted(set(x["etat_par_duree"].values()))[0])}</span></td>'
        "</tr>"
        for x in diag["taches_residuelles"]
    )
    return (
        "<details><summary>Le travail documentaire, tâche par tâche — ce qui "
        "reste humain</summary>"
        '<div class="rail"><table><tr><th>tâche</th><th class="n">fois / an</th>'
        '<th class="n">heures sans NeoMundi</th>'
        '<th class="n">heures résiduelles</th><th>état</th></tr>'
        f"{lignes}</table></div>"
        '<p class="note">🔴 <strong>Aucune de ces durées n’a été '
        "chronométrée.</strong> Elles sont des dires d’expert interne, et le "
        "lot de qualification qui doit les remplacer par des mesures demande "
        "un humain avec un chronomètre — aucun script ne le fait à sa "
        "place.</p></details>"
    )


def _etapes(diag: dict[str, Any]) -> str:
    items = "".join(
        f"<li><strong>{e(x['etape'])}</strong> — {e(x['ce_que_cela_leve'])}."
        f'<br><span class="note">{e(x["ce_que_cela_ne_leve_PAS"])}</span></li>'
        for x in diag["prochaines_etapes"]
    )
    return (
        "<details><summary>Connecter, puis mesurer : les étapes, et ce que "
        "chacune ne lève pas</summary>"
        f"<ul>{items}</ul></details>"
    )


def _fiche(diag: dict[str, Any], scenarios: list[str]) -> str:
    declaration = diag["declaration"]
    profil = diag["profil"]
    eco = diag["economie_par_scenario"]
    colonnes = "".join(
        f"<td class=\"n\">{_fourchette(eco[s])}</td>" for s in scenarios
    )
    integrations = diag["integrations"]
    if integrations["renseigne"]:
        detail = "".join(
            f'<tr><td><code>{e(x["integration"])}</code></td>'
            f'<td class="n">{e(x["topologies_qualifiees"])}</td>'
            f'<td class="n">{e(x["topologies_qui_observent"])}</td></tr>'
            for x in integrations["declarees"]
        )
        bloc_integrations = (
            '<div class="rail"><table><tr><th>intégration déclarée</th>'
            '<th class="n">topologies qualifiées</th>'
            '<th class="n">dont qui observent</th></tr>'
            f"{detail}</table></div>"
            f'<p class="note">{e(integrations["pourquoi"])}</p>'
        )
    else:
        bloc_integrations = (
            f'<p class="note">{e(integrations["pourquoi"])} '
            f"Candidates : "
            + ", ".join(f"<code>{e(x)}</code>" for x in integrations["candidates"])
            + ".</p>"
        )

    return f"""<h2>{e(declaration["libelle"])}</h2>
<p class="note">{e(declaration["note"])}</p>

<div class="reponse">
<p class="gros"><strong>{e(profil["exigences_applicables"])} exigences</strong>
du règlement s’appliquent à ce profil
(<code>{e(profil["libelle"])}</code>).</p>
<p class="note">Niveau de connaissance le plus faible de vos six réponses :
<span class="etat n-{e(declaration["niveau_le_plus_faible"])}">{e(
    LIBELLE_NIVEAU.get(declaration["niveau_le_plus_faible"],
                       declaration["niveau_le_plus_faible"]))}</span></p>
</div>

{_bandeaux(diag)}

<h3>Vos six réponses, et comment nous les savons</h3>
{_reponses(declaration)}
<p class="note">🔴 Chaque réponse porte son <strong>niveau de connaissance</strong>
et son <strong>origine</strong>. Un fait sur votre infrastructure sans origine
écrite ne se conteste pas, et il finit par se lire comme une mesure.
⚠ <code>connecteur</code> est le seul <strong>dérivé</strong> : il vient de la
matrice des topologies, pas de votre déclaration. Les deux autres sources sont
des faits d’engagement — aucun code ne les connaît.</p>

{_trois_colonnes(diag)}

<h3>Heures potentiellement économisables, par an</h3>
<div class="rail"><table><tr>{"".join(f"<th class='n'>{e(s)}</th>" for s in scenarios)}</tr>
<tr>{colonnes}</tr></table></div>
<p class="note">🔴 Une <strong>fourchette</strong> dès qu’une de vos réponses est
inconnue : le plancher est ce qui est <strong>acquis</strong>, le plafond ce qui
est <strong>au mieux</strong>. ⚠ Et ces heures sortent d’un modèle : aucune
n’a été chronométrée. <strong>Les coûts évités, le prix et le retour sur
investissement sortent <code>non calculable</code></strong> — le prix de
NeoMundi est une décision commerciale, et l’inventer rendrait un chiffre
faux.</p>

<h3>Vos intégrations, confrontées à la matrice</h3>
{bloc_integrations}

{_exigences(diag)}
{_taches(diag)}
{_etapes(diag)}"""


def rendre(document: dict[str, Any]) -> str:
    scenarios = list(document["provenance"]["jeux_d_hypotheses"])
    fiches = "\n".join(
        _fiche(diag, scenarios) for diag in document["diagnostics"]
    )
    questions = "".join(f"<li>{e(q)}</li>" for _, q in QUESTIONS)
    nie = "".join(
        f"<li>{e(x)}</li>" for x in document["ce_que_ce_fichier_N_EST_PAS"]
    )
    limites = "".join(f"<li>{e(x)}</li>" for x in document["limites"])
    prov = document["provenance"]
    return f"""<!doctype html>
<html lang="fr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>NeoMundi — diagnostic déclaratif d’infrastructure (interface privée)</title>
<style>{STYLE}</style></head><body>

<h1>Six réponses, et ce que NeoMundi peut documenter chez vous</h1>
<p class="st">Interface <strong>privée</strong> — EU AI Act, corpus
<code>{e(prov["corpus"])}</code>, matrice <code>{e(prov["matrice"])}</code>,
registre <code>{e(prov["registre"])}</code>. Généré depuis les moteurs, sans
saisie manuelle.</p>

<div class="bandeau neutre">
<strong>Les six questions, et il n’y en a pas d’autres.</strong>
<ol>{questions}</ol>
<p class="note">⚠ Un questionnaire interminable n’est pas un diagnostic : c’est
un formulaire qu’on abandonne. L’affinement vient après, s’il est utile.</p>
</div>

<div class="bandeau">
<strong>Ce que cette page n’établit pas.</strong>
<ul>{nie}</ul>
</div>

{fiches}

<h2>Les limites, et elles sont nommées</h2>
<ul>{limites}</ul>

<footer>
<p><strong>Interface privée.</strong> Elle n’est pas exposée publiquement, et
elle ne doit pas l’être sans validation. Les six infrastructures présentées
sont <strong>synthétiques</strong> : elles éprouvent le contrat et la chaîne,
elles n’établissent rien sur un marché.</p>
<p>Généré par <code>scripts/rendre_diagnostic.py</code> depuis
<code>{e(SOURCE.relative_to(RACINE).as_posix())}</code>. Aucun chiffre n’est
saisi à la main, et aucune heure n’est écrite sans son état.</p>
</footer>
</body></html>
"""


def main(argv: list[str] | None = None) -> int:
    analyseur = argparse.ArgumentParser(description=__doc__)
    analyseur.add_argument("--verifier", action="store_true")
    arguments = analyseur.parse_args(argv)

    if not SOURCE.is_file():
        print(f"🔴 ABSENT : {SOURCE.relative_to(RACINE)}")
        print("  Lancer d abord `python scripts/diagnostiquer.py`.")
        return 2
    rendu = rendre(json.loads(SOURCE.read_text(encoding="utf-8")))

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
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
