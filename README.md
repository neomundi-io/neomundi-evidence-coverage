# NeoMundi Evidence Coverage — couche 4

**PRIVÉ.** Applicabilité réglementaire, agrégation de couverture, catalogue des
tâches documentaires, modèle économique.

> 🔴 **Ce dépôt ne mesure rien, ne vérifie rien, n'assemble aucun dossier et ne
> porte aucun référentiel.** Il agrège et il valorise. Tout le reste appartient
> aux couches 1 à 3, et les y laisser est la seule raison pour laquelle ce
> dépôt peut exister sans dupliquer quoi que ce soit.

**État au 2026-12-02 : `C00` → `C05` livrés, jointure `P7` livrée, et
`E1`+`E2`+`E3` de la mission `EVIDENCE-002` livrés.** Le corpus est inventorié
sur les octets du Journal officiel — **119 articles, 14 annexes** — et la
**cascade des quatre niveaux** se mesure :

| niveau | effectif |
|---|---|
| 1 — inventaire | **119** / 119 |
| 2 — analyse *(mécanique, reproductible)* | **113** / 119 |
| 3 — interprétation *(exigences atomiques tirées)* | **19** / 119 |
| 4 — **validation juridique** | 🔴 **0** / 119 |

> ⚠ **Cet en-tête annonçait `C00`→`C02` et une interprétation à `17 / 119`
> jusqu'au 2026-12-02, et les deux étaient faux.** Les lots `C03` à `C07`
> étaient fusionnés sur ce même `main`, et `analyse.json` restait épinglé à une
> révision périmée du référentiel. C'est `EVIDENCE-PRODUIT-05` et
> `EVIDENCE-PRODUIT-01` : un état d'avancement **écrit** ne bouge pas avec la
> donnée, et il se lit comme un fait. 🟢 La porte qui le ferme est
> `scripts/verifier_provenances.py`, et elle refuse **six** cas construits.

🔴 **Le registre des capacités a quitté ce dépôt.** Il est devenu un **actif
transversal** dans `neomundi-io/neomundi-capability-registry` — **41 capacités
déclarées, 37 comptabilisées, 90 témoins résolus, 13 domaines**. Ce dépôt le
**consomme** par une copie à empreinte déclarée, et un test interdit son retour
ici.

🟢 **L'axe 2 est instruit, et l'axe 3 est construit.** Les
**41** correspondances candidates se répartissent en
**15** partiellement couvertes,
**14** non couvertes et
**12** hors portée technique —
🔴 **zéro entièrement couverte**, et c'est le résultat, pas une modestie de
rédaction. L'axe 3 rend les **neuf sorties** pour **8 profils × 3 scénarios**,
et la jointure `P7` les rend pour **8 profils × 5 situations × 3 scénarios**.

🔴 **Aucune heure n'est mesurée pour autant.** Toutes les durées sont `estime`,
le résultat sort `simule`, et les sorties 8 et 9 — prix, économies nettes, ROI —
restent `non_calculable` : le prix est une **décision commerciale** absente
(`D-EVP-1`).

🔴 **Deux files de travail, et la première est un plancher.** 44 articles
nomment un opérateur ; **31** d'entre eux ne sont pas interprétés. Mais les
articles **10 à 15** — cœur des exigences haut risque — ne nomment **aucun**
opérateur : le règlement y écrit *« High-risk AI systems shall… »* et c'est
l'article 16 qui attribue. La file élargie compte donc **75** articles.

⚠ **Les deux bornes ont baissé de deux le 2026-12-02** — 33 → 31 et 77 → 75 —
parce que deux articles de plus sont interprétés. 🔴 Elles bougent **ensemble**,
et un test l'exige : une borne qui bougerait seule signalerait que l'une des
deux files a été calculée sur une autre source que l'autre. Le plan, les décisions et les arbitrages vivent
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

### 🔴 L'axe 1 aujourd'hui : **19 / 119**

Le numérateur existe désormais, et il est bas.

| | |
|---|---|
| articles portant **au moins une exigence atomique** extraite et sourcée | **19** |
| articles du corpus versionné | **119** |
| articles **non analysés** | **100** |
| exigences atomiques | **41** |
| interprétations **relues par un juriste** | 🔴 **0 sur 119** |

