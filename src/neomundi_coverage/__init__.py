"""NeoMundi Evidence Coverage — couche 4.

Applicabilite reglementaire, agregation de couverture, catalogue des taches
documentaires, modele economique.

## 🔴 Ce que cette couche ne fait PAS, et ne fera jamais

| elle ne fait pas | qui le fait |
|---|---|
| mesurer un signal | l API et ses evaluateurs (couche 1) |
| verifier une empreinte ou une signature | Evidence et son verificateur (couche 2) |
| porter un referentiel ou une correspondance | Dossiers (couche 3) |
| assembler un dossier | Dossiers (couche 3) |
| calculer le niveau d une exigence POUR UN DOSSIER | Dossiers, `build.coverage` |

Ce qu elle fait, et que personne d autre ne fait : **agreger un corpus
reglementaire entier** -- y compris ce qui est hors du perimetre NeoMundi --,
distinguer la couverture POTENTIELLE (referentiel x correspondances x profil,
sans aucune observation) de la couverture DEMONTREE (un dossier reel), et
valoriser l effort documentaire evite.

🔴 **Aucun verdict de conformite n est produit ici.** Le domaine ferme des
niveaux ne contient pas `compliant`, il est LU dans le contrat de la couche 3,
et `contrat_l3` refuse de le retaper.
"""

__all__ = ["__version__"]

__version__ = "0.0.1"
