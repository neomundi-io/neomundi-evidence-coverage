# NeoMundi Evidence Coverage — couche 4

**PRIVÉ.** Applicabilité réglementaire, agrégation de couverture, catalogue des
tâches documentaires, modèle économique.

> 🔴 **Ce dépôt ne mesure rien, ne vérifie rien, n'assemble aucun dossier et ne
> porte aucun référentiel.** Il agrège et il valorise. Tout le reste appartient
> aux couches 1 à 3, et les y laisser est la seule raison pour laquelle ce
> dépôt peut exister sans dupliquer quoi que ce soit.

**État au 2026-12-01 : `C00` socle · `C01` corpus, axe 1 et analyse · `C02`
registre des capacités.** Le corpus est inventorié sur les octets du Journal
officiel — **119 articles, 14 annexes** — et la **cascade des quatre niveaux**
se mesure :

| niveau | effectif |
|---|---|
| 1 — inventaire | **119** / 119 |
| 2 — analyse *(mécanique, reproductible)* | **113** / 119 |
| 3 — interprétation *(exigences atomiques tirées)* | **17** / 119 |
| 4 — **validation juridique** | 🔴 **0** / 119 |

🔴 **Le registre des capacités a quitté ce dépôt.** Il est devenu un **actif
transversal** dans `neomundi-io/neomundi-capability-registry` — **41 capacités
déclarées, 37 comptabilisées, 90 témoins résolus, 13 domaines**. Ce dépôt le
**consomme** par une copie à empreinte déclarée, et un test interdit son retour
ici. Le rapprochement exigence ↔ capacité est **préparé sans rien présumer** :
🔴 **axe 2 = 0 / 30**, zéro capacité candidate. L'axe 3 (économie) n'est **pas**
construit — sa spécification est consignée dans le document directeur.

🔴 **Deux files de travail, et la première est un plancher.** 44 articles
nomment un opérateur, 33 d'entre eux ne sont pas interprétés. Mais les
articles **10 à 15** — cœur des exigences haut risque — ne nomment **aucun**
opérateur : le règlement y écrit *« High-risk AI systems shall… »* et c'est
l'article 16 qui attribue. La file élargie compte donc **77** articles. Le plan, les décisions et les arbitrages vivent
dans `neomundi-io/neomundi-technical-architecture` — **pas ici**, parce qu'un
plan recopié dans deux dépôts divergerait.

---

## 1. La frontière, et ce qui la tient

| couche | dépôt | responsabilité |
|---|---|---|
| 1 — métrologie | API NeoMundi, évaluateurs | mesurer un signal, servir un contrat |
| 2 — Evidence | `neomundi-evidence*` | intégrité, authenticité, vérification sans clé |
| 3 — Dossiers | `neomundi-evidence-dossiers` | **référentiels**, **correspondances**, normalisation, assemblage |
| — *transversal* | **`neomundi-capability-registry`** | 🔴 le **registre canonique des capacités**, indépendant de tout référentiel |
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

## 4. Le corpus EU AI Act — le dénominateur, et d'où il vient

`corpus/eu-ai-act/2026-07-27/` porte les **octets officiels** du Journal
officiel, archivés avec leur empreinte, et l'inventaire qui en est **dérivé**.

| | mesuré sur le JO |
|---|---|
| articles de l'acte de base | **113** — numéros exactement 1 à 113, sans trou |
| articles insérés par 2026/1744 | **6** — `4a`, `60a`, `75a`, `75b`, `75c`, `75d` |
| **articles du corpus en vigueur** | 🔴 **119**, et non 113 |
| annexes de l'acte de base | **13** |
| annexe ajoutée par 2026/1744 | **1** — `XIV` |
| **annexes du corpus en vigueur** | 🔴 **14**, et non 13 |
| items d'amendement | **43**, tous qualifiés |
| articles effectivement modifiés | **36** |

🔴 **Un taux d'exhaustivité calculé sur 113 serait surévalué**, et sa
surévaluation serait invisible. C'est exactement pourquoi ce dénominateur
existe.

### D'où viennent les octets, et pourquoi pas d'EUR-Lex

`eur-lex.europa.eu` rend **HTTP 202 avec un corps vide** à tout client non
navigateur — mesuré le 2026-12-01, agent de navigateur déclaré compris. Le
canal retenu est le **Cellar de l'Office des publications**, canal officiel
lisible par machine du même éditeur :

```
http://publications.europa.eu/resource/celex/32024R1689
   Accept: application/xhtml+xml   Accept-Language: eng
```

