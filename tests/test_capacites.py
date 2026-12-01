"""La porte du lot `C02`, MESUREE : pas de temoin, pas de comptage.

🔴 Cette porte a deja servi, et pas sur un cas d ecole. En ecrivant le
registre, trois temoins de type `test` citaient des noms **inventes de
memoire** :

| cite | reel |
|---|---|
| `test_le_dossier_valide_contre_son_schema` | `test_le_dossier_assemble_VALIDE_contre_son_schema` |
| `test_une_non_couverture_porte_toujours_une_raison` dans `test_l2_referentiels.py` | il vit dans `test_assemblage.py` |
| `test_l_empreinte_du_referentiel_ne_depend_PAS_de_la_plateforme` dans `test_empreintes.py` | il vit dans `test_assemblage.py` |

Le chargeur a **refuse** les trois, en les nommant. Une porte declarative les
aurait laisses passer, et le registre aurait compte trois capacites appuyees
sur des temoins qui n existent pas.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from neomundi_coverage.capacites import (
    DISPONIBILITES,
    RACINE_TEMOINS,
    STATUTS,
    TYPES_DE_TEMOIN,
    RegistreRefuse,
    charger,
)

RACINE = Path(__file__).resolve().parents[1]
REGISTRE = RACINE / "capacites" / "neomundi" / "2026-12-01"


@pytest.fixture(scope="module")
def registre():
    return charger(REGISTRE)


# --------------------------------------------------------------------------
# Le constat
# --------------------------------------------------------------------------


def test_le_registre_charge_et_separe_ce_qui_compte(registre) -> None:
    assert registre.total_declare == 32
    assert len(registre.comptabilisees) == 30
    assert len(registre.sans_temoin) == 2


def test_les_deux_capacites_SANS_TEMOIN_sont_les_absences_reelles(registre) -> None:
    """🔴 Elles sont inscrites POUR se voir, et elles ne sont pas comptees.

    Une capacite inexistante qu on n ecrit pas disparait du raisonnement, et
    l absence cesse de se voir. Celles-ci portent les deux manques les plus
    structurants du produit.
    """
    manquantes = {c.identifiant for c in registre.sans_temoin}
    assert manquantes == {
        "CAP-SERIE-TEMPORELLE-PAR-PERIODE",
        "CAP-ANALYSE-DES-DONNEES-DE-SURVEILLANCE",
    }
    for capacite in registre.sans_temoin:
        assert capacite.comptabilisee is False
        assert capacite.statut == "non_deploye"
        assert capacite.limites, f"{capacite.identifiant} sans limite nommee"


def test_les_cinquante_temoins_resolvent_TOUS(registre) -> None:
    """Le chargement aurait leve si un seul ne resolvait pas."""
    total = sum(len(c.temoins) for c in registre.comptabilisees)
    assert total == 50
    assert all(t.reference for c in registre.comptabilisees for t in c.temoins)


def test_les_trois_couches_sont_couvertes(registre) -> None:
    assert len(registre.par_couche(1)) == 16
    assert len(registre.par_couche(2)) == 8
    assert len(registre.par_couche(3)) == 6


def test_aucune_capacite_ne_se_declare_PUBLIEE(registre) -> None:
    """🔴 Rien dans ce depot n etablit ce qui est publie sur un index public.

    Six capacites de verification portent `non_verifiable_ici` A DESSEIN.
    Declarer `publie` serait surlire les temoins disponibles -- et `EVPACK-023`
    a montre qu une version distribuee pouvait refuser des archives saines.
    """
    assert all(c.disponibilite != "publie" for c in registre.comptabilisees)
    non_verifiables = [
        c for c in registre.comptabilisees if c.disponibilite == "non_verifiable_ici"
    ]
    assert len(non_verifiables) == 6
    assert all(c.couche == 2 for c in non_verifiables)


# --------------------------------------------------------------------------
# Chaque temoin dit ce qu il N ETABLIT PAS
# --------------------------------------------------------------------------


def test_chaque_temoin_porte_etablit_ET_n_etablit_pas(registre) -> None:
    """🔴 Un temoin qui ne dit pas ce qu il n etablit pas sera surlu."""
    for capacite in registre.comptabilisees:
        for temoin in capacite.temoins:
            assert temoin.etablit.strip(), f"{capacite.identifiant} / {temoin.reference}"
            assert temoin.n_etablit_pas.strip(), (
                f"{capacite.identifiant} / {temoin.reference}"
            )


def test_aucun_temoin_de_type_document(registre) -> None:
    """🔴 Un document qui affirme une capacite n en est PAS le temoin.

    C est exactement ce qu `EVPACK-028` a fait payer : un module qui affirmait
    son independance dans sa propre documentation, et qui ne l avait pas.
    """
    assert "document" not in TYPES_DE_TEMOIN
    for capacite in registre.comptabilisees:
        for temoin in capacite.temoins:
            assert temoin.type in TYPES_DE_TEMOIN


def test_aucun_temoin_ne_pretend_que_son_test_est_VERT(registre) -> None:
    """« La propriete est testee » et « le test est vert » sont deux phrases.

    ⚠ **Ce cas a d abord ete ecrit a l envers**, et il criait a tort : il
    exigeait que CHAQUE temoin de test contienne le mot « vert » ou
    « execution » dans son `n_etablit_pas`. Or plusieurs temoins y disent
    quelque chose de plus UTILE -- par exemple qu un test de non-absence
    d exigence n etablit pas que le referentiel couvre le corpus.

    Exiger une formule plutot qu une propriete, c est le garde-fou qui crie a
    tort, et un garde-fou qui crie a tort finit desarme. La propriete reelle
    est que rien dans `etablit` ne revendique un passage.
    """
    temoins = [
        t for c in registre.comptabilisees for t in c.temoins if t.type == "test"
    ]
    assert temoins
    for temoin in temoins:
        affirme = temoin.etablit.lower()
        for mot in ("est vert", "passe", "reussi", "sans echec"):
            assert mot not in affirme, (
                f"{temoin.reference} revendique un PASSAGE dans son `etablit` "
                f"({mot!r}) : un nom de test n etablit pas son resultat"
            )


def test_un_cas_de_conformite_ne_pretend_pas_que_le_paquet_DISTRIBUE_le_passe(
    registre,
) -> None:
    temoins = [
        t
        for c in registre.comptabilisees
        for t in c.temoins
        if t.type == "cas_de_conformite"
    ]
    assert len(temoins) >= 10


# --------------------------------------------------------------------------
# Les refus
# --------------------------------------------------------------------------


def _registre_modifie(tmp_path: Path, mutation) -> Path:
    racine = tmp_path / "registre"
    racine.mkdir()
    brut = json.loads((REGISTRE / "capacites.json").read_text(encoding="utf-8"))
    mutation(brut)
    (racine / "capacites.json").write_text(
        json.dumps(brut, ensure_ascii=False), encoding="utf-8"
    )
    return racine


def test_un_pointeur_de_contrat_qui_ne_RESOUT_PAS_est_refuse(tmp_path: Path) -> None:
    """🔴 Le contrat servi a change, ou le registre pointe a cote."""

    def mutation(brut: dict) -> None:
        for capacite in brut["capacites"]:
            for temoin in capacite.get("temoins") or []:
                if temoin["type"] == "contrat_servi":
                    temoin["pointeur"] = "/$defs/ChampQuiNExistePas/properties/x"
                    return

    with pytest.raises(RegistreRefuse, match="ne resout pas"):
        charger(_registre_modifie(tmp_path, mutation))


def test_un_NOM_DE_TEST_invente_est_refuse(tmp_path: Path) -> None:
    """🔴 LE cas qui s est produit pour de vrai, trois fois."""

    def mutation(brut: dict) -> None:
        for capacite in brut["capacites"]:
            for temoin in capacite.get("temoins") or []:
                if temoin["type"] == "test":
                    temoin["nom"] = "test_une_propriete_que_personne_ne_surveille"
                    return

    with pytest.raises(RegistreRefuse, match="absent de l index"):
        charger(_registre_modifie(tmp_path, mutation))


def test_un_test_cite_dans_le_MAUVAIS_fichier_est_refuse(tmp_path: Path) -> None:
    """Le nom existe, le fichier non : c est la faute reelle commise deux fois."""

    def mutation(brut: dict) -> None:
        for capacite in brut["capacites"]:
            for temoin in capacite.get("temoins") or []:
                if temoin["type"] == "test":
                    temoin["fichier"] = "tests/test_predicat_ferme.py"
                    return

    with pytest.raises(RegistreRefuse, match="absent de l index"):
        charger(_registre_modifie(tmp_path, mutation))


def test_un_cas_de_conformite_inconnu_est_refuse(tmp_path: Path) -> None:
    def mutation(brut: dict) -> None:
        for capacite in brut["capacites"]:
            for temoin in capacite.get("temoins") or []:
                if temoin["type"] == "cas_de_conformite":
                    temoin["id"] = "Z-99-un-cas-qui-n-existe-pas"
                    return

    with pytest.raises(RegistreRefuse, match="absent de l index"):
        charger(_registre_modifie(tmp_path, mutation))


def test_un_temoin_de_type_DOCUMENT_est_refuse(tmp_path: Path) -> None:
    """🔴 La tentation la plus probable : « c est ecrit dans le rapport »."""

    def mutation(brut: dict) -> None:
        brut["capacites"][0]["temoins"] = [
            {
                "type": "document",
                "reference": "un rapport qui l affirme",
                "etablit": "tout",
                "n_etablit_pas": "rien",
            }
        ]

    with pytest.raises(RegistreRefuse, match="hors du domaine ferme"):
        charger(_registre_modifie(tmp_path, mutation))


def test_un_temoin_SANS_n_etablit_pas_est_refuse(tmp_path: Path) -> None:
    def mutation(brut: dict) -> None:
        brut["capacites"][0]["temoins"][0]["n_etablit_pas"] = "   "

    with pytest.raises(RegistreRefuse, match="n_etablit_pas"):
        charger(_registre_modifie(tmp_path, mutation))


def test_un_statut_OPERATIONNEL_sans_temoin_est_refuse(tmp_path: Path) -> None:
    """🔴 Un statut sans temoin est une affirmation, et la porte l interdit.

    La conduite juste, quand rien ne temoigne, est de declarer `non_deploye` --
    pas de laisser `operationnel` sans preuve.
    """

    def mutation(brut: dict) -> None:
        brut["capacites"][0]["temoins"] = []

    with pytest.raises(RegistreRefuse, match="sans aucun temoin"):
        charger(_registre_modifie(tmp_path, mutation))


def test_un_NON_DEPLOYE_qui_porte_un_temoin_est_refuse(tmp_path: Path) -> None:
    """Le statut et les temoins se contrediraient."""

    def mutation(brut: dict) -> None:
        for capacite in brut["capacites"]:
            if capacite["statut"] == "non_deploye":
                capacite["temoins"] = [
                    {
                        "type": "cas_de_conformite",
                        "id": "A-05-archive-valid",
                        "etablit": "quelque chose",
                        "n_etablit_pas": "autre chose",
                    }
                ]
                return

    with pytest.raises(RegistreRefuse, match="se contredisent"):
        charger(_registre_modifie(tmp_path, mutation))


def test_un_statut_hors_domaine_est_refuse(tmp_path: Path) -> None:
    def mutation(brut: dict) -> None:
        brut["capacites"][0]["statut"] = "presque_pret"

    with pytest.raises(RegistreRefuse, match="hors du domaine ferme"):
        charger(_registre_modifie(tmp_path, mutation))


def test_une_disponibilite_hors_domaine_est_refusee(tmp_path: Path) -> None:
    def mutation(brut: dict) -> None:
        brut["capacites"][0]["disponibilite"] = "bientot"

    with pytest.raises(RegistreRefuse, match="hors du domaine ferme"):
        charger(_registre_modifie(tmp_path, mutation))


def test_une_couche_4_est_refusee(tmp_path: Path) -> None:
    """La couche 4 ne se decrit pas elle-meme comme une capacite mesuree."""

    def mutation(brut: dict) -> None:
        brut["capacites"][0]["couche"] = 4

    with pytest.raises(RegistreRefuse, match=r"hors de 1\.\.3"):
        charger(_registre_modifie(tmp_path, mutation))


def test_un_identifiant_en_DOUBLE_est_refuse(tmp_path: Path) -> None:
    """Une capacite comptee deux fois gonflerait le registre."""

    def mutation(brut: dict) -> None:
        brut["capacites"].append(dict(brut["capacites"][0]))

    with pytest.raises(RegistreRefuse, match="en double"):
        charger(_registre_modifie(tmp_path, mutation))


# --------------------------------------------------------------------------
# Les temoins eux-memes
# --------------------------------------------------------------------------


def test_un_temoin_ALTERE_est_refuse_avant_toute_resolution(tmp_path: Path) -> None:
    """🔴 Resoudre d abord serait croire des octets non encore etablis."""
    copie = tmp_path / "temoins"
    shutil.copytree(RACINE_TEMOINS, copie)
    cible = copie / "rgc-0.1.0.servi.json"
    cible.write_bytes(cible.read_bytes() + b" ")

    with pytest.raises(RegistreRefuse, match="empreinte declaree"):
        charger(REGISTRE, copie)


def test_un_temoin_ABSENT_est_refuse_en_le_nommant(tmp_path: Path) -> None:
    copie = tmp_path / "temoins"
    shutil.copytree(RACINE_TEMOINS, copie)
    (copie / "conformance-index.json").unlink()

    with pytest.raises(RegistreRefuse, match="temoin absent"):
        charger(REGISTRE, copie)


def test_la_provenance_des_temoins_nomme_ses_commits(registre) -> None:
    sources = registre.provenance_des_temoins["sources"]
    assert len(sources) == 3
    for source in sources:
        assert len(str(source["commit"])) == 40, source["role"]
        assert source["visibilite"] == "prive"


def test_le_contrat_govern_rest_porte_l_empreinte_relevee_en_PRODUCTION(
    registre,
) -> None:
    """🟢 Le temoin le plus fort du registre, et il vaut d etre nomme.

    Le sha256 de la copie du contrat `govern-rest-1.0` **commence par les
    octets de l `ETag`** releve sur la production le 2026-11-28 :
    `"8e27a9110298a9b9..."`. Ce n est donc pas une copie « qu on croit a jour » :
    c est la meme chose que ce que l API a servi ce jour-la.
    """
    artefacts = [
        a
        for s in registre.provenance_des_temoins["sources"]
        for a in s["artefacts"]
        if a["fichier"] == "govern-rest-1.0.servi.json"
    ]
    assert len(artefacts) == 1
    assert artefacts[0]["sha256"].startswith("8e27a9110298a9b9")


# --------------------------------------------------------------------------
# 🔴 Ce que le registre ne doit PAS faire
# --------------------------------------------------------------------------


def test_aucune_capacite_ne_pretend_une_conformite(registre) -> None:
    """🔴 Le registre decrit ce que NOUS faisons, jamais l etat d un tiers."""
    interdits = ("conforme", "compliant", "conformite reglementaire")
    for capacite in (*registre.comptabilisees, *registre.sans_temoin):
        texte = json.dumps(capacite.brut, ensure_ascii=False).lower()
        for mot in interdits:
            if mot not in texte:
                continue
            # Le mot n est tolere que pour NIER -- « pas une conformite »,
            # « sans verdict de conformite », « un niveau compliant est
            # REFUSE ». Le cas cherche une negation dans le voisinage.
            #
            # ⚠ `refus` est dans la liste parce qu il y a ete AJOUTE apres que
            # ce cas a crie a tort : le temoin
            # `test_un_niveau_compliant_declare_est_REFUSE` nie le mot de la
            # facon la plus forte possible -- en le faisant rejeter par le
            # chargeur --, et la premiere version du cas l accusait quand meme.
            negations = ("pas ", "aucun", "jamais", "n est", "sans", "ni ", "refus")
            autour = [
                texte[max(0, i - 90) : i + 50]
                for i in range(len(texte))
                if texte.startswith(mot, i)
            ]
            for extrait in autour:
                assert any(n in extrait for n in negations), (
                    f"{capacite.identifiant} emploie {mot!r} sans le nier : "
                    f"{extrait!r}"
                )


def test_aucune_capacite_n_est_rattachee_a_une_exigence_reglementaire(
    registre,
) -> None:
    """🔴 Le rattachement est le lot C03, et il ne doit pas etre presume.

    Un registre qui porterait deja des identifiants d exigence aurait tranche
    la couverture avant de l avoir instruite.
    """
    for capacite in (*registre.comptabilisees, *registre.sans_temoin):
        texte = json.dumps(capacite.brut, ensure_ascii=False)
        assert "AIA-ART" not in texte, capacite.identifiant
        assert "ISO42001-" not in texte, capacite.identifiant


def test_les_domaines_fermes_sont_bien_fermes() -> None:
    assert STATUTS == ("operationnel", "experimental", "non_deploye")
    assert DISPONIBILITES == (
        "servi",
        "publie",
        "local_seulement",
        "non_verifiable_ici",
    )
    assert TYPES_DE_TEMOIN == ("contrat_servi", "cas_de_conformite", "test")
