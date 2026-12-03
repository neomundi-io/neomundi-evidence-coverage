"""La copie de la matrice des topologies : intacte, lue, et jamais redefinie.

⚠ Les assertions portent sur des **proprietes**, pas sur des totaux figes. Le
nombre de topologies augmentera, et figer 34 ferait rougir la suite a chaque
topologie ajoutee -- c est-a-dire a chaque progres. Les seuls nombres figes sont
ceux dont le CHANGEMENT est l information.
"""

from __future__ import annotations

import ast
import json
from pathlib import Path

import pytest

from neomundi_coverage.registre_capacites import charger as charger_registre
from neomundi_coverage.topologies import (
    FACETTE_DE_VERIFICATION_AUTONOME,
    FACETTE_GELEE,
    MatriceRefusee,
    charger,
)

RACINE = Path(__file__).resolve().parents[1]
COPIE = RACINE / "matrice-topologies"
RACINE_SRC = RACINE / "src" / "neomundi_coverage"


@pytest.fixture(scope="module")
def matrice():
    return charger()


def test_la_copie_est_intacte_et_lisible(matrice) -> None:
    assert matrice.matrice_version
    assert len(matrice.commit_source) == 40
    assert len(matrice.topologies) >= 30
    assert len(matrice.integrations) >= 10
    # 🔴 Trois artefacts, et les trois sont exiges : sans le schema les domaines
    # seraient retapes, sans le contrat les refus ne seraient pas eprouves.
    assert set(matrice.empreintes) == {
        "topologies.json",
        "neomundi.topologies-1.schema.json",
        "neomundi.topologies-raccord-1.contrat.json",
    }


def test_les_domaines_fermes_sont_LUS_du_schema_copie(matrice) -> None:
    """🔴 C est la lecon `EVPACK-028`, deja payee par le contrat L3 ici meme."""
    schema = json.loads(
        (COPIE / "neomundi.topologies-1.schema.json").read_text(encoding="utf-8")
    )
    topologie = schema["$defs"]["topologie"]["properties"]
    assert matrice.domaines.etats == tuple(
        topologie["etat_de_qualification"]["properties"]["etat"]["enum"]
    )
    assert matrice.domaines.roles == tuple(
        topologie["references"]["properties"]["role"]["enum"]
    )
    assert matrice.domaines.etats_de_preuve == tuple(schema["$defs"]["etat_de_preuve"]["enum"])
    assert matrice.domaines.facettes_de_preuve == tuple(topologie["preuves"]["required"])
    assert FACETTE_GELEE in matrice.domaines.facettes_de_preuve


def test_une_empreinte_qui_ne_correspond_PAS_fait_refuser(tmp_path: Path) -> None:
    """🔴 Interpreter d abord, ce serait faire confiance a des octets dont on n a
    pas etabli qu ils sont les bons."""
    import shutil

    altere = tmp_path / "matrice-topologies"
    shutil.copytree(COPIE, altere)
    cible = altere / "topologies.json"
    charge = json.loads(cible.read_text(encoding="utf-8"))
    charge["matrice_version"] = "2099-01-01"
    cible.write_text(json.dumps(charge, ensure_ascii=False), encoding="utf-8")

    with pytest.raises(MatriceRefusee) as leve:
        charger(altere)
    assert "empreinte declaree" in str(leve.value)


def test_un_schema_SANS_ses_domaines_fait_refuser(tmp_path: Path) -> None:
    """⚠ Un domaine vide laisserait tout passer, et le chargement passerait en
    ne mesurant RIEN."""
    import hashlib
    import shutil

    altere = tmp_path / "matrice-topologies"
    shutil.copytree(COPIE, altere)
    cible = altere / "neomundi.topologies-1.schema.json"
    charge = json.loads(cible.read_text(encoding="utf-8"))
    del charge["$defs"]["etat_de_preuve"]
    octets = json.dumps(charge, ensure_ascii=False).encode("utf-8")
    cible.write_bytes(octets)

    fiche_chemin = altere / "PROVENANCE.json"
    fiche = json.loads(fiche_chemin.read_text(encoding="utf-8"))
    for artefact in fiche["artefacts"]:
        if artefact["fichier"] == cible.name:
            artefact["sha256"] = hashlib.sha256(octets).hexdigest()
            artefact["octets"] = len(octets)
    fiche_chemin.write_text(json.dumps(fiche, ensure_ascii=False), encoding="utf-8")

    with pytest.raises(MatriceRefusee) as leve:
        charger(altere)
    assert "ne resout pas dans le schema" in str(leve.value)


def test_une_topologie_inconnue_est_REFUSEE_en_la_nommant(matrice) -> None:
    """🔴 Une topologie inconnue n est PAS une topologie sans couverture : c est
    une question sans objet, et les confondre rendrait un zero qui a l air d un
    resultat."""
    with pytest.raises(MatriceRefusee) as leve:
        matrice.topologie("TOPO-QUI-N-EXISTE-PAS")
    message = str(leve.value)
    assert "TOPO-QUI-N-EXISTE-PAS" in message
    assert "sans objet" in message