| source | octets | sha256 |
|---|---|---|
| `32024R1689` — acte de base, JO du 2024-07-12 | 1 262 391 | `8f0b6563…721a` |
| `32026R1744` — Digital Omnibus on AI, JO du 2026-07-24 | 351 287 | `9d754652…93db` |

🟢 **La date d'entrée en vigueur `2026-07-27` est désormais fondée**, et non
reprise d'un miroir : l'article 4 de 2026/1744 dispose *« third day following
that of its publication »*, et la publication est du 24 juillet.

### Ce que l'inventaire ne porte pas, à dessein

🔴 **Aucun état d'analyse, aucune exigence atomique.** Ce sont des **jugements**
— les nôtres —, pas des faits du texte. Les inscrire dans un fichier engendré
depuis le Journal officiel ferait passer notre avancement pour une propriété de
la loi, et le rendrait reproductible donc indiscutable, alors qu'il est
précisément discutable. Un test le verrouille.

Il ne **recopie pas** le texte des articles non plus : une seconde copie du JO
divergerait de la première. Les extraits d'amendement sont bornés, et la borne
est annoncée.

### 🔴 L'axe 1 aujourd'hui : **17 / 119**

Le numérateur existe désormais, et il est bas.

| | |
|---|---|
| articles portant **au moins une exigence atomique** extraite et sourcée | **17** |
| articles du corpus versionné | **119** |
| articles **non analysés** | **102** |
| exigences atomiques | **30** |
| interprétations **relues par un juriste** | 🔴 **0 sur 119** |

⚠ **Trente exigences sur dix-sept articles ne font pas « 30 / 119 ».** L'axe 1
compte des **articles** ; mélanger les unités gonflerait le numérateur de treize
sans qu'un seul article de plus ait été lu. Un test le tient.

🔴 **Et `exigences_extraites` ne veut pas dire « article entièrement analysé ».**
Il veut dire qu'au moins une exigence en a été tirée. Un article peut porter dix
obligations dont une seule est décomposée.

🔴 **Un article `non_analyse` n'est pas un article hors périmètre.** La
qualification « examiné, et sans contribution possible » appartient au lot `C03`,
et le domaine d'états n'en porte **aucune** aujourd'hui — un vocabulaire qui
prévoit des états vides laisse croire que le travail est partiellement fait.

### Le jugement vit à part du texte

`analyse.json` porte **notre** état d'avancement ; `articles.json` porte le
**texte**. Les deux ne peuvent pas vivre dans le même fichier : inscrire notre
avancement dans un artefact reproductible le rendrait **indiscutable**, alors
qu'il est précisément discutable.

```sh
python scripts/rapprocher_analyse.py     --source /chemin/vers/neomundi-evidence-dossiers     --corpus corpus/eu-ai-act/2026-07-27
```

Opération **humaine** — la CI ne peut pas joindre le dépôt privé. `analyse.json`
déclare donc sa provenance : commit source et sha256 du référentiel lu. ⚠ Sans
source, le script rend **`3`** et jamais `0` : un `0` faute d'avoir pu lire
signerait un accord jamais constaté.

🔴 **Le piège que le chargement rend impossible.** Un état d'analyse réduit aux
seuls articles analysés rendrait **17 / 17**, soit **100 %** — parfaitement
cohérent avec lui-même, et parfaitement faux. La couverture du corpus est donc
vérifiée **avant** tout décompte.

### Régénérer

```sh
python scripts/construire_corpus.py --corpus corpus/eu-ai-act/2026-07-27
python scripts/construire_corpus.py --corpus corpus/eu-ai-act/2026-07-27 --verifier
```

`--verifier` n'écrit rien : il régénère en mémoire et compare. La CI l'exige
identique — **un corpus reproductible, ou ce n'est pas une mesure**.

## 5. Le registre des capacités est **consommé**, pas défini ici

🔴 **Une correction d'architecture, et pas un détail de rangement.** La première
version de ce lot portait le registre des capacités **dans ce dépôt**, avec son
chargeur et ses témoins. Un futur produit ISO, un agent DevRel ou un calculateur
commercial auraient dû installer **le moteur de couverture EU AI Act** pour
savoir ce que NeoMundi sait faire. **La dépendance allait à l'envers.**

| où vit quoi | |
|---|---|
| la liste des capacités, les témoins, **la porte** | `neomundi-capability-registry` |
| la résolution de **chaque** témoin | la CI **de ce dépôt-là**, une fois |
| la vérification que notre copie est intacte | **ici** |

