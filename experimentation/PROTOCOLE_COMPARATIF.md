# Protocole comparatif — combien de temps coûte la preuve réglementaire

**Version `2026-12-02`. Document destiné à un professionnel indépendant.**

Vous allez accomplir **deux fois** le même travail documentaire : une fois comme
vous le faites d'habitude, une fois avec l'outil NeoMundi. L'objet de la mesure
est l'**écart**, et rien d'autre.

> 🔴 **Nous ne vous demandons pas de valider NeoMundi.** Nous vous demandons de
> chronométrer un travail. Si l'écart est nul, ou négatif, c'est un résultat —
> et le dispositif qui reçoit vos chiffres est construit pour l'accepter : il
> **refuse** d'intégrer une mesure où le temps assisté dépasse le temps manuel,
> plutôt que de la lisser.

---

## 1. Qui peut conduire cette campagne

| profil | ce qu'il apporte |
|---|---|
| **consultant conformité** | la pratique du dossier, et le sens de ce qu'un auditeur attend |
| **juriste** | la lecture de l'exigence, et la frontière entre documenter et affirmer |
| **DPO** | l'habitude du registre et de la preuve tenue dans le temps |
| **ingénieur** | la connaissance de ce que le système produit réellement |

**Compétence déclarée** : `junior`, `confirme` ou `senior`. ⚠ Vous la déclarez ;
nous ne l'évaluons pas. C'est pourquoi elle est **attribuable**, donc
contestable.

🔴 **Au moins deux participants distincts.** Trois séances d'une seule personne
mesurent *cette personne*. C'est une observation valable, et ce n'est pas une
mesure de la tâche.

### Ce que nous ne vous demandons jamais

Votre **nom**. La grille de collecte porte un identifiant de **rôle** —
`role-conf-1`, `role-dpo-2` — et l'import **refuse** une valeur contenant une
espace ou dépassant 24 caractères, précisément pour qu'un prénom suivi d'un nom
ne puisse pas y entrer. Une grille peut circuler ; une identité non.

---

## 2. Ce qui est mesuré, et ce qui ne l'est pas

### Les trois grandeurs, et elles ne se confondent jamais

| grandeur | ce qu'elle est | qui la note |
|---|---|---|
| **temps humain actif** | le temps où **vous** lisez, décidez, rédigez | vous, chronomètre en main |
| **temps écoulé** | de bout en bout, attentes comprises | vous, à l'horloge |
| **temps machine** | le temps qu'un outil met à rendre sa sortie | un script, pas vous |

🔴 **`temps écoulé ≥ temps humain actif`, toujours.** L'écart est l'attente, et
elle ne coûte rien. L'import **refuse** une ligne où l'écoulé est inférieur à
l'actif : ce n'est pas une faute de saisie bénigne, c'est le signe que l'une des
deux colonnes n'a pas été comprise.

🔴 **Le temps machine n'est pas le gain.** Mesuré sur un terrain réel, la chaîne
automatisée entière tourne en **0,617 s** contre **180 s** de résiduel supposé
pour la seule vérification — un facteur d'environ 290. Le temps résiduel assisté
vaut `machine + supervision`, et il est **presque entièrement de la
supervision**. C'est elle qu'il faut chronométrer, et c'est pourquoi ce
protocole existe.

### Les deux bras

| bras | ce que vous faites |
|---|---|
| `manuel` | le travail tel que vous le faites aujourd'hui, avec vos outils habituels |
| `assiste` | le même travail, avec NeoMundi |

---

## 3. Les tâches

Le catalogue porte **sept** tâches. Une campagne n'en couvre que celles qu'elle
**nomme**, et les autres restent estimées — durée par durée, jamais par lot.

### Les tâches **par exigence** — à refaire pour chaque exigence

| tâche | ce qu'elle couvre |
|---|---|
| `TACHE-COLLECTE` | rassembler les éléments de preuve d'**une** exigence |
| `TACHE-STRUCTURATION` | les mettre en forme pour qu'un tiers les comprenne |
| `TACHE-VERIFICATION` | contrôler qu'ils disent bien ce qu'on leur fait dire |
| `TACHE-MAINTENANCE` | les reprendre quand le système ou l'exigence a bougé |

### Les tâches **par dossier** — une fois, quel que soit le nombre d'exigences

| tâche | ce qu'elle couvre |
|---|---|
| `TACHE-CONSOLIDATION` | assembler le dossier complet |
| `TACHE-PREPARATION-AUDIT` | le mettre en état d'être présenté |
| `TACHE-PRESENTATION` | le présenter, et répondre |

⚠ **Les tâches par dossier demandent une séance de plusieurs jours.** Une
première campagne peut légitimement les **exclure** — à condition de le déclarer
dans ses exclusions, et de ne pas présenter son résultat comme couvrant le
dossier entier.