def test_AUCUN_module_ne_RETAPE_un_etat_de_topologie(matrice) -> None:
    """🔴 Le domaine vit dans le schema copie. Le retaper ici le ferait diverger.

    ⚠ Le controle porte sur l arbre syntaxique, pas sur le texte brut : un
    module garde le droit de RACONTER un etat en docstring ou en commentaire.
    Ce qui est interdit, c est de le **rejouer** -- l ecrire comme une chaine
    que le code evalue. Un garde-fou qui crie a tort finit desarme.

    ⚠ `jointure.py` est EXCLU et c est assume : il compare explicitement
    `role`, `niveau_de_preuve` et les etats de facette pour deriver un palier.
    Ces comparaisons SONT la regle de derivation, et les remplacer par des
    indices dans le domaine lu rendrait le code illisible sans rien gagner. Le
    module declare ce choix dans sa docstring.
    """
    interdits = set(matrice.domaines.etats)
    fautes: list[str] = []
    for module in sorted(RACINE_SRC.rglob("*.py")):
        if module.name == "jointure.py":
            continue
        arbre = ast.parse(module.read_text(encoding="utf-8"), filename=str(module))
        docstrings: set[int] = set()
        for noeud in ast.walk(arbre):
            if isinstance(
                noeud, ast.Module | ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef
            ):
                corps = getattr(noeud, "body", None)
                if (
                    corps
                    and isinstance(corps[0], ast.Expr)
                    and isinstance(corps[0].value, ast.Constant)
                    and isinstance(corps[0].value.value, str)
                ):
                    docstrings.add(id(corps[0].value))
        fautes += [
            f"{module.name} ligne {noeud.lineno} : {noeud.value!r}"
            for noeud in ast.walk(arbre)
            if isinstance(noeud, ast.Constant)
            and isinstance(noeud.value, str)
            and id(noeud) not in docstrings
            and noeud.value in interdits
        ]
    assert not fautes, fautes


def test_la_provenance_NOMME_la_derive_au_lieu_de_la_supposer_absente() -> None:
    fiche = json.loads((COPIE / "PROVENANCE.json").read_text(encoding="utf-8"))
    limites = " ".join(fiche["limites"])
    assert "COPIE, pas un lien vif" in limites
    assert "operation" in limites and "HUMAINE" in limites
    assert fiche["source"]["visibilite"] == "prive"
    # 🔴 La porte des phases est tenue A LA SOURCE, une seule fois.
    assert "A LA SOURCE" in fiche["ou_la_porte_est_tenue"]


def test_toutes_les_capacites_citees_existent_au_registre(matrice) -> None:
    """🔴 La porte de version : joindre sur un identifiant qui n existe plus
    rendrait un resultat qui a l air d un resultat."""
    registre = charger_registre()
    assert matrice.capacites_citees <= registre.toutes
    assert not (matrice.capacites_citees & registre.sans_temoin)


def test_une_verification_autonome_DEMONTREE_vient_de_la_MATRICE(matrice) -> None:
    """🔴 MIS A JOUR le 2026-12-03, AVEC la preuve -- et non supprime.

    ⚠ CE TEST ETAIT LE QUATRIEME ENDROIT a affirmer qu aucune topologie ne
    declare une verification autonome -- apres le chargeur de la matrice, le
    test du registre et un pas de sa CI. Une affirmation d ETAT DU MONDE se
    propage a chaque consommateur, et chacun doit etre retrouve le jour ou le
    monde change. Une RELATION ne se propage pas ainsi : elle reste vraie.

    🔴 Ce que ce depot a le droit de verifier, et ce qu il n a pas le droit de
    faire. Il CONSOMME la matrice : il ne redefinit pas son etat. Ce test
    n exige donc pas qu une topologie soit qualifiee -- ce serait redefinir
    l autorite -- mais que toute qualification vienne de la MATRICE et y soit
    adossee a son relevé.
    """
    for topologie in matrice.topologies:
        if topologie.preuves[FACETTE_DE_VERIFICATION_AUTONOME] != "demontre":
            continue
        # 🔴 La matrice copiee porte le relevé : sans lui, la facette serait de
        # la prose, et ce chargeur accepterait une promesse.
        references = topologie.brut["references"]
        assert references.get("verification_rgc"), topologie.identifiant
        assert references["verification_rgc"].get("criteres"), topologie.identifiant
        # ⚠ Et les deux facettes que la MEME epreuve etablit doivent suivre.
        for facette in ("integrite", "authenticite"):
            assert topologie.preuves[facette] == "demontre", (
                topologie.identifiant,
                facette,
            )
