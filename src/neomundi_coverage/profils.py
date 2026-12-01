"""La liste CANONIQUE des profils simules. Une seule, pour tous les rendus.

## 🔴 Pourquoi ce module existe

La liste etait **triplee** : dans le generateur de resultats, dans celui du
simulateur de lecture, dans celui du calculateur. Et elle avait **deja**
diverge -- le profil `distributor` figurait dans les deux pages rendues et
**manquait a l artefact archive**.

⚠ Ce n est pas un detail de rangement. `distributor` est l un des deux roles ou
NeoMundi ne documente **aucune** exigence : le profil le moins flatteur etait
precisement celui qui n avait pas de contrepartie archivee. Qui aurait compare
le simulateur aux resultats aurait trouve un profil sans preuve -- et le defaut
jouait dans le sens qui nous arrange.

🟢 Trois listes se desynchronisent toujours. Une seule ne peut pas.

## ⚠ La date fait partie du profil

Au 2026-12-01, un fournisseur de systeme a haut risque de l annexe III n a
**aucune** exigence applicable : les obligations du chapitre III s appliquent au
2028-01-01 (art. 113 b, tel que modifie). Une economie annoncee *aujourd hui*
pour ce profil serait fausse -- pas optimiste, **fausse**.

## 🔴 Ce que cette liste N EST PAS

Ce n est pas la liste des profils **applicables** : c est la liste de ceux que
nous **rendons**. Le referentiel en autorise 36 combinaisons (6 roles x 6
categories) ; en rendre 8 est un choix de presentation, et `verifier()` ne
controle que leur appartenance aux domaines fermes, jamais leur exhaustivite.
"""

from __future__ import annotations

from datetime import date

#: Les profils rendus, dans l ordre d affichage. 🔴 Autorite unique.
PROFILS: tuple[tuple[str, str, date], ...] = (
    ("provider", "annex_iii_high_risk", date(2026, 12, 1)),
    ("provider", "annex_iii_high_risk", date(2028, 1, 1)),
    ("provider", "annex_i_high_risk", date(2028, 9, 1)),
    ("deployer", "annex_iii_high_risk", date(2028, 1, 1)),
    ("importer", "annex_iii_high_risk", date(2028, 1, 1)),
    ("distributor", "annex_iii_high_risk", date(2028, 1, 1)),
    ("gpai_systemic_provider", "gpai_systemic", date(2026, 12, 1)),
    ("gpai_provider", "gpai", date(2026, 12, 1)),
)


class ProfilRefuse(Exception):
    """Un profil rendu sort des domaines fermes du referentiel."""


def cle(role: str, categorie: str, jour: date) -> str:
    """La cle stable d un profil. ⚠ Un seul separateur, partout."""
    return f"{role}|{categorie}|{jour.isoformat()}"


def libelle(role: str, categorie: str, jour: date) -> str:
    """Le libelle lisible. ⚠ Distinct de la cle : il porte des espaces."""
    return f"{role} / {categorie} / {jour.isoformat()}"


def verifier(roles: frozenset[str] | set[str], categories: frozenset[str] | set[str]) -> None:
    """Refuser un profil hors des domaines fermes du referentiel charge.

    🔴 Une faute de frappe dans un role rendrait un perimetre **vide**, donc
    une economie de zero -- et zero se lit comme un resultat, pas comme une
    erreur. C est le defaut qu on ne voit jamais.
    """
    for role, categorie, _jour in PROFILS:
        if role not in roles:
            msg = (
                f"role {role!r} inconnu du referentiel. 🔴 Un perimetre vide "
                "rendrait une economie de zero, et zero se lit comme un "
                f"resultat. Roles connus : {sorted(roles)}"
            )
            raise ProfilRefuse(msg)
        if categorie not in categories:
            msg = (
                f"categorie {categorie!r} inconnue du referentiel. "
                f"Categories connues : {sorted(categories)}"
            )
            raise ProfilRefuse(msg)