---

## 4. Les conditions expérimentales

### L'ordre des bras, et c'est la condition la plus importante

| ordre | effet sur le résultat |
|---|---|
| `contrebalance` | 🟢 l'effet d'apprentissage est **neutralisé** |
| `manuel_d_abord` | ⚠ il **sous-estime** le gain si vous connaissez déjà l'exigence, et le **surestime** par familiarité acquise |
| `assiste_d_abord` | ⚠ il **surestime** le gain : le bras manuel profite de tout ce que le premier vous a appris |

🔴 **Comment contrebalancer, concrètement.** Avec deux participants et deux
exigences : le premier fait l'exigence A en manuel puis l'exigence B en assisté ;
le second fait A en assisté puis B en manuel. Chaque exigence est donc vue dans
les deux ordres, et l'apprentissage s'annule au lieu de s'additionner.

🔴 Une campagne qui n'est pas contrebalancée **n'est pas refusée** — elle sort
`degradee`, et son affaiblissement **voyage avec ses résultats** jusqu'à la
restitution finale. La refuser gaspillerait une donnée rare ; l'accepter en
silence fausserait tout ce qui en découle.

### Le délai entre les deux bras

**Déclarez-le**, en heures. Deux bras dans la même séance dégradent le second
par fatigue — ce qui *sous-estime* le gain quand l'assisté passe en second. Un
délai de 24 h est un bon défaut. ⚠ Une latence non déclarée fait sortir la
campagne `degradee`, parce que la fatigue ne peut alors pas être écartée.

### Le choix des exigences

🔴 **Tirez-les, et déclarez comment.** Choisir les exigences que NeoMundi couvre
le mieux surestime le gain, et c'est le biais le plus facile à commettre de
bonne foi. Un tirage sur le périmètre entier, déclaré dans la campagne, l'écarte.

⚠ Une campagne qui ne nomme **aucune** exigence sort `degradee` : le biais de
sélection ne peut alors pas être jugé.

### Ce que nous vous demandons de ne PAS savoir

**L'hypothèse que la campagne teste.** Un participant qui sait ce qu'on cherche à
démontrer peut l'orienter sans intention. Si vous lisez ce document en tant que
participant et non en tant qu'organisateur, vous en savez déjà assez — et la
campagne doit déclarer `attente_de_resultat` comme **non maîtrisé**.

---

## 5. Les critères de qualité du livrable

🔴 **Sans eux, l'écart de durée ne mesure pas un gain : il mesure deux travaux
différents.** Un bras rapide qui produit moins n'a rien gagné.

| critère | ce qu'il exige |
|---|---|
| `elements_de_preuve_tous_presents` | tous les éléments attendus sont là |
| `tracabilite_vers_la_source` | chaque élément renvoie à ce dont il est tiré |
| `relecture_par_un_pair` | un autre professionnel l'a relu |
| `livrable_presentable_a_un_auditeur` | vous le présenteriez tel quel |

### Comment ils sont **contrôlés**, et non crus

Pour chaque séance, vous notez `elements_attendus` et `elements_produits`. 🔴 Si
vous déclarez l'équivalence tenue alors que les décomptes la démentent, **la
ligne est écartée** — avec sa raison.

⚠ Ces deux colonnes existaient dans la grille depuis le début et **n'étaient
jamais relues** avant le lot `E6`. Une colonne exigée puis ignorée est pire
qu'une colonne absente : elle fait croire à l'opérateur que l'information sert.

---

## 6. Les exclusions

Ce que la campagne **s'interdit** de compter, et pourquoi.

| exclu | pourquoi |
|---|---|
| le temps d'**installation** et d'instrumentation | 🔴 c'est un coût d'intégration, porté par le jeu d'hypothèses économiques — pas par une tâche récurrente |
| le temps de **formation** à NeoMundi | 🔴 l'inclure mélangerait un coût unique à un temps récurrent, et pénaliserait le bras assisté une seule fois pour toujours |
| les **incidents** techniques | notez-les dans la colonne `incident` : la ligne reste, et l'incident est visible |

⚠ **Déclarez vos propres exclusions.** Une exclusion déclarée est contestable ;
une exclusion tacite est invisible.

---

## 7. Les sept facteurs de biais, et le sens de chacun

Le dispositif demande que **chacun** soit déclaré — même pour dire qu'il n'est
pas maîtrisé. 🔴 Un facteur absent est **invisible**, là où un facteur déclaré
non maîtrisé reste contestable.

