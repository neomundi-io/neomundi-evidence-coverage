# NeoMundi Evidence Coverage — couche 4

**PRIVÉ.** Applicabilité réglementaire, agrégation de couverture, catalogue des
tâches documentaires, modèle économique.

> 🔴 **Ce dépôt ne mesure rien, ne vérifie rien, n'assemble aucun dossier et ne
> porte aucun référentiel.** Il agrège et il valorise. Tout le reste appartient
> aux couches 1 à 3, et les y laisser est la seule raison pour laquelle ce
> dépôt peut exister sans dupliquer quoi que ce soit.

**État au 2026-12-01 : lot C00 — socle initialisé.** Le contrat avec la couche 3
est posé et **mesuré** ; aucun moteur de couverture ni modèle économique n'est
encore construit. Le plan, les décisions et les arbitrages vivent dans
`neomundi-io/neomundi-technical-architecture` — **pas ici**, parce qu'un plan
recopié dans deux dépôts divergerait.

---

## 1. La frontière, et ce qui la tient

| couche | dépôt | responsabilité |
|---|---|---|
| 1 — métrologie | API NeoMundi, évaluateurs | mesurer un signal, servir un contrat |
| 2 — Evidence | `neomundi-evidence*` | intégrité, authenticité, vérification sans clé |
| 3 — Dossiers | `neomundi-evidence-dossiers` | **référentiels**, **correspondances**, normalisation, assemblage |
| **4 — Coverage** | **ce dépôt** | applicabilité par profil, agrégation d'un corpus **entier**, tâches documentaires, économie |
| 5 — produits | — | EU AI Act, ISO 42001, due diligence, AI QA |
| 6 — exposition | `neomundi-io-site` | démonstrations, calculateurs, packs téléchargeables |

### 🔴 Ce que la couche 4 fait que la couche 3 ne fait pas

La couche 3 calcule, **pour un dossier et ses observations**, un niveau de
contribution par exigence. Elle a besoin d'items mesurés pour cela.

La couche 4 fait deux choses qu'aucun dossier ne peut faire :

1. **la couverture POTENTIELLE** — référentiel × correspondances × profil,
   **sans aucune observation**. Elle répond à « qu'est-ce que NeoMundi *peut*
   documenter pour ce profil », avant tout client et toute mesure ;
2. **l'agrégation d'un corpus ENTIER** — y compris les articles hors du
   périmètre NeoMundi, qui n'apparaissent dans aucun dossier et dont l'absence
   rendrait tout taux d'exhaustivité faux.

Et elle ajoute ce qui n'existe nulle part : le **catalogue des tâches
documentaires** et le **modèle économique**.

🔴 **Pourquoi l'économie n'est PAS dans le dépôt de la couche 3.** Le principe
`P-1` interdit au moteur générique « aucun niveau, seuil ou libellé choisi pour
mieux vendre ». Un coût horaire, un scénario commercial et un taux de
mutualisation sont exactement cela. Les tenir dans un **autre dépôt** rend la
frontière physique au lieu de conventionnelle.

## 2. Les trois axes, et ils ne s'additionnent jamais

| axe | numérateur / dénominateur |
|---|---|
| **exhaustivité de l'analyse** | articles analysés / articles du corpus versionné |
| **contribution documentaire** | exigences applicables avec contribution établie / exigences applicables |
| **économie** | effort documentaire évité / effort documentaire de référence |

🔴 **Aucun des trois n'est un taux de conformité, et aucun ne se déduit d'un
autre.** Déduire des heures économisées d'un pourcentage d'articles serait une
faute, pas une approximation.

## 3. Le contrat avec la couche 3 — lu, jamais retapé

Le **domaine fermé** des niveaux de contribution est lu dans
`contrat-l3/neomundi.evidence.dossier-1.schema.json`, une copie à l'octet dont
l'empreinte et le commit source sont déclarés dans `contrat-l3/PROVENANCE.json`.

| | |
|---|---|
| 🟢 vérifié par la CI | la copie est **intacte** — sha256 recalculé |
| 🟢 vérifié par la CI | aucun module ne **retape** un niveau (arbre syntaxique) |
| 🟢 vérifié par la CI | aucun module n'importe d'analyseur YAML — un référentiel ne peut pas entrer |
| 🔴 **non vérifiable ici** | que la source n'a pas changé depuis le commit cité |

La dernière ligne est une **limite réelle** : le dépôt source est privé et
l'organisation ne porte aucun secret inter-dépôts. Elle est comblée par une
opération humaine :

```sh
python scripts/reconcilier_contrat_l3.py --source /chemin/vers/neomundi-evidence-dossiers
```

| code | sens |
|---|---|
| `0` | à jour |
| `1` | la **source a changé** — décision requise |
| `2` | la **copie est altérée** |
| `3` | comparaison impossible — **et ce n'est pas un accord** |

## 4. Aucune dépendance d'exécution

Pas une seule, et c'est structurel : sans `pyyaml`, charger ici un référentiel
ou une correspondance est **impossible**, pas seulement interdit. Le test par
arbre syntaxique le double.

## 5. Développement

```sh
python -m pip install -e ".[validation]"
python -m pip install pytest mypy ruff
python -m pytest -q
python -m ruff check .
python -m mypy src
```

## 6. Défauts

| id | sujet | état |
|---|---|---|
| `COV-001` | la console Windows en `cp1252` faisait **planter** la réconciliation sur un emoji, exactement sur le chemin qui annonce un changement de source | 🟢 **CORRIGÉ** — témoin positif contre-éprouvé le 2026-12-01 : sans le correctif, le cas échoue ; le code de retour **seul** passait à tort, parce que Python sort en `1` sur une trace comme sur un « EN RETARD » |
