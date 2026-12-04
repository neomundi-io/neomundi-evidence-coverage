"""Le corpus de conformite du contrat de publication.

🔴 Un contrat partage qui n est pas EPROUVE n est pas un contrat : c est une
intention. Ce module lit le contrat et verifie que le controle honore chacun
des refus dont il repond -- et DECLARE ceux dont il ne repond pas, plutot que
de laisser croire qu il les couvre.

⚠ La surface publiante copiera ce contrat et ce corpus. S ils passent des deux
cotes, les deux chantiers partagent leurs invariants sans partager une ligne
de code. C est le but de la frontiere : mutualiser les invariants, jamais les
donnees.
"""

from __future__ import annotations

import ast
import json
import subprocess
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
CONTROLE = RACINE / "scripts" / "verifier_contrat_publication.py"
CONTRAT = RACINE / "contrat-publication" / "neomundi.publication-1.contrat.json"
EXEMPLE = (
    RACINE
    / "contrat-publication"
    / "exemples"
    / "surface-publique-de-verification.declaration.json"
)

CONFORME, PERIME, USAGE, NON_TESTE, HORS_PERIMETRE = 0, 1, 2, 3, 4

# 🔴 Les refus que ce controle EPROUVE, et ceux dont il ne repond pas. Les
# nommer ici evite la pire lecture possible : croire qu un contrat est garde
# parce qu il est ecrit. Un refus ajoute au contrat casse
# `test_la_repartition_des_refus_est_EXHAUSTIVE`, qui force une decision.
REFUS_EPROUVES_ICI = (
    "Aucun objet servi hors de la liste",
    "Aucune surface sans borne de fraicheur",
    "Aucune provenance `resolvable_en_prive` presentee comme verifiable",
)
REFUS_HORS_PORTEE_DE_CE_CONTROLE = (
    "Aucun verdict de conformite juridique",
    "Aucun nombre sans son etat",
    "Aucune donnee de client reel",
    "Aucun secret, aucune cle, aucune adresse nominative",
    "Aucune publication sans decision ECRITE",
)


def _contrat() -> dict:
    return json.loads(CONTRAT.read_text(encoding="utf-8"))


def _manifeste(tmp: Path, fichiers: list[str], genere_on: str = "2026-11-30") -> Path:
    p = tmp / "manifeste.json"
    p.write_text(
        json.dumps(
            {
                "generated_on": genere_on,
                "files": [{"file": f, "bytes": 1, "sha256": "00" * 32} for f in fichiers],
            }
        ),
        encoding="utf-8",
    )
    return p


def _declaration(tmp: Path, **remplacements) -> Path:
    d = json.loads(EXEMPLE.read_text(encoding="utf-8"))
    d = {k: v for k, v in d.items() if not k.startswith("_")}
    for k, v in remplacements.items():
        if v is _ABSENT:
            d.pop(k, None)
        else:
            d[k] = v
    p = tmp / "declaration.json"
    p.write_text(json.dumps(d), encoding="utf-8")
    return p


class _Absent:
    pass


_ABSENT = _Absent()


def _lancer(decl: Path, man: Path, a_la_date: str = "2026-12-04") -> int:
    return subprocess.run(
        [
            sys.executable,
            str(CONTROLE),
            "--declaration",
            str(decl),
            "--manifeste",
            str(man),
            "--a-la-date",
            a_la_date,
        ],
        capture_output=True,
        text=True,
        check=False,
    ).returncode


# ---------------------------------------------------------------- le contrat


def test_le_contrat_est_du_JSON_valide_et_porte_sa_version():
    c = _contrat()
    assert c["contrat"] == "neomundi.publication"
    assert c["version"] == 1
    assert c["date"] == "2026-12-04"


def test_les_QUATRE_declarations_sont_celles_du_contrat():
    """🔴 Le controle ne doit pas retaper la liste : elle est dans le contrat."""
    c = _contrat()["les_quatre_declarations_obligatoires"]
    blocs = [k for k in c if k != "regle"]
    assert sorted(blocs) == ["actualisation", "format", "provenance", "publiable"]


def test_la_repartition_des_refus_est_EXHAUSTIVE():
    """Un refus ajoute au contrat doit etre classe, pas ignore en silence."""
    refus = _contrat()["refus_obligatoires"]
    connus = REFUS_EPROUVES_ICI + REFUS_HORS_PORTEE_DE_CE_CONTROLE
    orphelins = [r for r in refus if not any(c in r for c in connus)]
    assert not orphelins, (
        "refus non classes : "
        + repr(orphelins)
        + " — les ranger dans REFUS_EPROUVES_ICI ou "
        "REFUS_HORS_PORTEE_DE_CE_CONTROLE, et eprouver les premiers."
    )


