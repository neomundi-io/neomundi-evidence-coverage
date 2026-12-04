# Scénario 5 — Fournisseur de modèles IA

*Scénario illustratif construit pour les besoins de cette analyse. Aucune
entreprise nommée dans les références ci-dessous n'est cliente de NeoMundi ;
elles n'attestent que la réalité du besoin métier dans le secteur.*

## Cas d'usage et rôle réglementaire

Entreprise qui entraîne et publie son propre modèle de langage à usage
général (GPAI), mis à disposition par API ou en poids ouverts.

Rôle réglementaire : **fournisseur de modèle d'IA à usage général (GPAI)**
au sens du Chapitre V. Hypothèse retenue : le modèle reste sous le seuil
de présomption de l'art. 51(2) — cas de la grande majorité des
fournisseurs hors laboratoires de pointe. **Correction de portée** : rester
sous ce seuil crée seulement une **présomption simple** contre la
qualification « capacités à fort impact » au titre de l'art. 51(1)(a) — ce
n'est pas une exclusion absolue de l'art. 55. La Commission conserve le
pouvoir, à l'art. 51(1)(b), de désigner un modèle comme présentant un
risque systémique d'office ou sur alerte qualifiée du groupe scientifique,
sur la base des critères de l'Annexe XIII, indépendamment du seuil de
calcul. Sous cette réserve, l'hypothèse de travail retenue est que l'art.
55 ne s'applique pas ; seul l'art. 53 s'applique.

**Références sectorielles** (réalité du besoin métier, secteur — pas NeoMundi) :
1. Stanford HAI, *2026 AI Index Report* : paysage concurrentiel des
   fournisseurs de modèles de fondation (OpenAI, Anthropic, Google, xAI,
   Meta, DeepSeek, Mistral entre autres), avec chute mesurée du score
   moyen de transparence (de 58 à 40/100) — illustre un besoin réel et
   croissant de documentation vérifiable, au cœur de l'art. 53.
   [hai.stanford.edu/ai-index/2026-ai-index-report](https://hai.stanford.edu/ai-index/2026-ai-index-report)
2. Commission européenne, *Guidelines on the scope of the obligations for
   providers of general-purpose AI models* (18 juillet 2025, C(2025) 5045
   final) : détaille les obligations de l'art. 53 (documentation technique,
   processus d'entraînement et d'essai, résultats d'évaluation, politique
   de droit d'auteur, résumé du contenu d'entraînement) et les exemptions
   pour les modèles open source. [PDF officiel ai-act-service-desk.ec.europa.eu](https://ai-act-service-desk.ec.europa.eu/sites/default/files/2025-07/guidelines_on_the_scope_of_the_obligations_for_generalpurpose_ai_models_established_by_regulation_1cx2atxgq79us4n3x8jfgyy1qlm_118340-3.pdf)

## Articles EU AI Act effectivement applicables

Texte vérifié sur [EUR-Lex, CELEX:32024R1689](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32024R1689).

- **Art. 51(2)** (texte exact) : *« A general-purpose AI model shall be
  presumed to have high impact capabilities ... when the cumulative amount
  of computation used for its training measured in floating point
  operations is greater than 10^25 »* — seuil de présomption du risque
  systémique. Correction de forme par rapport à la version précédente :
  le texte source rend ce nombre « 1025 », qui est en réalité **10 puissance
  25** et non « mille vingt-cinq » — ambiguïté de transcription corrigée
  ici.
- **Art. 53(1)(a)** (texte exact, extrait) : *« providers of general-purpose
  AI models shall draw up and keep up-to-date the technical documentation
  of the model, including its training and testing process and the
  results of its evaluation »*.
- **Correction** : l'art. 52 n'est **pas** une procédure de confirmation
  d'absence de risque. Son texte (« Where a general-purpose AI model meets
  the condition referred to in Article 51(1), point (a), the relevant
  provider shall notify the Commission ») déclenche une **obligation de
  notification** uniquement lorsque le seuil est atteint — il ne s'engage
  pas, et ne « confirme » rien, pour un fournisseur qui reste en-dessous.
  Retiré de la liste des articles applicables à ce scénario ; il le
  deviendrait seulement si le modèle approchait ou dépassait le seuil.
- Art. 51(1)-(2) (classification), 53 (ensemble), 56 (codes de pratique
  volontaires).

## Chaîne de correspondance vérifiable

```
Besoin métier (Stanford HAI : score de transparence moyen en baisse,
  58 → 40/100 en 2026)
  → Art. 51(2) + art. 53(1)(a) (EUR-Lex CELEX:32024R1689 ; lignes
    directrices Commission européenne, 18 juillet 2025)
  → Capability Matrix : CAP-EVIDENCE-ASSEMBLAGE-DE-DOSSIER,
    CAP-PROTO-CHAINE-SANS-NOMMER-DE-DATASET, CAP-STATION-GEL-ET-REGISTRE,
    CAP-PROV-VERSION-DE-MESURE
    → https://neomundi-io.github.io/neomundi-evidence-gateway/capability-matrix/
  → Evidence Coverage : art. 53 « correspondance technique, preuve
    expérimentale validée »
    → https://neomundi-io.github.io/neomundi-evidence-gateway/evidence-coverage/
  → Topologie techniquement transférable : TOPO-MLFLOW-OPENAI-AUTOLOG-CHAT
    (statut démontré — capture automatique des appels et de leurs réponses
    à des fins d'évaluation, le patron technique d'une campagne d'essai)
    → https://neomundi-io.github.io/neomundi-evidence-gateway/topologies/
  → Mesure expérimentale : 1 260 tours réels sur 3 modèles GPAI (voir
    ci-dessous)
```