⚠ **41 exigences sur 19 articles ne font pas « 41 / 119 ».** L'axe 1
compte des **articles** ; mélanger les unités gonflerait le numérateur sans
qu'un seul article de plus ait été lu. Un test le tient.

🔴 **Ce chiffre a été publié à `17 / 119` jusqu'au 2026-12-02, et c'était
faux** : `analyse.json` était épinglé à la révision du référentiel d'avant son
extension, alors que `exigences.json`, **dans le même répertoire**, pointait la
révision courante. ⚠ L'erreur allait dans le sens qui **sous-estime** NeoMundi,
et c'est pour cela qu'elle a survécu : personne ne relit un chiffre prudent.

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

## 6. P7 — la jointure **exigence × capacité × voie × situation**

### 🔴 La première version devinait, et la mesure l'a invalidée

Elle demandait *« pour la **topologie** que mon client exécute, quelles capacités
sont mobilisables ? »*, et employait un **proxy** : *« une exigence est sensible
à la topologie si au moins une de ses capacités est liée à une topologie »*.

> **Mesure du 2026-12-02 :** sur le profil de référence, **onze** exigences
> contributives sur quinze étaient dégradées par ce proxy, alors qu'**aucune**
> exigence contributive ne dépend de la voie `connecteur`.

🔴 **La topologie n'était pas la bonne variable.** Elle gouverne **une** source
d'observations parmi plusieurs. La question juste est :

> **Pour la SITUATION de mon client — quelles sources d'observation existent
> chez lui — quelles capacités documentaires sont mobilisables, et laquelle
> manque ?**

### Le proxy est **supprimé**

| | avant | après |
|---|---|---|
| d'où vient la dépendance | **devinée** | **déclarée** au registre canonique (`voie_de_production`) |
| exigences dégradées à tort | **11** | **0** |
| incertitude | tranchée **en silence** | rendue comme **fourchette** |
| topologies interrogeables | **une** à la fois | **plusieurs** — un client câble ce qu'il veut |

⚠ **La donnée ne manquait pas : elle était non structurée.** Le champ
`composant` du registre nomme le composant producteur des 41 capacités, en texte
libre. Le registre `2026-12-02` la rend **fermée**, en **huit** voies.

### Les prérequis, et pourquoi deux sont **dérivés**

Une **voie** dit *ce qui produit* la preuve. Un **prérequis** dit *ce qui doit
exister chez le client*.

| prérequis | satisfait quand | dérivé ? |
|---|---|---|
| `observation_par_connecteur` | source `connecteur` disponible | non |
| `observation_par_campagne` | source `campagne` disponible | non |
| `observation_quelconque` | `connecteur` **OU** `campagne` | 🟢 **oui** |
| `dossier_assemble` | source `dossier` **ET** une observation | 🟢 **oui** |
| `aucun` | toujours | — |
| `impossible` | jamais — la capacité est sans témoin | — |

🔴 **`observation_quelconque` est le cœur de la correction.** **Dix-huit**
capacités sur trente-sept en dépendent, et elles se satisfont d'une observation
**quelle que soit son origine**. Le proxy les dégradait dès que le connecteur
n'observait pas, **même avec une campagne Station en cours**.

### 🔴 L'incertitude est une **fourchette**, jamais une décision cachée

| source | d'où vient son état |
|---|---|
| `connecteur` | 🟢 **dérivé de la matrice** — une topologie qui observe suffit |
| `campagne` | 🔴 **déclaré**. Rien dans le code ne sait si une campagne tourne |
| `dossier` | 🔴 **déclaré**. Rien ne sait si un dossier est assemblé |

Chacune porte trois états, dont **`inconnu`** — et `inconnu` ne se tranche pas
en silence. Il produit **deux bornes**, toutes deux rendues :

| borne | l'inconnu devient | ce qu'elle vaut |
|---|---|---|
| **plancher** | `indisponible` | ce qui est **acquis** |
| **plafond** | `disponible` | ce qui est **au mieux** |

⚠ C'est la discipline déjà en service pour `file_de_travail` et
`file_de_travail_elargie`. Publier le seul plafond ferait paraître la couverture
plus grande qu'elle n'est **acquise** ; publier le seul plancher la ferait
paraître plus petite qu'elle ne peut **être**.