def test_les_cinq_codes_de_sortie_du_contrat_sont_ceux_du_controle():
    codes = _contrat()["codes_de_sortie"]
    assert sorted(codes) == ["0", "1", "2", "3", "4"]
    assert codes["1"].startswith("PERIME")
    assert codes["4"].startswith("HORS PERIMETRE")


# -------------------------------------------------- l epreuve POSITIVE


def test_la_surface_en_service_est_CONFORME(tmp_path):
    man = _manifeste(
        tmp_path,
        [
            "artifacts/detailed-evidence-report.pdf",
            "artifacts/evidence-pack-248-original.zip",
            "artifacts/evidence-pack-248-original.zip.jws",
            "artifacts/executive-report.pdf",
            "data/coverage.json",
            "data/integrations.json",
            "data/observations.json",
        ],
    )
    assert _lancer(_declaration(tmp_path), man) == CONFORME


# ------------------------------------------- les CONTRE-EPREUVES, une par cause


def test_un_objet_hors_perimetre_sort_en_4_et_PAS_en_1(tmp_path):
    """🔴 La cause la plus grave gagne : hors perimetre, pas perime."""
    man = _manifeste(
        tmp_path,
        ["data/coverage.json", "interne/notes-client.json"],
        genere_on="2020-01-01",  # perime AUSSI, et pourtant 4 doit sortir
    )
    assert _lancer(_declaration(tmp_path), man) == HORS_PERIMETRE


def test_un_prefixe_de_NOM_ne_couvre_pas_un_voisin(tmp_path):
    """`data/` ne doit jamais couvrir `database-interne.json`."""
    man = _manifeste(tmp_path, ["database-interne.json"])
    assert _lancer(_declaration(tmp_path), man) == HORS_PERIMETRE


def test_un_chemin_SANS_slash_final_n_est_PAS_un_prefixe(tmp_path):
    """🔴 Le cas qui rend la regle du `/` DISCRIMINANTE, et il manquait.

    Ma premiere version eprouvait `data/` contre `database-interne.json` : le
    refus tenait meme sans la regle, parce que la chaine ne commence pas par
    `data/`. La mutation « retirer l exigence du slash » restait donc MUETTE.

    Le vrai danger est un chemin declare SANS slash : `data` couvrirait alors
    `database-interne.json` par simple prefixe de nom. Ici, `data` ne couvre
    donc meme pas `data/coverage.json` -- un dossier se declare avec son
    slash, ou ne se declare pas.
    """
    decl = _declaration(
        tmp_path, publiable=[{"objet": "donnees", "chemin": "data"}]
    )
    man = _manifeste(tmp_path, ["database-interne.json"])
    assert _lancer(decl, man) == HORS_PERIMETRE
    man2 = _manifeste(tmp_path, ["data/coverage.json"])
    assert _lancer(decl, man2) == HORS_PERIMETRE


def test_une_surface_PERIMEE_sort_en_1(tmp_path):
    man = _manifeste(tmp_path, ["data/coverage.json"], genere_on="2026-10-01")
    assert _lancer(_declaration(tmp_path), man) == PERIME


def test_la_borne_de_fraicheur_est_INCLUSIVE_au_jour_pres(tmp_path):
    """30 jours pile est encore conforme ; 31 ne l est plus."""
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    man30 = _manifeste(tmp_path / "a", ["data/coverage.json"], genere_on="2026-11-04")
    man31 = _manifeste(tmp_path / "b", ["data/coverage.json"], genere_on="2026-11-03")
    assert _lancer(_declaration(tmp_path), man30) == CONFORME
    assert _lancer(_declaration(tmp_path), man31) == PERIME


def test_une_surface_SANS_borne_de_fraicheur_est_REFUSEE(tmp_path):
    """🔴 Sans borne, une surface est indefiniment presentable."""
    man = _manifeste(tmp_path, ["data/coverage.json"])
    decl = _declaration(tmp_path, actualisation={"declare_le": "generated_on"})
    assert _lancer(decl, man) == USAGE


def test_un_perimetre_VIDE_est_un_REFUS_jamais_un_accord(tmp_path):
    man = _manifeste(tmp_path, ["data/coverage.json"])
    assert _lancer(_declaration(tmp_path, publiable=[]), man) == USAGE


@pytest.mark.parametrize("joker", ["*", "/", "**"])
def test_un_joker_qui_ouvre_tout_est_REFUSE(tmp_path, joker):
    man = _manifeste(tmp_path, ["data/coverage.json"])
    decl = _declaration(tmp_path, publiable=[{"objet": "tout", "chemin": joker}])
    assert _lancer(decl, man) == USAGE


def test_un_contrat_de_forme_inconnu_est_REFUSE(tmp_path):
    man = _manifeste(tmp_path, ["data/coverage.json"])
    assert _lancer(_declaration(tmp_path, format="neomundi.inventee-9"), man) == USAGE