⚠ Ce dépôt ne re-résout **aucun** témoin. La re-tenir ici obligerait à recopier
les index de témoins de dix composants dans un moteur de couverture
réglementaire — exactement la duplication que la séparation vient de défaire.

```sh
python scripts/reconcilier_registre_capacites.py     --source /chemin/vers/neomundi-capability-registry
```

🔴 Le script détaille **quelles capacités ont bougé, et dans quel sens** — en
particulier celles qui **perdent leur témoin** : toute correspondance qui s'y
appuyait devient sans fondement, et c'est le changement le plus grave et le
moins visible dans une simple comparaison d'empreintes.

## 6. P7 — la jointure **topologie × capacité × exigence**

Deux artefacts répondaient à une moitié de la question chacun, et **rien ne les
joignait** :

| artefact | ce qu'il sait | ce qu'il ignore |
|---|---|---|
| les correspondances | exigence → `CAP-…` candidates | **où** ces capacités ont été démontrées |
| la matrice des topologies | topologie → `CAP-…`, avec son état | quelle **exigence** cela concerne |

🟢 **La clé de jointure est le `CAP-…`**, et elle existait déjà dans les deux.
Aucun identifiant n'a été créé pour ce lot.

### 🔴 L'incompatibilité de granularité, **mesurée avant d'être contournée**

La première version du module prenait le **minimum sur toutes** les capacités
candidates d'une exigence. Mesuré : les trois topologies éprouvées rendaient un
résultat **identique**.

🔴 **C'est la contre-preuve du contrat de raccord qui échouait** — *« à exigences
couvertes égales, un client exécutant une topologie `non_supporte` doit obtenir
un résultat DIFFÉRENT »*. Et une règle qui se déclenche toujours **n'est pas de
la prudence : c'est du code mort habillé en prudence**.

La cause, mesurée :

| | |
|---|---|
| capacités liées à une topologie par la matrice | **4** |
| capacités citées par les correspondances | **25** |
| exigences contributives dont **toutes** les capacités sont liées | **0** — au mieux 2 sur 5 |
| exigences contributives dont **aucune** n'est liée | **4** |

⚠ Et ces quatre-là ne sont pas un oubli : `AIA-ANNEXIV-2G`, `AIA-ART15-4` et
`AIA-ART55-1A` reposent sur les **campagnes Station**, `AIA-ART11` sur
l'**assemblage d'un dossier Evidence**. Aucune ne passe par un connecteur, donc
**aucune topologie de connecteur ne les gouverne**.

### Ce que la topologie gouverne réellement : **un bit**

> **`observations_possibles`** — cette topologie produit-elle des observations
> soumises ? Dérivé de la matrice et de rien d'autre : rôle `exerce`, niveau
> `e2`, au moins une phase citée.

Sans observation, il n'y a rien à documenter pour une exigence qui en dépend.
**12 topologies sur 34** observent.

### ⚠ Et le proxy, **déclaré comme tel**

Une exigence est dite `sensible_a_la_topologie` si au moins une de ses capacités
candidates est liée à une topologie.

🔴 **C'est un PROXY, pas un fait.** Rien dans les correspondances ne déclare de
quelle **voie d'observation** une contribution dépend — connecteur, campagne
Station, assemblage de dossier. **Cette donnée manque**, et le proxy la remplace
en attendant.

### Les deux lignes qui ne bougent **jamais**

| cas | sous une topologie sans observation |
|---|---|
| exigence sensible | → `besoin_non_couvert` |
| exigence **insensible** | 🔴 **inchangée** |
| `besoin_hors_portee_technique` | 🔴 **inchangée, toujours** |

🔴 Dégrader `hors_portee_technique` dirait *« pas encore »* là où la vérité est
*« jamais par la mesure »*. Deux phrases différentes, et une seule est vraie.

### 🔴 Ce que la jointure ne fait pas

- **elle ne recalcule aucune heure.** Le moteur économique est **inchangé** : la
  topologie entre dans les heures **par la ventilation de couverture**, qui est
  déjà une entrée du moteur, et par nulle autre voie ;
- **elle ne convertit jamais un palier en état de valorisation.** Un palier dit
  *si une capacité a été exercée* ; un état dit *comment une durée a été
  obtenue*. Mesuré : l'état des heures est le **même** pour les 34 topologies,
  seule la **valeur** change ;
- **elle ne somme jamais sur les capacités.** Le diagnostic par couple
  (exigence, capacité) porte `DIAGNOSTIC` dans son nom pour qu'on ne l'additionne
  pas avec les effectifs d'exigences.

