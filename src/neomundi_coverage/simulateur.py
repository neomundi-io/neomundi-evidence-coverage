"""Le raccord du futur simulateur public — la CHARGE UTILE, pas l interface.

## 🔴 Ce module ne construit AUCUNE interface publique

Pas de serveur, pas de route, pas de gabarit. Il produit la **charge utile**
qu une interface consommera, et rien de plus. ⚠ Construire l interface
maintenant figerait une presentation sur des chiffres dont **aucun** n est
mesure -- et une presentation est bien plus difficile a corriger qu un calcul.

## 🔴 Les trois etats, et la regle qui les separe

Le simulateur doit distinguer les economies **hypothetiques**, **mesurees** et
**validees**. La charge utile l impose par sa FORME, pas par une consigne :

| ce qu elle porte | pourquoi |
|---|---|
| `economies.par_etat` | la ventilation, **toujours** a cote du total |
| `economies.etat_de_tete` | le maillon le plus faible, annonce |
| `economies.part_mesuree` | la fraction du total qui repose sur une mesure |
| `non_calculable` | la liste des sorties absentes, **avec leur raison** |

🔴 **Il n existe aucun champ portant un total sans sa ventilation.** Un lecteur
qui ne verrait que le total ne saurait pas ce qu il lit, et la forme de la
charge utile le lui interdit.

## 🔴 Ce que la charge utile REFUSE de porter

| refus | pourquoi |
|---|---|
| le mot `conforme` sous quelque forme | une couverture documentaire n est pas une conformite |
| un niveau de la couche 3 | il se calcule sur des OBSERVATIONS, pas sur un potentiel |
| une correspondance dite **validee** | aucune ne l est : nul juriste ne s est prononce |
| une economie sur un perimetre **vide** | zero applicable -> zero, et la raison est dite |
| un chiffre hors calibrage **sans son alerte** | il surevalue, et dans le sens qui flatte |

## ⚠ Ce que le simulateur devra afficher et que le moteur ne sait pas rendre

**Le prix.** Il est une entree, decision commerciale du porteur du projet. La
charge utile porte `prix: null` et la raison -- jamais un ordre de grandeur
invente pour que le ROI sorte.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .contribution import Contribution
from .economie import ETATS, Resultat, Valeur

#: 🔴 Les mots qu aucune AFFIRMATION de la charge utile ne peut porter.
#:
#: ⚠ Le controle porte sur la charge utile RENDUE, pas sur le code : un libelle
#: pourrait entrer par une donnee, pas seulement par une ligne de source.
MOTS_INTERDITS: tuple[str, ...] = (
    "conforme",
    "compliant",
    "conformite",
    "certifi",
    "garantit",
)

#: 🔴 Les champs dont la RAISON D ETRE est de DENIER -- ils sont exemptes.
#:
#: ⚠ Ce garde-fou a crie a tort la premiere fois : il trouvait « conformite »
#: dans ma propre phrase « AUCUNE conformite reglementaire », qui est une
#: DENEGATION. Supprimer la phrase aurait rendu la charge utile PIRE -- elle
#: aurait cesse de dire qu elle n etablit aucune conformite.
#:
#: 🔴 C est la quatrieme fois dans ce chantier qu un de mes controles exige une
#: FORMULE la ou il fallait mesurer une PROPRIETE. La propriete ici est :
#: « aucune AFFIRMATION de conformite », et une denegation n en est pas une.
#: Un garde-fou qui crie a tort finit desarme.
CHAMPS_DE_DENEGATION: frozenset[str] = frozenset(
    {
        "ce_qu_elle_ne_montre_PAS",
        "limites",
        "alertes",
        "avertissement",
        "avertissement_de_calibrage",
        "perimetre_vide",
        "comment",
        "part_mesuree_comment",
        "pourquoi",
        "ce_que_cette_charge_utile_montre",
    }
)


class ChargeUtileRefusee(Exception):
    """La charge utile porterait une affirmation que rien n etablit."""


@dataclass(frozen=True)
class ChargeUtile:
    """Ce qu une interface publique consommera. Rien de plus."""

    contenu: dict[str, Any]

    def __post_init__(self) -> None:
        self._controler()

    def _controler(self) -> None:
        affirmations = _affirmations(self.contenu)
        for mot in MOTS_INTERDITS:
            porteur = next((x for x in affirmations if mot in x.lower()), None)
            if porteur is not None:
                msg = (
                    f"la charge utile AFFIRME {mot!r} -- dans {porteur!r}. 🔴 "
                    "Une couverture documentaire n est pas une conformite "
                    "reglementaire, et une interface publique est le dernier "
                    "endroit ou cette confusion peut encore se corriger."
                )
                raise ChargeUtileRefusee(msg)

        # ⚠ Les niveaux de la couche 3, eux, sont cherches PARTOUT -- y compris
        # dans les champs de denegation. Ce sont des identifiants techniques :
        # il n y a aucune raison legitime de les ecrire ici, meme pour les nier.
        import json

        from .contrat_l3 import charger as charger_contrat

        texte = json.dumps(self.contenu, ensure_ascii=False)
        for niveau in charger_contrat().niveaux:
            if niveau in texte:
                msg = (
                    f"la charge utile porte le niveau {niveau!r} de la couche "
                    "3. Celui-la se calcule sur des OBSERVATIONS ; ici on ne "
                    "montre qu un POTENTIEL."
                )
                raise ChargeUtileRefusee(msg)


def _affirmations(valeur: Any, cle: str = "") -> list[str]:
    """Les chaines de la charge utile qui AFFIRMENT quelque chose.

    🔴 Les champs de denegation sont exclus, eux et tout leur sous-arbre : une
    limite qui dit « ceci n etablit pas X » ne doit pas etre lue comme une
    affirmation de X.
    """
    if cle in CHAMPS_DE_DENEGATION:
        return []
    if isinstance(valeur, str):
        return [valeur]
    if isinstance(valeur, dict):
        return [
            x
            for sous_cle, sous_valeur in valeur.items()
            for x in _affirmations(sous_valeur, str(sous_cle))
        ]
    if isinstance(valeur, list):
        return [x for element in valeur for x in _affirmations(element, cle)]
    return []


def _rendre(valeur: Valeur) -> dict[str, Any]:
    return {
        "valeur": valeur.nombre,
        "etat": valeur.etat if valeur.calculable else "non_calculable",
        "comment": valeur.comment,
    }


def charge_utile(
    resultat: Resultat, contribution_: Contribution
) -> ChargeUtile:
    """Assembler la charge utile du simulateur, et refuser toute affirmation.

    🔴 Chaque total vient avec sa ventilation. Il n existe aucun chemin, dans
    cette fonction, qui rende un total seul.
    """
    ventilation = dict(resultat.heures_evitees_par_etat)
    total = sum(ventilation.values())
    # 🔴 `part_mesuree` est la question que posera tout lecteur serieux :
    # « combien de votre chiffre repose sur une mesure ? ». Aujourd hui : zero.
    mesurees = sum(
        v for k, v in ventilation.items() if ETATS.index(k) >= ETATS.index("mesure")
    )

    non_calculable: list[dict[str, str]] = []
    for nom, valeur in (
        ("prix_neomundi", resultat.prix_neomundi),
        ("economies_nettes", resultat.economies_nettes),
        ("retour_sur_investissement", resultat.roi),
        ("economies_brutes", resultat.economies_brutes),
        ("equivalent_temps_plein_libere", resultat.etp_libere),
    ):
        if not valeur.calculable:
            non_calculable.append({"sortie": nom, "pourquoi": valeur.comment})

    contenu: dict[str, Any] = {
        "charge_utile": "simulateur-couverture-et-economie",
        "schema_version": 1,
        "ce_que_cette_charge_utile_montre": (
            "Les exigences reglementaires auxquelles NeoMundi contribue a "
            "repondre, dans quelle proportion, et pour quelle economie estimee."
        ),
        "ce_qu_elle_ne_montre_PAS": [
            "🔴 AUCUNE conformite reglementaire. Une contribution documentaire "
            "et une conformite sont deux choses, et seule une autorite ou un "
            "juriste se prononce sur la seconde.",
            "🔴 AUCUNE correspondance juridiquement validee : aucun juriste ne "
            "s est prononce a ce jour.",
            "🔴 AUCUNE economie mesuree a ce jour : la part mesuree vaut zero, "
            "et la charge utile la rend pour qu on puisse le lire.",
        ],
        "profil": {
            "libelle": contribution_.profil,
            "exigences_applicables": resultat.exigences_applicables,
        },
        # --- la couverture, VENTILEE et jamais sommee
        "couverture": {
            "entierement_couvertes": resultat.entierement_couvertes,
            "partiellement_couvertes": resultat.partiellement_couvertes,
            "non_couvertes": resultat.non_couvertes,
            "hors_portee_technique": resultat.hors_portee_technique,
            "ce_qui_reste_a_la_charge_du_client": (
                resultat.non_couvertes + resultat.hors_portee_technique
            ),
            "avertissement": (
                "⚠ Ces quatre nombres ne s additionnent PAS en un « taux de "
                "couverture » : une couverture partielle et une couverture "
                "totale ne valent pas la meme chose, et les sommer effacerait "
                "la difference."
            ),
        },
        # --- le temps et l economie, avec leur etat
        "temps": {
            "sans_neomundi_h": _rendre(resultat.temps_sans_neomundi),
            "residuel_h": _rendre(resultat.temps_residuel),
            "par_etat_sans_neomundi": dict(resultat.temps_sans_neomundi_par_etat),
            "par_etat_residuel": dict(resultat.temps_residuel_par_etat),
        },
        "economies": {
            "heures_evitees": _rendre(resultat.heures_economisees),
            "par_etat": ventilation,
            "etat_de_tete": resultat.heures_economisees.etat,
            "part_mesuree": round(mesurees / total, 4) if total else None,
            "part_mesuree_comment": (
                "🔴 La fraction du total qui repose sur une mesure. Elle vaut "
                "zero aujourd hui : 21 durees et 24 parametres sont a l etat "
                "`hypothese`, et le lot C06 est ce qui la fera monter."
            ),
            "equivalent_temps_plein_libere": _rendre(resultat.etp_libere),
            "brutes_eur": _rendre(resultat.economies_brutes),
            "nettes_eur": _rendre(resultat.economies_nettes),
            "retour_sur_investissement": _rendre(resultat.roi),
        },
        "prix_neomundi_eur": _rendre(resultat.prix_neomundi),
        # --- ce qui n est PAS calculable, avec la raison
        "non_calculable": non_calculable,
        # --- la provenance, pour qu un chiffre soit rejouable
        "provenance": {
            "corpus": contribution_.corpus_id,
            "corpus_version": contribution_.corpus_version,
            "jeu_d_hypotheses": resultat.jeu,
            "catalogue_de_taches": resultat.catalogue,
            "regle_residuel_par_dossier": resultat.regle_par_dossier,
        },
        # --- les alertes et les limites, jamais detachables du chiffre
        "alertes": list(resultat.alertes),
        "limites": list(resultat.limites),
    }

    # 🔴 Un perimetre VIDE ne rend pas « zero euro d economie » comme un
    # resultat defavorable : il rend « le texte ne vous est pas encore
    # applicable », et c est une information d une autre nature.
    if resultat.exigences_applicables == 0:
        contenu["perimetre_vide"] = (
            "🔴 AUCUNE exigence n est applicable a ce profil a cette date. Il "
            "n y a donc aucune economie a montrer -- et ce n est pas un "
            "resultat defavorable : c est que le texte ne s applique pas "
            "encore. Annoncer une economie ici serait faux."
        )

    # ⚠ Un chiffre hors calibrage ne doit JAMAIS circuler sans son alerte.
    if resultat.alertes:
        contenu["economies"]["avertissement_de_calibrage"] = (
            f"🔴 {len(resultat.alertes)} alerte(s) de calibrage. Les durees "
            "forfaitaires ont ete estimees pour un perimetre d un autre ordre "
            "de grandeur : ce chiffre surevalue, et il ne doit pas etre "
            "presente sans cette mention."
        )

    return ChargeUtile(contenu=contenu)
