"""C07 — le CALCULATEUR prive : toutes les hypotheses modifiables, hors ligne.

## 🔴 Pourquoi un fichier local avec du script, et non un serveur

La consigne est double : **un calculateur fonctionnel** permettant de modifier
**toutes** les hypotheses, et **aucune exposition publique sans validation**.

🟢 Un fichier HTML local, versionne, qui recalcule **dans le navigateur** :
privé par construction (aucune URL, aucun hote), fonctionnel (on bouge un
curseur, le resultat suit), et **autonome** -- aucune ressource externe, aucun
appel reseau.

⚠ La page de LECTURE (`simulateur/prive/index.html`) n a aucun script, et c est
voulu : elle rend un etat fige, reproductible a l identique, verifiable par
`--verifier`. Le calculateur, lui, a besoin de script. **Ce sont deux objets
differents**, et les confondre reviendrait soit a figer le calculateur, soit a
rendre la page de lecture non reproductible.

## 🔴 Le calcul est REIMPLEMENTE en JavaScript, et c est un risque nomme

Un calculateur dans le navigateur ne peut pas appeler le moteur Python. La
formule y est donc **reecrite** -- et deux implementations de la meme formule
divergent, toujours.

🟢 Ce qui tient le risque : la page embarque les resultats du moteur Python
pour les trois scenarios, et **compare** son propre calcul au resultat de
reference des l ouverture. Un ecart superieur a 0,01 h affiche un bandeau
d alerte **rouge** au lieu du resultat.

🔴 **Le calculateur ne fait donc pas autorite.** Le moteur Python fait
autorite ; le calculateur explore. L ecart entre les deux est affiche, pas tu.

## Toutes les hypotheses modifiables, et leur ETAT voyage avec elles

Les douze parametres de jeu, les vingt-et-une durees du catalogue, et les
quatre dimensions du profil. ⚠ Chaque champ modifie passe l etat de la sortie a
**`simule`** : une valeur saisie a la main n est ni mesuree ni declaree par un
tiers -- elle sort d un modele, celui de la personne qui l a saisie.

🔴 **C est la propriete la plus importante de ce calculateur** : on ne peut pas
y fabriquer un chiffre qui se presente comme autre chose qu une simulation.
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
SORTIE = RACINE / "simulateur" / "prive" / "calculateur.html"


LIBELLE_ETAT: dict[str, str] = {
    "simule": "SIMULÉ",
    "estime": "estimé",
    "declare": "déclaré",
    "extrapole": "extrapolé",
    "mesure": "mesuré",
    "valide": "validé",
    "non_calculable": "non calculable",
}

STYLE = """
 :root{--encre:#1a1a1a;--papier:#fdfdfc;--trait:#d8d4cc;--sim:#8a6d1f;
        --absent:#8c2f2f;--mes:#1f5d3a;--fond:#f4f2ee}
 *{box-sizing:border-box}
 body{margin:0;padding:1.5rem 1.25rem 4rem;background:var(--papier);color:var(--encre);
      font:15px/1.55 Georgia,'Times New Roman',serif;max-width:78rem;margin-inline:auto}
 h1{font-size:1.5rem;margin:0 0 .2rem}
 h2{font-size:1.05rem;margin:1.8rem 0 .5rem;border-bottom:1px solid var(--trait);
    padding-bottom:.25rem}
 h3{font-size:.95rem;margin:1.1rem 0 .35rem}
 .st{color:#5a564e;margin:0 0 1.2rem;font-size:.9rem}
 .bandeau{border:2px solid var(--absent);background:#fdf4f4;padding:.9rem 1rem;margin:1.2rem 0}
 .bandeau strong{color:var(--absent)}
 .ok{border-color:#2f6b47;background:#f0f7f2}
 .ok strong{color:var(--mes)}
 .grille{display:grid;grid-template-columns:minmax(21rem,1fr) minmax(24rem,1.1fr);gap:1.6rem;
         align-items:start}
 @media(max-width:62rem){.grille{grid-template-columns:1fr}}
 fieldset{border:1px solid var(--trait);margin:0 0 .9rem;padding:.7rem .85rem}
 legend{font-weight:600;font-size:.88rem;padding:0 .35rem}
 label{display:grid;grid-template-columns:1fr auto;gap:.5rem;align-items:center;
        margin:.3rem 0;font-size:.85rem}
 label span.n{font-variant-numeric:tabular-nums;font-family:ui-monospace,monospace;
               font-size:.82rem;min-width:5.5rem;text-align:right}
 input[type=range]{grid-column:1/-1;width:100%;margin:.1rem 0 .35rem}
 input[type=number]{width:7rem;font:inherit;font-size:.82rem;padding:.12rem .3rem;
                    text-align:right}
 select{font:inherit;font-size:.85rem;padding:.15rem .3rem;max-width:100%}
 table{border-collapse:collapse;width:100%;margin:.5rem 0 1rem;font-size:.87rem}
 th,td{border:1px solid var(--trait);padding:.35rem .5rem;text-align:left;vertical-align:top}
 th{background:var(--fond);font-weight:600}
 td.n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
 .etat{display:inline-block;font-size:.7rem;font-family:ui-monospace,monospace;
        padding:.03rem .3rem;border-radius:.18rem;margin-left:.35rem}
 .e-simule{background:#fdf6e3;color:var(--sim);border:1px solid #e8d9a8}
 .e-estime{background:#f4f2ee;color:#5a564e;border:1px solid var(--trait)}
 .e-mesure{background:#eef7f1;color:var(--mes);border:1px solid #b9ddc7}
 .e-non_calculable{background:#fdf4f4;color:var(--absent);border:1px solid #e8c0c0}
 .hachure{background-image:repeating-linear-gradient(135deg,transparent 0 6px,
          rgba(138,109,31,.09) 6px 7px)}
 .vide{color:var(--absent);font-style:italic}
 .note{font-size:.82rem;color:#5a564e;margin:.3rem 0 .8rem}
 ul.lim{font-size:.83rem;color:#4a463f;padding-left:1.15rem;margin:.3rem 0}
 ul.lim li{margin:.22rem 0}
 button{font:inherit;font-size:.85rem;padding:.3rem .7rem;cursor:pointer;
         border:1px solid var(--trait);background:var(--fond)}
 code{font-family:ui-monospace,monospace;font-size:.85em;background:var(--fond);
       padding:.03rem .22rem}
 footer{margin-top:2.5rem;padding-top:.9rem;border-top:1px solid var(--trait);
         font-size:.8rem;color:#5a564e}
"""


def e(valeur: object) -> str:
    return html.escape(str(valeur), quote=True)


def collecter() -> dict[str, Any]:
    """Rassembler TOUT ce que le calculateur doit embarquer."""
    from neomundi_coverage.applicabilite import charger as charger_exigences
    from neomundi_coverage.applicabilite import perimetre
    from neomundi_coverage.contribution import (
        GRANULARITES_DISJOINTES,
        contribution,
    )
    from neomundi_coverage.correspondances import charger as charger_rap
    from neomundi_coverage.economie import (
        ETATS,
        REGLES_PAR_DOSSIER,
        calculer,
        charger_catalogue,
        charger_jeux,
    )
    from neomundi_coverage.registre_capacites import charger as charger_registre

    registre = charger_registre()
    exigences = charger_exigences(CORPUS)
    # 🔴 Un role mal orthographie rendrait un perimetre VIDE, donc une
    # economie de zero -- et zero se lit comme un resultat.
    verifier_profils(exigences.roles, exigences.categories)
    rapprochement = charger_rap(V1, CORPUS, registre)
    catalogue = charger_catalogue(TACHES)
    jeux = charger_jeux(HYPOTHESES)

    profils: list[dict[str, Any]] = []
    for role, categorie, jour in PROFILS:
        contrib = contribution(
            perimetre(exigences, exigences.profil(role, categorie, jour)),
            rapprochement,
        )
        compte = contrib.par_couverture()
        rangs = {
            g: contrib.rang_dans_son_groupe(g) for g in GRANULARITES_DISJOINTES
        }
        # 🔴 Le resultat de REFERENCE du moteur Python, par scenario. La page
        # compare son propre calcul a celui-la des l ouverture.
        reference = {
            nom: calculer(contrib, catalogue, jeu).heures_economisees.nombre
            for nom, jeu in jeux.items()
        }
        profils.append(
            {
                "cle": f"{role}|{categorie}|{jour.isoformat()}",
                "libelle": contrib.profil,
                "role": role,
                "categorie": categorie,
                "date": jour.isoformat(),
                "denominateur": contrib.denominateur,
                "compte": compte,
                # Les lignes, pour que la deduplication soit rejouable cote page.
                "lignes": [
                    {
                        "exigence": x.exigence,
                        "couverture": x.couverture_du_besoin,
                        "capacites": list(x.capacites_candidates),
                    }
                    for x in contrib.lignes
                ],
                "rangs": rangs,
                "partagees": {
                    g: contrib.exigences_partageant_une_preuve(g)
                    for g in GRANULARITES_DISJOINTES
                },
                "denominateurs_par_granularite": contrib.denominateurs_par_granularite(),
                "reference_moteur": reference,
            }
        )

    return {
        "etats": list(ETATS),
        "libelles_etat": LIBELLE_ETAT,
        "regles_par_dossier": list(REGLES_PAR_DOSSIER),
        "granularites": list(GRANULARITES_DISJOINTES),
        "taches": [
            {
                "id": t.identifiant,
                "libelle": t.libelle,
                "unite": t.unite,
                "frequence": t.frequence_par_an,
                "reference": t.reference_h,
                "residuel_total": t.residuel_total_h,
                "residuel_partiel": t.residuel_partiel_h,
                "etats": dict(t.etats),
                "calibrage": t.calibrage_exigences,
            }
            for t in catalogue.taches
        ],
        "catalogue_version": catalogue.version,
        "jeux": {
            nom: {
                "libelle": jeu.libelle,
                "parametres": {
                    k: {
                        "valeur": v.get("valeur"),
                        "etat": v.get("etat"),
                        "source": v.get("source"),
                    }
                    for k, v in jeu.parametres.items()
                },
            }
            for nom, jeu in jeux.items()
        },
        "profils": profils,
        "corpus_version": exigences.corpus_version,
        "registre_version": registre.registre_version,
    }


SCRIPT = r"""
// 🔴 LE CALCUL, REIMPLEMENTE. Il n a PAS autorite : le moteur Python l a.
// La page compare son resultat a `reference_moteur` et crie si elle diverge.
const ORDRE = D.etats;
const plusFaible = (...e) => e.filter(Boolean).sort((a,b)=>ORDRE.indexOf(a)-ORDRE.indexOf(b))[0];

function etatDeLaDuree(tache, duree, modifs) {
  // ⚠ Une duree SAISIE A LA MAIN devient `simule` : elle sort du modele de la
  // personne qui l a saisie, et ce n est ni une mesure ni la declaration d un
  // tiers.
  return modifs.has(`${tache.id}.${duree}`) ? "simule" : tache.etats[duree];
}

function calculer(profil, p, taches, modifs) {
  const coefRef = +p.facteur_duree_de_reference.valeur;
  const coefRes = +p.facteur_residuel.valeur;
  const mut = +p.mutualisation_entre_referentiels.valeur;
  const dossiers = +p.nombre_de_dossiers_par_an.valeur;
  const gran = p.granularite_de_preuve.valeur;
  const part = +p.part_incrementale_sur_preuve_partagee.valeur;
  const regle = p.regle_residuel_par_dossier.valeur;
  const rangs = profil.rangs[gran] || {};
  const partagees = profil.partagees[gran] || 0;
  const n = profil.denominateur;

  let refTot = 0, resTot = 0;
  const detail = [], parEtat = {}, refParEtat = {};
  for (const t of taches) {
    const refH = t.reference * coefRef;
    // ⚠ Un residuel mis a l echelle peut depasser sa reference : on BORNE,
    // parce qu une economie negative se lirait comme un gain.
    const resT = Math.min(t.residuel_total * coefRes, refH);
    const resP = Math.min(t.residuel_partiel * coefRes, refH);
    let unites = 0, residuel = 0;
    const employees = new Set(["reference"]);

    if (t.unite === "par_exigence") {
      unites = n;
      for (const l of profil.lignes) {
        let r;
        if (l.couverture === "besoin_entierement_couvert") { r = resT; employees.add("residuel_total"); }
        else if (l.couverture === "besoin_partiellement_couvert") { r = resP; employees.add("residuel_partiel"); }
        else { residuel += refH; continue; }
        if ((rangs[l.exigence] || 0) > 0) { r = refH - (refH - r) * part; }
        residuel += r;
      }
    } else {
      employees.add("residuel_total"); employees.add("residuel_partiel");
      if (n === 0) { unites = 0; residuel = 0; }
      else if (regle === "plus_defavorable") {
        unites = 1;
        if (profil.compte.besoin_non_couvert || profil.compte.besoin_hors_portee_technique) residuel = refH;
        else if (profil.compte.besoin_partiellement_couvert) residuel = resP;
        else residuel = resT;
      } else {
        unites = 1;
        residuel = (profil.compte.besoin_entierement_couvert * resT
          + profil.compte.besoin_partiellement_couvert * resP
          + (profil.compte.besoin_non_couvert + profil.compte.besoin_hors_portee_technique) * refH) / n;
      }
    }
    let freq = t.frequence;
    if (t.unite === "par_dossier") freq *= dossiers;
    const hRef = unites * refH * freq, hRes = residuel * freq;
    refTot += hRef; resTot += hRes;

    let etat = plusFaible(...[...employees].map(d => etatDeLaDuree(t, d, modifs)));
    if (coefRef !== 1 || coefRes !== 1) etat = plusFaible(etat, p.facteur_duree_de_reference.etat, p.facteur_residuel.etat);
    if (t.unite === "par_exigence" && partagees > 0 && part !== 1)
      etat = plusFaible(etat, p.granularite_de_preuve.etat, p.part_incrementale_sur_preuve_partagee.etat);
    parEtat[etat] = (parEtat[etat] || 0) + (hRef - hRes);
    const eRef = etatDeLaDuree(t, "reference", modifs);
    refParEtat[eRef] = (refParEtat[eRef] || 0) + hRef;
    detail.push({ tache: t.id, unite: t.unite, freq, hRef, hRes, evitees: hRef - hRes, etat });
  }

  const evitees = (refTot - resTot) * mut;
  let etatHeures = plusFaible(...taches.flatMap(t => Object.keys(t.etats).map(d => etatDeLaDuree(t, d, modifs))));
  if (mut !== 1) etatHeures = plusFaible(etatHeures, p.mutualisation_entre_referentiels.etat);
  if (coefRef !== 1 || coefRes !== 1) etatHeures = plusFaible(etatHeures, p.facteur_duree_de_reference.etat, p.facteur_residuel.etat);
  if (partagees > 0 && part !== 1) etatHeures = plusFaible(etatHeures, p.granularite_de_preuve.etat, p.part_incrementale_sur_preuve_partagee.etat);

  const taux = p.taux_horaire_charge_eur.valeur, base = p.base_etp_heures_par_an.valeur;
  const prix = p.prix_neomundi_annuel_eur.valeur, expl = p.cout_exploitation_annuel_eur.valeur;
  const etatEtp = plusFaible(etatHeures, p.base_etp_heures_par_an.etat);
  const etatEuros = plusFaible(etatHeures, p.taux_horaire_charge_eur.etat);
  const brutes = taux == null ? null : evitees * +taux;
  const etp = base ? evitees / +base : null;
  const couts = prix == null ? null : +prix + (+expl || 0);
  const nettes = (couts == null || brutes == null) ? null : brutes - couts;
  const roi = (nettes == null || !couts) ? null : nettes / couts;

  // 🔴 Les alertes de calibrage, comme dans le moteur.
  const alertes = [];
  for (const t of taches) {
    if (t.unite !== "par_dossier" || !t.calibrage || !n) continue;
    const f = Math.max(n, t.calibrage) / Math.min(n, t.calibrage);
    if (f >= 2) alertes.push(`${t.tache || t.id} : duree estimee pour ${t.calibrage} exigences, appliquee a ${n} — facteur ${f.toFixed(1)}`);
  }
  return { refTot, resTot, evitees, etp, brutes, nettes, roi, prix, etatHeures, etatEtp, etatEuros,
           parEtat, refParEtat, detail, alertes, partagees, gran, part };
}
"""

INTERFACE = r"""
const $ = s => document.querySelector(s);
const modifs = new Set();
let scenario = "median";
let profil = D.profils.find(p => p.denominateur > 0);
let params = structuredClone(D.jeux[scenario].parametres);
let taches = structuredClone(D.taches);

const fr = (x, d = 2) => x == null ? "\u2014"
  : x.toLocaleString("fr-FR", { minimumFractionDigits: d, maximumFractionDigits: d });
const badge = et => `<span class="etat e-${et}">${D.libelles_etat[et] || et}</span>`;
const cell = (v, et, u = "") => v == null
  ? `<span class="vide">non calculable</span>${badge("non_calculable")}`
  : `<span class="${et === "simule" ? "hachure" : ""}">${fr(v)}${u}</span>${badge(et)}`;

// Les bornes des curseurs. Elles sont LARGES a dessein : un curseur etroit
// cacherait qu une hypothese peut etre tres differente de celle qu on a posee.
const BORNES = {
  taux_horaire_charge_eur: [20, 250, 1],
  base_etp_heures_par_an: [1200, 2200, 1],
  cout_integration_premiere_annee_eur: [0, 60000, 500],
  cout_exploitation_annuel_eur: [0, 30000, 250],
  prix_neomundi_annuel_eur: [0, 120000, 500],
  nombre_de_dossiers_par_an: [1, 12, 1],
  mutualisation_entre_referentiels: [0.1, 1, 0.05],
  part_incrementale_sur_preuve_partagee: [0, 1, 0.05],
  facteur_duree_de_reference: [0.3, 3, 0.05],
  facteur_residuel: [0.3, 3, 0.05]
};

function champParam(nom, p) {
  const b = BORNES[nom];
  if (!b) {
    const choix = nom === "regle_residuel_par_dossier" ? D.regles_par_dossier : D.granularites;
    return `<label><span>${nom} ${badge(p.etat)}</span>
      <select data-param="${nom}">${choix.map(c =>
        `<option value="${c}"${c === p.valeur ? " selected" : ""}>${c}</option>`).join("")}</select></label>`;
  }
  const vide = p.valeur == null;
  return `<label><span>${nom} ${badge(p.etat)}</span>
      <input type="number" data-param="${nom}" step="${b[2]}" value="${vide ? "" : p.valeur}" placeholder="absent">
      <input type="range" data-param="${nom}" min="${b[0]}" max="${b[1]}" step="${b[2]}" value="${vide ? b[0] : p.valeur}"></label>`;
}

function rendreFormulaire() {
  $("#profil").innerHTML = D.profils.map(p =>
    `<option value="${p.cle}"${p.cle === profil.cle ? " selected" : ""}>${p.libelle} \u2014 ${p.denominateur} exig.</option>`).join("");
  $("#scenario").innerHTML = Object.entries(D.jeux).map(([k, v]) =>
    `<option value="${k}"${k === scenario ? " selected" : ""}>${k}</option>`).join("");
  $("#params").innerHTML = Object.entries(params).map(([n, p]) => champParam(n, p)).join("");
  $("#durees").innerHTML = taches.map((t, i) => `
    <fieldset><legend>${t.id} <span style="font-weight:400">(${t.unite}, ${t.frequence}\u00d7/an)</span></legend>
    ${["reference", "residuel_total", "residuel_partiel"].map(d =>
      `<label><span>${d} (h) ${badge(etatDeLaDuree(t, d, modifs))}</span>
        <input type="number" data-tache="${i}" data-duree="${d}" step="0.05" min="0" value="${t[d]}"></label>`
    ).join("")}</fieldset>`).join("");
}

function rendreResultat() {
  const r = calculer(profil, params, taches, modifs);
  const ref = profil.reference_moteur[scenario];
  const intact = modifs.size === 0;
  let bandeau;
  if (!intact) {
    bandeau = `<div class="bandeau"><strong>Hypoth&egrave;ses modifi&eacute;es.</strong> Ce r&eacute;sultat est
      <strong>simul&eacute;</strong> \u2014 il sort du mod&egrave;le, et d&rsquo;aucune mesure. Le moteur Python
      fait autorit&eacute; ; ce calculateur explore.</div>`;
  } else if (ref != null && Math.abs(r.evitees - ref) > 0.01) {
    bandeau = `<div class="bandeau"><strong>DIVERGENCE avec le moteur.</strong>
      Cette page calcule ${fr(r.evitees)} h, le moteur Python ${fr(ref)} h \u2014 &eacute;cart
      ${fr(Math.abs(r.evitees - ref))} h. <strong>Ne pas se servir de ce r&eacute;sultat</strong> :
      deux impl&eacute;mentations de la m&ecirc;me formule ont diverg&eacute;, et c&rsquo;est le moteur qui
      fait autorit&eacute;.</div>`;
  } else {
    bandeau = `<div class="bandeau ok"><strong>Concordance avec le moteur :</strong>
      ${fr(r.evitees)} h des deux c&ocirc;t&eacute;s, aux hypoth&egrave;ses d&rsquo;origine du sc&eacute;nario
      <code>${scenario}</code>. Le moteur Python fait autorit&eacute;.</div>`;
  }

  const ventil = Object.entries(r.parEtat).filter(([, v]) => Math.abs(v) > 0.004)
    .map(([k, v]) => `<tr><td>${D.libelles_etat[k] || k}</td><td class="n">${fr(v)} h</td></tr>`).join("")
    || `<tr><td colspan="2" class="vide">aucune heure</td></tr>`;
  const mesurees = Object.entries(r.parEtat)
    .filter(([k]) => ORDRE.indexOf(k) >= ORDRE.indexOf("mesure"))
    .reduce((s, [, v]) => s + v, 0);
  const part = r.evitees ? mesurees / r.evitees : null;

  $("#resultat").innerHTML = `
  ${bandeau}
  <div class="bandeau"><strong>Part mesur&eacute;e de l&rsquo;&eacute;conomie :
    ${part == null ? "sans objet" : fr(part * 100, 1) + " %"}.</strong>
    Aucune dur&eacute;e n&rsquo;est chronom&eacute;tr&eacute;e &agrave; ce jour : le lot C06 est ce qui la fera monter.</div>

  <h3>P&eacute;rim&egrave;tre r&eacute;glementaire applicable</h3>
  <table><tr><th>applicables</th><th>enti&egrave;rement</th><th>partiellement</th><th>non couvertes</th>
    <th>hors port&eacute;e</th><th>unit&eacute;s de preuve</th></tr>
    <tr><td class="n">${profil.denominateur}</td>
    <td class="n">${profil.compte.besoin_entierement_couvert}</td>
    <td class="n">${profil.compte.besoin_partiellement_couvert}</td>
    <td class="n">${profil.compte.besoin_non_couvert}</td>
    <td class="n">${profil.compte.besoin_hors_portee_technique}</td>
    <td class="n">${profil.denominateurs_par_granularite[r.gran]}</td></tr></table>
  <p class="note">Ces nombres ne s&rsquo;additionnent <strong>pas</strong> en un
    &laquo;&nbsp;taux de couverture&nbsp;&raquo;. \u2014 <strong>${r.partagees}</strong> exigence(s) ne sont
    pas la premi&egrave;re de leur groupe de preuve sous <code>${r.gran}</code> : leur &eacute;conomie
    serait compt&eacute;e en double sans la part incr&eacute;mentale <code>${r.part}</code>.</p>

  <h3>Temps et &eacute;conomie</h3>
  <table><tr><th>grandeur</th><th>valeur</th></tr>
    <tr><td>sans NeoMundi</td><td class="n">${cell(r.refTot, r.etatHeures, " h")}</td></tr>
    <tr><td>r&eacute;siduel avec NeoMundi</td><td class="n">${cell(r.resTot, r.etatHeures, " h")}</td></tr>
    <tr><td><strong>heures &eacute;conomis&eacute;es</strong></td><td class="n">${cell(r.evitees, r.etatHeures, " h")}</td></tr>
    <tr><td>ETP lib&eacute;r&eacute;</td><td class="n">${cell(r.etp, r.etatEtp)}</td></tr>
    <tr><td>&eacute;conomies brutes</td><td class="n">${cell(r.brutes, r.etatEuros, "&nbsp;&euro;")}</td></tr>
    <tr><td>prix NeoMundi</td><td class="n">${cell(r.prix == null ? null : +r.prix, r.etatEuros, "&nbsp;&euro;")}</td></tr>
    <tr><td>&eacute;conomies nettes</td><td class="n">${cell(r.nettes, r.etatEuros, "&nbsp;&euro;")}</td></tr>
    <tr><td>retour sur investissement</td><td class="n">${cell(r.roi, r.etatEuros)}</td></tr></table>

  <h3>D&rsquo;o&ugrave; viennent ces heures</h3>
  <table><tr><th>&eacute;tat</th><th>heures &eacute;vit&eacute;es</th></tr>${ventil}</table>

  <h3>Par t&acirc;che</h3>
  <table><tr><th>t&acirc;che</th><th>r&eacute;f&eacute;rence</th><th>r&eacute;siduel</th><th>&eacute;vit&eacute;es</th><th>&eacute;tat</th></tr>
    ${r.detail.map(d => `<tr><td>${d.tache}</td><td class="n">${fr(d.hRef)}</td>
      <td class="n">${fr(d.hRes)}</td><td class="n">${fr(d.evitees)}</td>
      <td>${badge(d.etat)}</td></tr>`).join("")}</table>

  ${r.alertes.length ? `<div class="bandeau"><strong>Alerte de calibrage.</strong>
    Les dur&eacute;es forfaitaires ont &eacute;t&eacute; estim&eacute;es pour un autre ordre de grandeur de
    p&eacute;rim&egrave;tre : ces chiffres sur&eacute;valuent.<ul class="lim">${
      r.alertes.map(a => `<li>${a}</li>`).join("")}</ul></div>` : ""}`;
}

function rendre() { rendreFormulaire(); rendreResultat(); }

document.addEventListener("input", ev => {
  const t = ev.target;
  if (t.dataset.param) {
    const nom = t.dataset.param;
    const v = t.tagName === "SELECT" ? t.value : (t.value === "" ? null : +t.value);
    params[nom] = Object.assign({}, params[nom], { valeur: v, etat: "simule" });
    modifs.add("param." + nom);
    rendre();
  } else if (t.dataset.tache !== undefined) {
    const i = +t.dataset.tache, d = t.dataset.duree;
    taches[i][d] = +t.value;
    modifs.add(taches[i].id + "." + d);
    rendre();
  }
});
document.addEventListener("change", ev => {
  if (ev.target.id === "profil") {
    profil = D.profils.find(p => p.cle === ev.target.value); rendre();
  } else if (ev.target.id === "scenario") {
    scenario = ev.target.value;
    params = structuredClone(D.jeux[scenario].parametres);
    taches = structuredClone(D.taches);
    modifs.clear();
    rendre();
  }
});
document.getElementById("reinit").addEventListener("click", () => {
  params = structuredClone(D.jeux[scenario].parametres);
  taches = structuredClone(D.taches);
  modifs.clear();
  rendre();
});
rendre();
"""


def rendre(donnees: dict[str, Any]) -> str:
    """La page du calculateur, autonome et sans aucune ressource externe."""
    charge = json.dumps(donnees, ensure_ascii=False, separators=(",", ":"))
    return f"""<!doctype html>
<html lang="fr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>NeoMundi \u2014 calculateur param&eacute;trique (priv&eacute;)</title>
<style>{STYLE}</style></head><body>

<h1>Calculateur param&eacute;trique \u2014 couverture et &eacute;conomie</h1>
<p class="st">Interface <strong>priv&eacute;e</strong>. EU AI Act, corpus
<code>{e(donnees["corpus_version"])}</code>, registre des capacit&eacute;s
<code>{e(donnees["registre_version"])}</code>, catalogue de t&acirc;ches
<code>{e(donnees["catalogue_version"])}</code>. Recalcule dans le navigateur,
sans aucun appel r&eacute;seau.</p>

<div class="bandeau"><strong>Rien ici n&rsquo;est une mesure.</strong> Toutes les
dur&eacute;es sont des dires d&rsquo;expert et quatre param&egrave;tres sortent d&rsquo;un mod&egrave;le.
<strong>Toute valeur que vous modifiez devient <code>simul&eacute;e</code></strong> \u2014 une
valeur saisie &agrave; la main n&rsquo;est ni mesur&eacute;e ni d&eacute;clar&eacute;e par un tiers.</div>

<div class="bandeau"><strong>Ce calculateur r&eacute;pond &agrave; la question du PROFIL, pas
de la SITUATION.</strong> Il suppose toutes les sources d&rsquo;observation
disponibles chez le client. 🔴 Sur un p&eacute;rim&egrave;tre identique, la r&eacute;ponse
r&eacute;elle va de <strong>0,00 h</strong> &agrave; la valeur pleine selon les sources qui
existent vraiment &mdash; connecteur, campagne, dossier. Pour cette r&eacute;ponse,
lire <code>simulateur/prive/index.html</code>, qui consomme la jointure.
⚠ La jointure n&rsquo;est <strong>pas</strong> r&eacute;impl&eacute;ment&eacute;e ici, &agrave; dessein : une
seconde impl&eacute;mentation divergerait, et la divergence serait invisible.</div>

<div class="bandeau"><strong>Ce calculateur ne fait pas autorit&eacute;.</strong> La formule
y est <strong>r&eacute;impl&eacute;ment&eacute;e en JavaScript</strong>, et deux impl&eacute;mentations de la
m&ecirc;me formule divergent toujours. La page compare donc son calcul &agrave; celui du
moteur Python aux hypoth&egrave;ses d&rsquo;origine, et le dit si les deux diff&egrave;rent.</div>

<div class="grille">
  <div>
    <h2>Hypoth&egrave;ses</h2>
    <fieldset><legend>Profil et sc&eacute;nario</legend>
      <label><span>profil</span><select id="profil"></select></label>
      <label><span>sc&eacute;nario</span><select id="scenario"></select></label>
      <p class="note"><button id="reinit" type="button">R&eacute;initialiser le sc&eacute;nario</button></p>
    </fieldset>
    <fieldset><legend>Param&egrave;tres &eacute;conomiques et m&eacute;thodes</legend>
      <div id="params"></div>
    </fieldset>
    <h2>Dur&eacute;es du catalogue</h2>
    <p class="note">Vingt-et-une dur&eacute;es, toutes modifiables. \u26a0 Une dur&eacute;e modifi&eacute;e
      passe &agrave; <code>simul&eacute;</code> et le reste tant que le sc&eacute;nario n&rsquo;est pas
      r&eacute;initialis&eacute;.</p>
    <div id="durees"></div>
  </div>
  <div>
    <h2>R&eacute;sultat</h2>
    <div id="resultat"></div>
  </div>
</div>

<footer>
<p><strong>Interface priv&eacute;e.</strong> Elle n&rsquo;est pas expos&eacute;e publiquement, et elle
ne doit pas l&rsquo;&ecirc;tre sans validation : exposer ces chiffres aujourd&rsquo;hui publierait
une estimation dont aucune composante n&rsquo;est mesur&eacute;e.</p>
<p>G&eacute;n&eacute;r&eacute; par <code>scripts/rendre_calculateur.py</code>. Aucune ressource externe,
aucun appel r&eacute;seau, aucun stockage. Le moteur Python fait autorit&eacute; ; ce
calculateur explore.</p>
</footer>

<script>
const D = {charge};
{SCRIPT}
{INTERFACE}
</script>
</body></html>
"""


def main() -> int:
    analyseur = argparse.ArgumentParser(description=__doc__)
    analyseur.add_argument("--verifier", action="store_true")
    arguments = analyseur.parse_args()

    donnees = collecter()
    page = rendre(donnees)

    if arguments.verifier:
        if not SORTIE.is_file():
            print(f"ABSENT : {SORTIE.relative_to(RACINE)}")
            return 2
        if SORTIE.read_text(encoding="utf-8") == page:
            print(f"A JOUR : {SORTIE.relative_to(RACINE)}")
            return 0
        print(f"DERIVE : {SORTIE.relative_to(RACINE)} ne correspond plus")
        return 1

    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    SORTIE.write_text(page, encoding="utf-8", newline="\n")
    print(f"ecrit : {SORTIE.relative_to(RACINE)} ({len(page)} caracteres)")
    print(f"  profils      : {len(donnees['profils'])}")
    print(f"  scenarios    : {', '.join(donnees['jeux'])}")
    print(f"  parametres   : {len(next(iter(donnees['jeux'].values()))['parametres'])}")
    print(f"  durees       : {len(donnees['taches']) * 3}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