### L'avant / après, mesuré

| situation du client | proxy | **après** |
|---|---|---|
| connecteur mesurable seul | 14,75 h | **4,60 h** — l'assemblage exige un dossier, que personne n'assemble |
| **campagnes et dossiers, sans connecteur** | 4,39 h | 🔴 **14,75 h** — le proxy sous-estimait de **70 %** |
| **aucune source du tout** | 4,39 h | 🔴 **0,00 h** — le proxy ne pouvait **jamais** rendre zéro |
| toutes les sources | 14,75 h | **14,75 h** |
| **engagement non renseigné** | 14,75 h *(un nombre)* | 🟢 **4,60 .. 14,75 h** *(une fourchette)* |

🔴 **Le proxy se trompait dans les deux sens**, et son unique nombre masquait
l'incertitude plutôt que de la montrer.

### 🔴 Ce que la jointure ne fait pas

- **elle ne recalcule aucune heure.** `economie.py` est **inchangé** — et un
  contrôle le mesure par l'arbre syntaxique : il n'importe ni la jointure, ni la
  matrice, ni le registre ;
- **elle ne convertit jamais un prérequis en état de valorisation.** Mesuré : un
  **seul** état sur les quatre cas ci-dessus ; seule la **valeur** change ;
- **elle ne somme jamais sur les capacités** — les champs `DIAGNOSTIC_` portent
  leur nature dans leur nom ;
- **elle ne rend aucun verdict de conformité.**

### Le garde-fou qui **manquait**

🔴 Les trois facettes de preuve (`generation`, `persistance`, `relecture`)
étaient codées en dur, et **aucun test ne les confrontait au schéma copié**. Un
renommage **cohérent** — schéma *et* donnée — aurait fait lire `None` partout :
toutes les topologies se seraient arrêtées à `observe`, et la suite serait
restée **verte**.

🟢 Fermé par `verifier_la_compatibilite`, et éprouvé par deux cas : le renommage
du seul schéma est attrapé plus tôt par le chargeur, le renommage cohérent est
attrapé par la porte.

### La chaîne

```
python scripts/joindre_topologies.py            # produit jointure/…/2026-12-02/
python scripts/joindre_topologies.py --verifier  # la porte contre la dérive

# recopier les sources canoniques -- DÉCISION d'opérateur
python scripts/reconcilier_registre_capacites.py --source <dépôt> --copier \
    --chemin-source registre/neomundi/2026-12-02/capacites.json
python scripts/reconcilier_matrice_topologies.py --source <dépôt> --copier
```

### Le terrain MED, et ce qu'il n'établit pas

🔴 **MED ne relève l'état d'aucune durée du catalogue.** Il mesure le temps
**machine** (0,617 s), un **plancher** du résiduel ; le temps **humain actif** —
celui qu'on paie — n'est pas mesuré.

⚠ **Les maillons mesurés de cette chaîne sont l'axe topologie** (44 phases
résolues contre des octets) **et la voie de production** (déclarée capacité par
capacité). Les heures, elles, restent `simule`.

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

## 10. `E4` — le diagnostic DÉCLARATIF de l'infrastructure

🟢 **En service depuis le 2026-12-02.** Six questions, et un premier résultat
utile. Le contrat vit dans `src/neomundi_coverage/diagnostic.py` ; il
**traduit** les réponses en deux objets que les moteurs savent déjà consommer —
un **profil** et une **`Situation`** — et il ne calcule rien.

| il fait | il ne fait pas |
|---|---|
| lire des vocabulaires **fermés** dans les artefacts canoniques | en retaper un seul |
| refuser une réponse hors domaine, **en la nommant** | la corriger |
| porter le **niveau de connaissance** de chaque champ | le déduire |
| **nommer** une contradiction | la trancher |
| laisser `inconnu` produire une **fourchette** | lui donner une valeur par défaut |

### 🔴 Trois absences qui ne se confondent pas

C'est le cœur du lot, et la raison pour laquelle une liste vide ne suffit pas.