## Preuves techniques disponibles — exemples chiffrés réels

- **Art. 53(1)(a) (démontré sur de vrais modèles GPAI, transférable au
  cas d'un fournisseur de modèle)** : protocole d'évaluation reproductible
  et chiffré, exécuté sur des modèles GPAI réels — panel santé (PubMedQA,
  100 items × 3 bras × 3 fournisseurs) : **900/900 tours, 0 échec, coût
  0,298872 $, durée 7 394,2 s** ; panel juridique (CUAD, 40 items) :
  **360/360 tours, 0 échec, coût 0,157441 $, durée 16 644,2 s**. Modèles
  réellement évalués : OpenAI gpt-4o-mini, Anthropic claude-haiku-4-5,
  DeepSeek (2026-12-03).
- Assemblage du dossier de preuves (`CAP-EVIDENCE-ASSEMBLAGE-DE-DOSSIER`),
  chaîne de qualification indépendante du jeu de données
  (`CAP-PROTO-CHAINE-SANS-NOMMER-DE-DATASET`), gel de lot avec registre
  (`CAP-STATION-GEL-ET-REGISTRE`).

**Précision sur la portée de cette preuve** : ces campagnes évaluent des
modèles GPAI *de tiers* (OpenAI, Anthropic, DeepSeek) depuis l'extérieur,
via leur API publique. Elles démontrent que le protocole fonctionne sur
un modèle GPAI réel servi en production — mais un fournisseur qui
voudrait documenter SON PROPRE modèle de la même façon devrait exécuter
cette même campagne sur son propre point d'accès, ce qui n'a pas encore
été fait.

**Limite honnête (ce qui manque)** : le processus d'ENTRAÎNEMENT du modèle
lui-même — NeoMundi observe un modèle en service, il ne sait rien de sa
fabrication. La documentation du processus d'entraînement reste
entièrement à la charge du fournisseur.

Source : `EU_AI_ACT_NEOMUNDI.xlsx` ; démonstration publique :
[docs/demo](https://neomundi-io.github.io/neomundi-evidence-gateway/demo/).

## Capacités : démontrées dans ce métier / transférables / à démontrer

- **Démontrées dans ce métier** (évaluation d'un modèle GPAI réel) :
  exécution de campagne d'évaluation chiffrée (coût, durée, taux d'échec)
  sur trois modèles GPAI réels — mais depuis l'extérieur, pas pour le
  compte du fournisseur du modèle lui-même.
- **Techniquement transférables** : assemblage de dossier (art. 11),
  chaîne de qualification indépendante du jeu de données.
- **À démontrer** : exécution de cette même campagne sur le point d'accès
  propre d'un fournisseur de GPAI, pour alimenter directement sa
  documentation art. 53 ; aucune piste technique pour documenter le
  processus d'entraînement lui-même (hors périmètre structurel).

## Tâches à réaliser sans NeoMundi

- Documentation du processus d'entraînement et des jeux de données
  utilisés (art. 53(1)(a), première moitié).
- Politique de conformité au droit d'auteur, y compris réservations de
  droits (art. 53(1)(c)).
- Résumé public du contenu utilisé pour l'entraînement, selon le modèle
  fourni par le Bureau de l'IA (art. 53(1)(d)).
- Vérification périodique du seuil de calcul (art. 51(1)-(2)) ; et, si le
  seuil venait à être atteint ou approché, la notification à la Commission
  exigée par l'art. 52(1) dans les deux semaines.

## Tâches automatisées avec NeoMundi

- Exécution et documentation de campagnes d'évaluation reproductibles du
  modèle en service, avec coût, durée et taux d'échec réels.
- Assemblage d'un dossier de résultats d'évaluation signé, utilisable en
  annexe de la documentation technique de l'art. 53.

## Heures économisées — ESTIMATION (non mesurée, non sourcée)

Hypothèses **non adossées à une publication externe** — paramètres
modifiables d'un futur simulateur :

| Tâche | Base manuelle estimée | Avec NeoMundi | Fréquence | Gain estimé |
|---|---|---|---|---|
| Campagne d'évaluation manuelle (conception, exécution, dépouillement) | 50 h | 10 h (configuration + relecture du rapport) | 1x / version majeure (hypothèse : 3/an) | ~120 h / an |
| Compilation des résultats d'évaluation dans la documentation art. 53 | 16 h | 4 h | 3x / an | ~36 h / an |

**Total estimé : ~156 h/an.** Hypothèse : 3 versions majeures publiées par
an — aucune source externe ne l'établit. Non mesuré sur un déploiement
réel de fournisseur GPAI ; la documentation de l'entraînement, qui
représente l'essentiel de la charge de l'art. 53, n'est pas réduite par
NeoMundi.

## Obligations restant à la charge de l'entreprise

Documentation du processus d'entraînement, politique de droit d'auteur,
résumé public du contenu d'entraînement, vérification du seuil de risque
systémique, et — si ce seuil est dépassé — l'ensemble des obligations de
l'art. 55 (hors périmètre de ce scénario).
