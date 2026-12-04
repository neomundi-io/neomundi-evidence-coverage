"""Les neuf epreuves du mode `--reference` de `reconcilier_contrat_l3.py`.

## Ce que ce fichier eprouve, et pourquoi il existe

Le 2026-12-03 a 20:29:37Z, le lot `B3` a change
`neomundi.evidence.dossier-1.schema.json` dans le depot d autorite. La copie de
ce depot a porte une premisse REFUTEE pendant **26 min 36 s**, jusqu a la
reconciliation de 20:56:13Z -- conduite parce qu une session travaillait au
meme moment. **Aucun controle ne l a signalee**, et c est le defaut que le mode
`--reference` ferme.

🔴 **Chaque epreuve ci-dessous nomme le code de sortie qu elle exige, et
plusieurs sont des CONTRE-epreuves : elles passent si et seulement si le
controle REFUSE.** Un critere dont la contre-epreuve reussit ne garde rien.

🔴 **Le cas historique est rejoue a l identique** : `41775ebf...` (la copie
d avant 20:56) confrontee a `312c6ccc...` (l autorite apres `B3`) doit rendre
`1`, en nommant les deux empreintes.

## La limite que ces epreuves NE levent PAS

Aucune ne demontre qu une reference ne peut pas etre forgee. Sans racine de
confiance, une substitution deliberee et coherente reste indetectable --
seule une substitution d AUTORITE DECLAREE est refusee. C est consigne comme
limite ouverte, et non comme propriete acquise.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[1]
SCRIPT = RACINE / "scripts" / "reconcilier_contrat_l3.py"
PROVENANCE = RACINE / "contrat-l3" / "PROVENANCE.json"

AUTORITE = "neomundi-io/neomundi-evidence-dossiers"
TYPE_DECLARATION = "https://in-toto.io/Statement/v1"

#: Le couple historique, releve le 2026-12-03.
EMPREINTE_AVANT_B3 = "41775ebf148ef7dd888b12037c5c36b3923812ca4e1e34279058f8d5804cac37"


def _provenance() -> dict:
    return json.loads(PROVENANCE.read_text(encoding="utf-8"))


def _artefact() -> dict:
    artefacts = _provenance()["artefacts"]
    assert artefacts, "la provenance ne declare aucun artefact"
    return artefacts[0]


def _declaration(
    *,
    empreinte: str | None = None,
    nom: str | None = None,
    autorite: str = AUTORITE,
    type_declaration: str = TYPE_DECLARATION,
    commit: str | None = None,
    sujets: list | None = None,
) -> dict:
    artefact = _artefact()
    if sujets is None:
        sujets = [
            {
                "name": nom if nom is not None else str(artefact["chemin_source"]),
                "digest": {
                    "sha256": empreinte
                    if empreinte is not None
                    else str(artefact["sha256"])
                },
                "annotations": {"contrat": "neomundi.evidence.dossier/1"},
            }
        ]
    return {
        "_type": type_declaration,
        "subject": sujets,
        "predicateType": "https://neomundi.io/attestations/contract-digest/v1",
        "predicate": {
            "autorite": autorite,
            "commit": commit
            if commit is not None
            else str(_provenance()["source"]["commit"]),
        },
    }


def _lancer(reference: Path | str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPT), "--reference", str(reference)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(RACINE),
        check=False,
    )


def _ecrire(dossier: Path, declaration: dict, nom: str = "EMPREINTES.intoto.json") -> Path:
    chemin = dossier / nom
    chemin.write_text(json.dumps(declaration, indent=2), encoding="utf-8")
    return chemin


# --------------------------------------------------------------- 1. conforme
def test_01_contrat_conforme_rend_zero(tmp_path: Path) -> None:
    """La copie concorde avec l empreinte amont : code 0."""
    acheve = _lancer(_ecrire(tmp_path, _declaration()))
    assert acheve.returncode == 0, acheve.stdout + acheve.stderr
    assert "[A JOUR]" in acheve.stdout


# -------------------------------------------------------------- 2. divergent
def test_02_contrat_divergent_rend_un_et_nomme_les_deux_empreintes(tmp_path: Path) -> None:
    """CONTRE-EPREUVE. L amont a bouge : code 1, et les deux empreintes nommees."""
    autre = "0" * 64
    acheve = _lancer(_ecrire(tmp_path, _declaration(empreinte=autre)))
    assert acheve.returncode == 1, acheve.stdout
    assert "[EN RETARD]" in acheve.stdout
    assert autre in acheve.stdout
    assert str(_artefact()["sha256"]) in acheve.stdout


def test_02bis_le_cas_historique_du_3_decembre(tmp_path: Path) -> None:
    """🔴 Le cas REEL : la copie d avant 20:56 contre l autorite apres B3.

    L empreinte courante de la copie est celle d APRES reconciliation. On
    reconstitue donc l etat d avant en declarant l empreinte historique comme
    celle de l amont : le controle doit rendre `1` plutot qu un accord.
    """
    courante = str(_artefact()["sha256"])
    if courante == EMPREINTE_AVANT_B3:
        pytest.skip("la copie est revenue a son etat d avant B3 : cas sans objet")
    acheve = _lancer(_ecrire(tmp_path, _declaration(empreinte=EMPREINTE_AVANT_B3)))
    assert acheve.returncode == 1, acheve.stdout
    assert EMPREINTE_AVANT_B3 in acheve.stdout
    assert courante in acheve.stdout


# --------------------------------------------------------- 3. empreinte absente
def test_03_contrat_non_couvert_rend_non_teste(tmp_path: Path) -> None:
    """CONTRE-EPREUVE. Une reference qui ne nomme pas notre contrat : code 3."""
    acheve = _lancer(_ecrire(tmp_path, _declaration(nom="schemas/un-autre.json")))
    assert acheve.returncode == 3, acheve.stdout
    assert "[NON TESTE]" in acheve.stdout
    assert "n est pas un accord" in acheve.stdout.lower()


# ------------------------------------------------------- 4. empreinte incorrecte
@pytest.mark.parametrize("valeur", ["pas-une-empreinte", "", "a" * 63, "a" * 65, None, 42])
def test_04_empreinte_malformee_est_refusee(tmp_path: Path, valeur: object) -> None:
    """CONTRE-EPREUVE. Tout ce qui n est pas un sha256 de 64 caracteres est refuse."""
    declaration = _declaration()
    declaration["subject"][0]["digest"]["sha256"] = valeur
    acheve = _lancer(_ecrire(tmp_path, declaration))
    assert acheve.returncode == 3, acheve.stdout
    assert "[REFUS]" in acheve.stdout
    assert "malformee" in acheve.stdout


# --------------------------------------------------------- 5. reference perimee
def test_05_etiquette_perimee_rend_quatre(tmp_path: Path) -> None:
    """Copies INTACTES mais commit amont different : code 4, jamais 0."""
    acheve = _lancer(_ecrire(tmp_path, _declaration(commit="b" * 40)))
    assert acheve.returncode == 4, acheve.stdout
    assert "[ETIQUETTE PERIMEE]" in acheve.stdout


def test_05bis_commit_amont_inexploitable_ne_rend_pas_quatre(tmp_path: Path) -> None:
    """Un commit absent ou tronque n est NI un accord NI une peremption."""
    acheve = _lancer(_ecrire(tmp_path, _declaration(commit="court")))
    assert acheve.returncode == 0, acheve.stdout
    assert "n est pas JUGEABLE" in acheve.stdout


# ------------------------------------------------------- 6. source indisponible
def test_06_reference_introuvable_rend_non_teste(tmp_path: Path) -> None:
    """CONTRE-EPREUVE. Reference absente : code 3, jamais un accord."""
    acheve = _lancer(tmp_path / "jamais-ecrite.json")
    assert acheve.returncode == 3, acheve.stdout
    assert "[NON TESTE]" in acheve.stdout


# ----------------------------------------------------- 7. acces prive refuse
def test_07_reference_illisible_rend_non_teste(tmp_path: Path) -> None:
    """CONTRE-EPREUVE. Une reference presente mais illisible -- acces refuse,
    contenu tronque, reponse d un portail d authentification -- rend 3."""
    chemin = tmp_path / "EMPREINTES.intoto.json"
    chemin.write_text("<html>401 Unauthorized</html>", encoding="utf-8")
    acheve = _lancer(chemin)
    assert acheve.returncode == 3, acheve.stdout
    assert "[NON TESTE]" in acheve.stdout
    assert "illisible" in acheve.stdout


# --------------------------------------------- 8. substitution de reference
def test_08_autorite_substituee_est_refusee(tmp_path: Path) -> None:
    """CONTRE-EPREUVE. Une reference coherente mais d une AUTRE autorite est refusee."""
    acheve = _lancer(_ecrire(tmp_path, _declaration(autorite="quelqu-un-dautre/depot")))
    assert acheve.returncode == 3, acheve.stdout
    assert "[REFUS]" in acheve.stdout
    assert "substitution d autorite" in acheve.stdout


def test_08bis_type_de_declaration_substitue_est_refuse(tmp_path: Path) -> None:
    """CONTRE-EPREUVE. Un document qui n est pas un in-toto Statement est refuse."""
    acheve = _lancer(_ecrire(tmp_path, _declaration(type_declaration="https://exemple/autre")))
    assert acheve.returncode == 3, acheve.stdout
    assert "[REFUS]" in acheve.stdout


def test_08ter_perimetre_vide_est_refuse(tmp_path: Path) -> None:
    """CONTRE-EPREUVE. 🔴 Le defaut `0/0 accounted for` : zero sujet n est pas un accord."""
    acheve = _lancer(_ecrire(tmp_path, _declaration(sujets=[])))
    assert acheve.returncode == 3, acheve.stdout
    assert "[REFUS]" in acheve.stdout
    assert "perimetre vide" in acheve.stdout


def test_08quater_reference_dans_ce_depot_est_refusee() -> None:
    """🔴 L EXIGENCE DU 2026-12-03, et c est la contre-epreuve qui compte le plus.

    Une empreinte modifiable par le MEME commit que la copie ne protege rien.
    Le fichier vise ici existe et est parfaitement valide -- il est refuse
    uniquement parce qu il vit dans ce depot.
    """
    acheve = _lancer(PROVENANCE)
    assert acheve.returncode == 3, acheve.stdout
    assert "[REFUS]" in acheve.stdout
    assert "vit DANS ce depot" in acheve.stdout


def test_08quinquies_une_reference_NON_SUIVIE_dans_l_espace_de_travail_est_ACCEPTEE(
    tmp_path: Path,
) -> None:
    """🔴 LE CAS QUE LA CI A TROUVE, et que mon garde refusait a tort.

    L execution `47281650720` du 2026-12-04 a tire la declaration depuis GHCR
    vers `amont/` -- **dans l espace de travail**, parce que c est la que
    `actions/checkout` place le depot. Le garde testait l appartenance au
    REPERTOIRE, et il a donc refuse une reference legitime : `[REFUS] ... vit
    DANS ce depot`, code 3.

    ⚠ Un garde qui refuse dans le cas NORMAL finit desarme. La bonne question
    n est pas « ou est ce fichier ? » mais « un commit de ce depot peut-il le
    changer ? » -- et un fichier NON SUIVI par git ne peut pas.

    Cette epreuve reproduit la condition exacte : un fichier valide, **dans
    l arbre de travail**, **non suivi**. Il doit etre ACCEPTE.
    """
    amont = RACINE / "amont-epreuve"
    amont.mkdir(exist_ok=True)
    chemin = amont / "EMPREINTES.intoto.json"
    try:
        chemin.write_text(json.dumps(_declaration(), indent=2), encoding="utf-8")
        suivi = subprocess.run(
            ["git", "-C", str(RACINE), "ls-files", "--error-unmatch", "amont-epreuve/EMPREINTES.intoto.json"],
            capture_output=True, check=False,
        )
        assert suivi.returncode != 0, "l epreuve exige un fichier NON SUIVI"
        acheve = _lancer(chemin)
        assert acheve.returncode == 0, acheve.stdout + acheve.stderr
        assert "[A JOUR]" in acheve.stdout
    finally:
        chemin.unlink(missing_ok=True)
        amont.rmdir()


def test_08sexies_sans_git_le_garde_REFUSE_au_lieu_de_supposer(monkeypatch) -> None:
    """🔴 CONTRE-EPREUVE ajoutee parce que la mutation P3 n etait PAS discriminante.

    La branche « git indisponible » existait et aucune epreuve ne la touchait :
    inverser son verdict -- accorder au lieu de refuser -- laissait la suite
    verte. C est le meme defaut que `N3` cote autorite : un garde sans epreuve
    ne garde rien.

    🔴 La regle est celle de la maison : en cas de doute, on REFUSE. Un refus se
    corrige ; un accord accorde a tort ne se voit pas.
    """
    import importlib.util

    specification = importlib.util.spec_from_file_location("reconciliateur", SCRIPT)
    assert specification and specification.loader
    module = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(module)

    def refuser_tout_appel(*args: object, **kwargs: object) -> None:
        raise OSError("git indisponible")

    monkeypatch.setattr(module.subprocess, "run", refuser_tout_appel)

    dans_l_arbre = module.RACINE / "contrat-l3" / "PROVENANCE.json"
    assert module._reference_est_suivie_par_git(dans_l_arbre) is True, (
        "sans git, un chemin de l arbre doit etre tenu pour SUIVI -- donc refuse"
    )
    assert module._reference_est_independante(dans_l_arbre) is False

    # ⚠ Hors de l arbre, aucun commit d ici ne peut atteindre le fichier :
    # le verdict ne depend pas de git, et il reste un accord.
    hors_arbre = module.RACINE.parent / "ailleurs" / "EMPREINTES.intoto.json"
    assert module._reference_est_suivie_par_git(hors_arbre) is False
    assert module._reference_est_independante(hors_arbre) is True


# ------------------------------- 9. evolution du contrat sans commit consommateur
def test_09_aucun_commit_de_ce_depot_n_est_necessaire(tmp_path: Path) -> None:
    """🔴 Le defaut de DECLENCHEMENT, eprouve.

    Le controle rend `1` alors qu AUCUN fichier de ce depot n a change : seule
    la reference amont a bouge. C est exactement ce que le declencheur `paths`
    du SDK ne voyait pas -- « la production a derive sur les DEUX contrats et
    rien n est passe au rouge ».
    """
    avant = subprocess.run(
        ["git", "-C", str(RACINE), "status", "--porcelain"],
        capture_output=True, text=True, check=False,
    ).stdout
    acheve = _lancer(_ecrire(tmp_path, _declaration(empreinte="c" * 64)))
    apres = subprocess.run(
        ["git", "-C", str(RACINE), "status", "--porcelain"],
        capture_output=True, text=True, check=False,
    ).stdout
    assert acheve.returncode == 1, acheve.stdout
    assert avant == apres, "le controle ne doit RIEN modifier dans ce depot"


# ------------------------------------------------------------ gardes d usage
def test_10_les_deux_modes_sont_exclusifs() -> None:
    """Ni zero ni deux sources : le script refuse l ambiguite."""
    sans = subprocess.run(
        [sys.executable, str(SCRIPT)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        cwd=str(RACINE), check=False,
    )
    assert sans.returncode == 2, sans.stderr
    deux = subprocess.run(
        [sys.executable, str(SCRIPT), "--source", ".", "--reference", "x.json"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        cwd=str(RACINE), check=False,
    )
    assert deux.returncode == 2, deux.stderr


def test_11_actualiser_l_etiquette_est_refuse_en_mode_reference(tmp_path: Path) -> None:
    """🔴 On ne rafraichit pas une etiquette contre un commit non verifiable."""
    chemin = _ecrire(tmp_path, _declaration(commit="d" * 40))
    acheve = subprocess.run(
        [sys.executable, str(SCRIPT), "--reference", str(chemin), "--actualiser-l-etiquette"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        cwd=str(RACINE), check=False,
    )
    assert acheve.returncode == 3, acheve.stdout
    assert "[REFUS]" in acheve.stdout