def test_un_contrat_de_forme_SANS_version_est_REFUSE(tmp_path):
    man = _manifeste(tmp_path, ["data/coverage.json"])
    assert _lancer(_declaration(tmp_path, format="neomundi.restitution"), man) == USAGE


def test_un_champ_INCONNU_dans_la_declaration_est_REFUSE(tmp_path):
    """🔴 Un champ de plus est un champ que personne ne verifie."""
    man = _manifeste(tmp_path, ["data/coverage.json"])
    decl = _declaration(tmp_path, bonus="quelque chose que nul ne lit")
    assert _lancer(decl, man) == USAGE


def test_une_declaration_INCOMPLETE_est_REFUSEE(tmp_path):
    man = _manifeste(tmp_path, ["data/coverage.json"])
    assert _lancer(_declaration(tmp_path, provenance=_ABSENT), man) == USAGE


def test_un_degre_de_provenance_HORS_DOMAINE_est_REFUSE(tmp_path):
    man = _manifeste(tmp_path, ["data/coverage.json"])
    decl = _declaration(tmp_path, provenance={"degre": "verifiable_par_un_tiers"})
    assert _lancer(decl, man) == USAGE


def test_une_provenance_PRIVEE_sans_limite_declaree_est_REFUSEE(tmp_path):
    """🔴 Un tiers lirait un identifiant qu il ne peut pas resoudre."""
    man = _manifeste(tmp_path, ["data/coverage.json"])
    decl = _declaration(tmp_path, provenance={"degre": "resolvable_en_prive"})
    assert _lancer(decl, man) == USAGE


def test_une_provenance_PRIVEE_AVEC_limite_declaree_est_ACCEPTEE(tmp_path):
    """La contre-epreuve de la precedente : c est la LIMITE qui sauve, pas le degre."""
    man = _manifeste(tmp_path, ["data/coverage.json"])
    decl = _declaration(
        tmp_path,
        provenance={
            "degre": "resolvable_en_prive",
            "limite_declaree": "la revision citee vit dans un depot prive",
        },
    )
    assert _lancer(decl, man) == CONFORME


# ------------------------------------------------- NON TESTE, et la date


def test_une_surface_INJOIGNABLE_rend_NON_TESTE_et_pas_un_echec(tmp_path):
    """🔴 Compter une absence comme un refus ferait croire a un ecart."""
    man = _manifeste(tmp_path, ["data/coverage.json"])
    assert _lancer(tmp_path / "jamais-ecrite.json", man) == NON_TESTE


def test_un_manifeste_sans_date_lisible_est_REFUSE(tmp_path):
    p = tmp_path / "man.json"
    p.write_text(json.dumps({"files": [{"file": "data/coverage.json"}]}), encoding="utf-8")
    assert _lancer(_declaration(tmp_path), p) == USAGE


def test_la_date_de_lecture_est_OBLIGATOIRE():
    """🔴 Un controle qui lirait l horloge deviendrait rouge a minuit."""
    acheve = subprocess.run(
        [sys.executable, str(CONTROLE), "--declaration", "x", "--manifeste", "y"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert acheve.returncode != 0
    assert "--a-la-date" in acheve.stderr


def test_le_controle_n_appelle_JAMAIS_l_horloge():
    """La garde qui empeche la regression : aucun appel a l horloge.

    🔴 MESUREE SUR L ARBRE SYNTAXIQUE, pas sur le texte. Ma premiere version
    cherchait `date.today()` dans les octets du fichier et echouait sur sa
    PROPRE docstring, qui explique pourquoi l horloge est interdite. Un
    controle de texte sur du code compte les commentaires -- defaut deja paye
    deux fois dans cette maison.
    """
    arbre = ast.parse(CONTROLE.read_text(encoding="utf-8"))
    appels = [
        n.func.attr
        for n in ast.walk(arbre)
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
    ]
    assert "today" not in appels
    assert "now" not in appels


def test_le_controle_ne_recalcule_AUCUNE_empreinte():
    """🔴 Aucune duplication : la verification des octets vit du cote publiant.

    Un `hashlib` importe ici signifierait que ce controle a commence a refaire
    le travail de `test_demo_publique.py`, et deux verites naitraient sur la
    meme question. ⚠ Mesure sur les IMPORTS, pas sur le texte : la docstring
    du controle nomme `hashlib` pour dire qu il ne s en sert pas.
    """
    arbre = ast.parse(CONTROLE.read_text(encoding="utf-8"))
    importes = set()
    for n in ast.walk(arbre):
        if isinstance(n, ast.Import):
            importes.update(a.name.split(".")[0] for a in n.names)
        elif isinstance(n, ast.ImportFrom) and n.module:
            importes.add(n.module.split(".")[0])
    assert "hashlib" not in importes
    assert importes == {"__future__", "argparse", "json", "datetime", "pathlib", "sys"}, (
        "dependances du controle : " + repr(sorted(importes))
    )