| facteur | sens du biais |
|---|---|
| **effet d'apprentissage** | 🔴 surestime, si l'assisté passe en second |
| **familiarité avec l'outil** | surestime : un utilisateur formé n'est pas le client médian |
| **familiarité avec le référentiel** | ⚠ **sous-estime** : le bras manuel est anormalement rapide |
| **attente de résultat** | surestime, sans intention |
| **sélection des exigences** | surestime |
| **interruption et multitâche** | aucun effet sur l'actif, fort sur l'écoulé — c'est pourquoi les deux sont collectés |
| **fatigue** | sous-estime, si l'assisté passe en second |

🟢 **Deux de ces sept biais vont dans le sens qui nous défavorise.** Les nommer
tous les sept, et pas seulement les cinq flatteurs, est la seule façon de rendre
un résultat discutable.

---

## 8. Combien de séances

| borne | valeur | pourquoi |
|---|---|---|
| séances par couple **tâche × bras** | **3 minimum** | 🔴 en dessous, la durée sort `declare` et non `mesure` : une mesure sans étendue n'est qu'une observation |
| participants **distincts** | **2 minimum** | en dessous, la campagne est `irrecevable` |

⚠ Les deux bornes répondent à des questions différentes — l'**étendue** et la
**pluralité**. Trois séances d'une personne ne satisfont pas la seconde.

---

## 9. La marche à suivre

1. **Déclarez la campagne** : référentiel, tâches, exigences, participants,
   ordre des bras, critères de qualité, exclusions, les sept biais, la latence.
   🔴 `nature: terrain` — et non `synthetique`, qui est réservé aux campagnes
   d'épreuve du dispositif et plafonne les résultats à `simulation`.
2. **Chronométrez.** Une ligne par séance, par tâche et par bras.
3. **Laissez les cases vides vides.** 🔴 Une case vide est une **information** :
   la durée reste estimée. Remplie de mémoire, elle devient une **fausse
   mesure** — et aucun contrôle mécanique ne les distingue. C'est la limite
   propre à toute donnée déclarative, et la seule défense est votre honnêteté.
4. **Importez** : `python scripts/importer_grille_c06.py --grille <votre.csv>
   --campagne <votre-campagne.json> --ecrire`
5. **Lisez les refus.** Chaque ligne écartée dit pourquoi. Une campagne dont
   beaucoup de lignes sont écartées n'est pas un échec : c'est un protocole à
   resserrer avant la séance suivante.
6. **Proposez l'intégration** : `python scripts/integrer_mesures_au_catalogue.py`.
   Il **propose** et n'applique qu'avec `--appliquer`, et il n'écrase jamais le
   catalogue existant — il en écrit un nouveau, daté.

---

## 10. 🔴 Ce que ce protocole ne peut pas établir

| non établi | pourquoi |
|---|---|
| qu'une durée ait **réellement** été chronométrée | une grille remplie de mémoire produit exactement la même forme |
| que la **compétence déclarée** soit exacte | nous l'enregistrons, nous ne l'évaluons pas |
| qu'un gain mesuré sur ces tâches se **transporte** aux autres | le catalogue en porte sept ; les non mesurées restent estimées |
| qu'un gain mesuré sur ce référentiel vaille pour un **autre** | les tâches se ressemblent, les exigences non |
| que le **résiduel partiel** soit mesuré | une campagne exerce un niveau de couverture ; déduire l'autre serait une extrapolation non déclarée |
| qu'un gain **documentaire** soit un gain de **conformité** | le dispositif ne rend aucun verdict juridique, à aucune étape |

---

## 11. Ce que vous recevrez en retour

L'artefact de vos mesures, avec :

- la **médiane**, le minimum et le maximum par couple tâche × bras ;
- l'**état** de chaque durée — `mesure` au-delà de trois séances, `declare` en
  dessous ;
- la liste des lignes **écartées**, chacune avec sa raison ;
- l'empreinte `sha256` de votre grille et de votre déclaration de campagne, de
  sorte que le résultat soit **rejouable à l'octet** ;
- la **recevabilité** de la campagne, et si elle est dégradée, par quoi.

⚠ Et une chose qu'il ne portera pas : votre nom.

---

## 12. L'état du dispositif au 2026-12-02

| | |
|---|---|
| le chemin d'acquisition | 🟢 **construit et éprouvé** de bout en bout |
| la déclaration de campagne et sa recevabilité | 🟢 construites |
| l'intégration au catalogue | 🟢 outillée, et reste une **décision** |
| le contrat de sortie vers une surface | 🟢 construit, `NON TESTÉ` par un consommateur réel |
| une campagne de **terrain** | 🔴 **aucune**. C'est la seule chose qui manque |

🔴 **Tout ce qui précède a été éprouvé sur une campagne synthétique**, qui
traverse le dispositif entier et ressort plafonnée à `simulation` — par
construction, et c'est le garde-fou le plus important du lot. Le dispositif
attend des participants, pas du code.