| la réponse | ce qu'elle dit | `connecteur` devient |
|---|---|---|
| `[]` | « je n'en ai **aucune** » | `indisponible` — absence **constatée** |
| `null` | « je ne **sais pas** » | `inconnu` — absence d'**information** |
| `["n8n"]` | « j'ai n8n » | **dérivé** de la matrice |

⚠ Confondre les deux premières annoncerait une couverture de **zéro** à un
client dont on ignore simplement l'infrastructure — et zéro se lit comme un
résultat.

### 🔴 « Déclarée présente » n'est pas « opérationnelle »

`crewai` porte **2** topologies qualifiées et **0** observante. Une intégration
déclarée présente produit donc une **réserve nommée**, et `connecteur` sort
`indisponible` — **dérivé de la matrice**, pas supposé.

### Les deux axes d'état, et les mélanger serait la faute

| domaine | ce qu'il qualifie |
|---|---|
| `NIVEAUX_DE_CONNAISSANCE` | **comment on sait** un fait sur l'infrastructure |
| `economie.ETATS` | **comment on sait** un nombre |

⚠ `declare` et `mesure` figurent dans les deux, et n'y portent pas le même
objet. 🔴 En `E4`, un champ déclaré ne pouvait porter que **`declare`** :
accepter `derive` tout en refusant `inspecte` aurait été incohérent — ni l'un ni
l'autre n'avait de mécanisme **côté déclaration**. La seule dérivation de la
chaîne porte sur la source `connecteur`, et c'est la **matrice** qui la fait.

🟢 **`E5` a levé une moitié de ce refus, pas les deux.** `inspecte` est entré
dans le domaine d'un champ — un mécanisme le produit désormais — et il n'y entre
**pas seul** : un champ qui s'en réclame doit **nommer le constat** qui
l'établit. `derive` reste refusé sur un champ, pour la raison inchangée
ci-dessus. Voir la section 11.

### Les six infrastructures de qualification, et ce qu'elles rendent

| infrastructure | heures évitées · médian | réserves | contradictions |
|---|---|---|---|
| `aucune-integration-compatible` | **0,00 h** | 0 | 0 |
| `informations-contradictoires` | **0,00 h** | 0 | 1 |
| `integration-declaree-NON-operationnelle` | **0,00 h** | 1 | 0 |
| `multiagents-et-multi-integrations` | **93,03 h** | 1 | 0 |
| `partiellement-renseignee` | **0,00 ,, 93,03 h** | 0 | 0 |
| `une-integration-compatible-declaree` | **27,88 h** | 0 | 0 |

🟢 **Aucune économie n'est fabriquée là où aucune source n'est déclarée** :
trois des six rendent `0,00 h` dans les **trois** scénarios. Et le cas
`partiellement-renseignee` — celui d'un premier entretien — rend la fourchette
la plus large, parce que les **trois** sources y sont inconnues.

### 🔴 Ce que `E4` n'établit pas

Qu'une heure soit **mesurée** (`E6`), qu'un prix existe, ou qu'une
correspondance ait été relue par un juriste. Les six infrastructures de cette
section sont **synthétiques** : elles éprouvent le contrat et la chaîne, elles
n'établissent rien sur un marché.

⚠ « Qu'une situation soit **inspectée** » figurait dans cette liste jusqu'au
`E5` du 2026-12-02 ; ce n'est plus vrai, et deux déclarations de la flotte le
démontrent sur des octets réels. La section 11 dit à quelles conditions.

```sh
python scripts/diagnostiquer.py                # produit diagnostic/resultats/
python scripts/diagnostiquer.py --verifier     # la porte contre la derive
python scripts/rendre_diagnostic.py            # la surface privee
```

## 11. `E5` — du **déclaré** à l'**inspecté**

🟢 **En service depuis le 2026-12-02.** `src/neomundi_coverage/inspection.py`
tire des **constats** d'artefacts réels et les **fusionne** avec la déclaration
du client. Il ne crée **aucun moteur** : il alimente le contrat déjà posé en
`E4`, et la `Situation` continue d'être bâtie par `vers_situation`.

### Les deux mécanismes réutilisés, et leurs périmètres opposés

| mécanisme | ce qu'il établit | périmètre |
|---|---|---|
| **20 relevés d'exécution** du registre canonique | une intégration a été exercée **pour de vrai** contre la production | 🔴 `banc_neomundi` |
| **une projection de dossier** (248 observations) | des observations **existent** | 🟢 `dossier_client` |

