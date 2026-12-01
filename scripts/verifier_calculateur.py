"""Verifier que le calculateur JS CONCORDE avec le moteur Python.

## 🔴 Pourquoi ce controle existe

Le calculateur reimplemente la formule economique en JavaScript : un fichier
local ne peut pas appeler le moteur Python. **Deux implementations de la meme
formule divergent, toujours** -- et la divergence serait invisible, parce que
les deux rendraient un nombre plausible.

🟢 Ce script extrait le JavaScript de la page, l execute sous Node avec les
donnees qu elle embarque, et compare son resultat a celui du moteur Python pour
**chaque profil x chaque scenario**.

⚠ Le controle de la page elle-meme (le bandeau de concordance) ne vaut que pour
le profil et le scenario affiches. Celui-ci couvre **tous** les couples.

🔴 **Si Node est absent, ce script rend 3 -- NON TESTE, jamais un accord.** Un
controle qui passe parce qu il n a pas pu s executer est pire qu absent.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]

RACINE = Path(__file__).resolve().parents[1]
PAGE = RACINE / "simulateur" / "prive" / "calculateur.html"

#: 🔴 Tolerance. Le JavaScript et Python ne flottent pas identiquement, et
#: exiger l egalite au bit ferait rougir le controle sans defaut reel.
#: ⚠ 0,01 h = 36 secondes : largement sous tout ecart de formule.
TOLERANCE_H = 0.01

GABARIT = """
const D = %(charge)s;
%(script)s
const ecarts = [];
for (const profil of D.profils) {
  for (const [nom, jeu] of Object.entries(D.jeux)) {
    const r = calculer(profil, structuredClone(jeu.parametres),
                       structuredClone(D.taches), new Set());
    const ref = profil.reference_moteur[nom];
    ecarts.push({
      profil: profil.cle, scenario: nom,
      js: Math.round(r.evitees * 100) / 100,
      python: ref,
      ecart: ref == null ? null : Math.abs(r.evitees - ref),
      etat_js: r.etatHeures,
    });
  }
}
console.log(JSON.stringify(ecarts));
"""


def main() -> int:
    if not PAGE.is_file():
        print(f"🔴 ABSENT : {PAGE.relative_to(RACINE)}")
        return 2
    node = shutil.which("node")
    if node is None:
        print(
            "🔴 NON TESTE : Node est absent de cet environnement. La "
            "concordance entre le calculateur JavaScript et le moteur Python "
            "n a PAS pu etre verifiee -- et une absence de verification n est "
            "pas un accord."
        )
        return 3

    page = PAGE.read_text(encoding="utf-8")
    charge = re.search(r"const D = (\{.*?\});\n", page, re.DOTALL)
    if charge is None:
        print("🔴 la charge `const D` est introuvable dans la page")
        return 1
    # Le coeur de calcul seul : l interface touche au DOM et n a rien a faire
    # sous Node.
    debut = page.index("// 🔴 LE CALCUL, REIMPLEMENTE")
    fin = page.index("const $ = s => document.querySelector(s);")
    script = page[debut:fin]

    with tempfile.TemporaryDirectory() as dossier:
        cible = Path(dossier) / "verifier.mjs"
        cible.write_text(
            GABARIT % {"charge": charge.group(1), "script": script},
            encoding="utf-8",
        )
        acheve = subprocess.run(
            [node, str(cible)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
    if acheve.returncode != 0:
        print("🔴 le JavaScript du calculateur ne s execute pas :")
        print((acheve.stderr or "").strip()[-1200:])
        return 1

    ecarts = json.loads(acheve.stdout)
    divergents = [
        x for x in ecarts if x["ecart"] is not None and x["ecart"] > TOLERANCE_H
    ]
    print(f"{len(ecarts)} couples profil x scenario compares")
    print(f"  tolerance : {TOLERANCE_H} h")
    for x in ecarts[:6]:
        print(
            f"  {x['scenario']:10} {x['profil'][:46]:46} "
            f"JS {x['js']:>8} | Python {x['python']:>8} | "
            f"ecart {x['ecart']:.4f}"
        )
    print(f"  ... {len(ecarts)} au total")
    print()
    if divergents:
        print(f"🔴 {len(divergents)} DIVERGENCE(S) au-dela de la tolerance :")
        for x in divergents:
            print(
                f"   {x['scenario']} / {x['profil']} : "
                f"JS {x['js']} vs Python {x['python']} (ecart {x['ecart']:.4f} h)"
            )
        print()
        print(
            "🔴 Le moteur Python fait AUTORITE. Corriger le JavaScript du "
            "calculateur, jamais le moteur pour lui ressembler."
        )
        return 1

    etats = {x["etat_js"] for x in ecarts}
    print(f"🟢 CONCORDANCE sur les {len(ecarts)} couples, a {TOLERANCE_H} h pres.")
    print(f"  etats rendus par le JS : {sorted(etats)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