### La chaîne, mesurée de bout en bout

```
python scripts/joindre_topologies.py            # produit jointure/…/jointure.json
python scripts/joindre_topologies.py --verifier  # la porte contre la dérive
```

| topologie | observe | non couvertes | heures | état |
|---|---|---|---|---|
| *sans topologie* (couverture potentielle) | — | 9 | **14,75 h** | `simule` |
| `TOPO-N8N-HTTP-REQUEST-USAGE-FOURNISSEUR` | 🟢 oui | 9 | **14,75 h** | `simule` |
| `TOPO-N8N-AI-AGENT-ET-SOUS-NOEUD` | 🔴 non | 18 | **4,39 h** | `simule` |

🟢 **La contre-preuve du contrat est satisfaite**, et elle est **publiée dans
l'artefact** — pas seulement dans une suite de tests.

### 🟢 Ce dépôt est le **premier implémenteur** du contrat de raccord

`neomundi.topologies-raccord-1` déclarait n'avoir **aucun implémenteur**, *« et
c'est la seule épreuve qui compte pour un contrat partagé »*. Les **dix refus**
sont désormais **lus** du contrat copié et éprouvés un par un contre ce moteur —
`tests/test_conformite_raccord_topologies.py`.

### Le terrain MED, et ce qu'il n'établit pas

🔴 **MED ne relève l'état d'aucune durée du catalogue.** Il mesure le temps
**machine** (0,617 s pour toute la chaîne), qui est un **plancher** du résiduel ;
le temps **humain actif** — celui qu'on paie — n'est pas mesuré.

⚠ **Le seul maillon mesuré de cette chaîne est l'axe topologie** : 44 phases
résolues contre les octets de relevés d'exécution réels. Les heures, elles,
restent `simule`.

## 7. Aucune dépendance d'exécution

Pas une seule, et c'est structurel : sans `pyyaml`, charger ici un référentiel
ou une correspondance est **impossible**, pas seulement interdit. Le test par
arbre syntaxique le double.

## 8. Développement

```sh
python -m pip install -e ".[validation]"
python -m pip install pytest mypy ruff
python -m pytest -q
python -m ruff check .
python -m mypy src
```

## 9. Défauts

| id | sujet | état |
|---|---|---|
| `COV-001` | la console Windows en `cp1252` faisait **planter** la réconciliation sur un emoji, exactement sur le chemin qui annonce un changement de source | 🟢 **CORRIGÉ** — témoin positif contre-éprouvé le 2026-12-01 : sans le correctif, le cas échoue ; le code de retour **seul** passait à tort, parce que Python sort en `1` sur une trace comme sur un « EN RETARD » |
| `COV-002` | 🔴 douze `\b` d'expressions régulières, mangés par un document d'entrée de shell, devenus le caractère de contrôle `U+0008`. `re.search` cherchait un **backspace** : zéro correspondance, **aucune erreur**. 43 items d'amendement sortaient `non_qualifie` et 0 article comptait comme modifié | 🟢 **CORRIGÉ** — et **aucun outil ne le montrait** : l'éditeur n'affiche pas `U+0008`, `ruff` et `mypy` restaient verts. Trouvé en inspectant `__code__.co_consts`. Deux contrôles le verrouillent désormais : les octets de tout fichier de texte suivi, et les **constantes compilées** du qualificateur |
| `COV-003` | l'extraction des annexes bornait sur le premier `</table>` dans 4 000 caractères : l'annexe **VI** n'en porte pas, elle a été **perdue**, et le décompte est sorti à **12 au lieu de 13** | 🟢 **CORRIGÉ** — bornage sur la région entre deux annexes, **et** un rapprochement qui lève quand le nombre extrait diffère du nombre annoncé. 🔴 Le vrai défaut n'était pas la fenêtre : c'était qu'un extracteur pouvait **sous-compter en silence** |
| `COV-004` | le champ `modifie_par_2026_1744` comptait les articles **cités** dans la tête d'un item, pas sa **cible** : **41** articles flagués là où le texte en touche **36**. Les articles 7 et 12 n'apparaissent que dans des textes remplaçants | 🟢 **CORRIGÉ** — la règle coupe l'item au premier guillemet ouvrant du JO : les renvois vivent dans le texte cité, la cible est nommée avant. 🔴 Un champ nommé « modifié par » qui signifie « cité quelque part » est pire qu'absent : il se lit comme un fait |