🔴 **Le périmètre décide, et il est LU dans l'artefact** — `role:
devrel-verify*`, `excluded_from`. Un constat du banc NeoMundi établit ce que
*nous* savons faire, **jamais** ce qui tourne chez un client : il est donc
**écarté**, et son exclusion est **nommée**. Une exclusion qu'on ne voit pas est
une couverture qu'on surestime.

### 🔴 Le périmètre ne suffit pas : il faut le **sujet**

`dossier_client` dit la **nature** du sujet, jamais son **identité**. La
première version appliquait le constat du dossier témoin aux **six**
infrastructures synthétiques — mesuré. Un constat porte donc un `sujet`, et une
déclaration peut porter une clef **optionnelle** `artefacts_du_client` qui dit
quels artefacts sont les siens.

⚠ **Sans cette liaison, aucun constat ne s'applique**, et c'est le bon
défaut : supposer qu'un dossier trouvé est le sien serait la faute symétrique de
celle que le périmètre empêche. `connecteur` y est **refusé** comme clef.

### Les six règles de la fusion

| # | le cas | ce qui arrive |
|---|---|---|
| 0 | le **sujet** n'est pas un artefact de ce client | écarté, et nommé |
| 1 | le **périmètre** ne couvre pas le client | écarté, et nommé |
| 2 | le constat est **périmé** au seuil déclaré | signalé, et non appliqué |
| 3 | il **confirme** la déclaration | la source monte à `inspecte` |
| 4 | il **résout** un `inconnu` | la source monte à `inspecte` |
| 5 | il **contredit** une déclaration ferme | la source passe à `inconnu` |

🔴 **`inconnu` n'est pas une affirmation.** Le traiter comme un désaccord
rendrait une fourchette là où un fait établi existe — la première version du
module faisait exactement cette faute. 🔴 Et un **désaccord ne tranche pas** :
les deux versions sont conservées, la fourchette s'**ouvre**. Préférer l'une en
silence effacerait soit la parole du client, soit un fait vérifiable.

### 🔴 Les trois non-implications, chacune **mesurée**

**présente ⇒ active** — non. Un `dry_run` soumet **zéro** observation. Neuf
intégrations ont un relevé réel ; `crewai` n'en a **aucun**, et c'est un fait
sur *nous*.

**active ⇒ observante** — non. Un relevé peut soumettre et voir ses phases
**refusées** : 4 soumises et 4 refusées sur le même relevé n8n.

**observante ⇒ toutes ses capacités démontrées** — non. Le palier retient la
**plus démontrée** des topologies câblées, facette par facette.

### ⚠ `EVPACK-004`, et où il mord exactement

La clef `exhaustivite` du schéma du dossier porte deux valeurs —
`declaree_par_la_route` et `non_etablie` — et une **projection** ne la porte
pas. Sans elle, tout constat tiré d'un dossier est un **échantillon**, et
**aucune affirmation de période** n'est permise.

🔴 **La source `connecteur` n'est donc PAS inspectable depuis un dossier** :
sur les 248 observations réelles, **zéro** porte un champ `integration`.
L'attribution n'est pas reprojetée, et la déduire serait exactement le proxy
supprimé le 2026-12-02. Elle reste **dérivée de la matrice**.

### Les deux déclarations éprouvées sur des octets réels

| déclaration | ce qu'elle dit | ce que le constat fait | heures · médian |
|---|---|---|---|
| `dossier-REELLEMENT-inspecte` | « je ne **sais pas** » | il **résout** → `inspecte` | **55,77 h**, serrée |
| `dossier-declare-absent-mais-CONSTATE` | « je n'en ai **pas** » | il **contredit** → `inconnu` | **27,88 ,, 55,77 h** |

🟢 Les **six** infrastructures de la section 10 rendent **exactement** les
mêmes heures qu'en `E4` : aucune ne nomme d'artefact qui soit le sien, donc
aucun constat ne s'y applique. C'est la preuve que l'inspection n'arrose pas.

### 🔴 Aucune économie n'est créée par un constat

L'axe de **connaissance** et l'axe **économique** sont indépendants et ne se
somment **jamais**. Monter à `inspecte` ne change **aucun** état économique :
les heures restent `simule` — elles viennent de durées `estime` combinées à des
paramètres de modèle — et le prix reste `non_calculable`, faute de prix déclaré.

⚠ Et la propriété qui compte dans l'autre sens : un **désaccord ouvre** la
fourchette. S'il la resserrait, l'outil récompenserait le désaccord.

### Ce que `E5` n'établit pas

| non établi | pourquoi |
|---|---|
| qu'une intégration tourne **chez un client** | aucun constat client n'existe encore ; le banc est exclu par son périmètre |
| qu'un dossier couvre une **période** | `EVPACK-004` : la projection ne porte pas `exhaustivite` |
| quelle **intégration** a produit une observation | 0 sur 248 portent l'attribution |
| qu'une heure soit **mesurée** | c'est `E6`, et aucune durée n'est chronométrée |

```sh
python -m pytest tests/test_inspection_e5.py -q      # 30 epreuves
python scripts/reconcilier_releves.py --source <depot>  # 0/1/2/3, jamais muet
```

## 12. `E6-CONSTRUCTION` — le dispositif expérimental

🟢 **En service depuis le 2026-12-02.** Un professionnel indépendant peut
désormais conduire une campagne comparative, et ses résultats peuvent nourrir
le catalogue des durées **sans qu'une ligne du moteur change**.

🔴 **Deux jalons, et ils ne se confondent pas.** `E6-CONSTRUCTION` — le
dispositif, construit et qualifié — est **close**. `E6-QUALIFICATION` —
l'acquisition de résultats auprès de professionnels réels — reste **ouverte**,
et son seul obstacle est l'absence de participants.

### Ce qui existait déjà, et n'a pas été reconstruit

| mécanisme | état au DIAG |
|---|---|
| moteur économique, six états ordonnés, propagation par le minimum | 🟢 réutilisé tel quel |
| catalogue des durées, avec un **état par durée** | 🟢 il acceptait déjà une mesure sans changement |
| banc machine, reproductible | 🟢 réutilisé |
| `importer_grille_c06.py` — le chemin d'import | 🟢 **existait**, 387 lignes, et il fonctionnait |
| `experimentation.py` — protocole, deux bras, porte anti-fuite de corpus | 🟢 réutilisé |
| provenance : fiches, réconciliations, `verifier_provenances.py` | 🟢 réutilisé |

⚠ **Aucun moteur parallèle, aucun référentiel redondant.** Le lot a ajouté une
**enveloppe** et un **contrat de sortie** ; il n'a rien recalculé.

### 🔴 Le défaut le plus grave du dispositif, et il était antérieur

L'import tamponnait `mesure` sur les durées **inventées** de la grille
d'épreuve, au seul vu du nombre de séances. **Trois séances inventées**
produisaient un état qui garantit *« chronométré, avec protocole et au moins
trois répétitions »*.

⚠ Le décompte de séances mesure l'**étendue** ; il ne dit **rien** de la
**provenance** des nombres. Une campagne déclare donc sa `nature`, et la nature
**plafonne** l'état :

| nature | plafond | pourquoi |
|---|---|---|
| `synthetique` | `simule` | une cohérence interne de modèle, rien de plus |
| `terrain` | `mesure` | si trois répétitions au moins, par couple tâche × bras |

🔴 **`simule` et non `estime`** pour une synthétique : `estime` est *« un dire
d'expert interne ; une personne en répond »*. Personne ne répond d'un nombre
inventé pour éprouver un chemin d'import.

### Trois colonnes exigées puis jamais lues

| colonne | ce qu'elle vaut | ce qu'elle ne faisait pas |
|---|---|---|
| `ordre_des_bras` | la seule défense contre l'effet d'apprentissage | 🔴 acceptée, jamais contrôlée |
| `elements_attendus` / `elements_produits` | de quoi **contrôler** l'équivalence | 🔴 acceptées, jamais comparées |

🔴 **Une colonne exigée puis ignorée est pire qu'une colonne absente** : elle
fait croire à l'opérateur que l'information sert. `equivalence_tenue` restait un
`oui` auto-déclaré, alors que les deux décomptes le démentent parfois.

### L'enveloppe : déclarer une campagne

`src/neomundi_coverage/campagne.py`. Sept conditions **obligatoires**, quatre
domaines fermés, sept facteurs de biais **avec le sens de chacun**, et une
recevabilité **dérivée** — jamais déclarée.

| verdict | ce qu'il veut dire |
|---|---|
| `recevable` | les conditions tiennent |
| `degradee` | elle se tient, un affaiblissement **nommé** voyage avec elle |
| `irrecevable` | une condition indispensable manque — rien n'en sort |

⚠ **`degradee` n'est pas une politesse.** Refuser une campagne non
contrebalancée gaspillerait une donnée rare ; l'accepter en silence
surévaluerait le gain.

🔴 **Aucun défaut sur les booléens de biais.** Un défaut à `false` déclarerait
*à la place* du participant — et dans le sens qui **flatte** la mesure.

### L'intégration au catalogue : outillée, et toujours une décision

`scripts/integrer_mesures_au_catalogue.py` **propose**, et n'applique qu'avec
`--appliquer`. Il n'écrase **jamais** le catalogue : il en écrit un **nouveau,
daté**, parce qu'une estimation passée doit rester explicable.

Six refus, chacun nommé : un état autre que `mesure` · une campagne
irrecevable · une tâche inconnue · **un bras sans son jumeau** (🔴 un `assiste`
seul donne une durée, pas un gain) · un résiduel **supérieur** à la référence
(⚠ la mesure dit l'inverse du modèle — un fait à lire, pas à intégrer) · une
**régression d'état**.

### Le contrat de sortie, et le niveau de qualification

`contrat-restitution/neomundi.restitution-1.contrat.json` et
`src/neomundi_coverage/restitution.py`. **Six blocs**, contrôle **exact**, et
**aucun calcul** : le module *assemble* ce que la chaîne a déjà produit.

Le **niveau de qualification** est dérivé du **minimum** de trois axes qui ne se
somment jamais — économique, connaissance, expérimental — et les axes
**limitants** sortent avec lui.

🔴 **Au 2026-12-02, les 24 restitutions publiées rendent toutes `simulation`**,
limitées par l'axe **économique**. ⚠ Monter la connaissance à `inspecte` ne le
change pas : les heures viennent de durées `estime` combinées à des paramètres
de modèle.

🔴 **`mesure_humaine` et `valide_par_un_tiers` sont HORS PORTÉE**, et le contrat
le dit. Le domaine décrit ce que le contrat sait **porter**, pas ce que le
dispositif sait **produire**.

### Le protocole, destiné à une personne extérieure

[`experimentation/PROTOCOLE_COMPARATIF.md`](experimentation/PROTOCOLE_COMPARATIF.md).
Douze sections : les quatre profils, les trois grandeurs, les sept tâches, le
contrebalancement expliqué **concrètement**, les critères de qualité et comment
ils sont **contrôlés**, les exclusions, les **sept** facteurs de biais avec leur
sens, les deux bornes, la marche à suivre, et ce que le protocole **ne peut pas
établir**.

🟢 **Deux des sept biais vont dans le sens qui nous défavorise.** Les nommer
tous les sept, et pas seulement les cinq flatteurs, est la seule façon de rendre
un résultat discutable.

### Ce que `E6-CONSTRUCTION` n'établit pas

| non établi | pourquoi |
|---|---|
| qu'une durée ait été **réellement** chronométrée | une grille remplie de mémoire produit la même forme, et aucun contrôle mécanique ne les distingue |
| qu'une **mesure humaine** existe | aucune campagne de terrain n'a eu lieu : c'est `E6-QUALIFICATION` |
| qu'une **surface** consomme le contrat de sortie | il est `NON TESTÉ` du point de vue d'un consommateur réel |
| qu'un gain mesuré se **transporte** d'une tâche à l'autre | les tâches non mesurées restent `estime`, durée par durée, jamais par lot |

```sh
python -m pytest tests/test_campagne_e6.py -q              # 29 epreuves
python scripts/importer_grille_c06.py --grille <g.csv> --campagne <c.json>
python scripts/integrer_mesures_au_catalogue.py            # propose, n applique pas
python scripts/assembler_restitution.py --verifier         # la porte contre la derive
```
