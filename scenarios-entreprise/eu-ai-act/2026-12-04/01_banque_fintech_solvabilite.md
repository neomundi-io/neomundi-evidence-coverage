# Scénario 1 — Banque / Fintech : évaluation de solvabilité

*Scénario illustratif construit pour les besoins de cette analyse. Aucune
entreprise nommée dans les références ci-dessous n'est cliente de NeoMundi ;
elles n'attestent que la réalité du besoin métier dans le secteur.*

## Cas d'usage et rôle réglementaire

Fintech qui développe et exploite son propre système d'octroi de crédit : un
moteur de scoring classique, assisté d'un module IA générative qui rédige
l'explication de décision remise au client (motif de refus, résumé des
pièces justificatives analysées). C'est ce module génératif, et lui seul,
qui entre dans le périmètre technique de NeoMundi.

Rôle réglementaire : **fournisseur ET déployeur** du même système à haut
risque (elle le construit et l'exploite). Catégorie Annexe III, point 5(b).

**Références sectorielles** (réalité du besoin métier, secteur — pas NeoMundi) :
1. EBA, *Rising application of AI in EU banking and payments sector* (25 sept. 2025) : 92 % des banques de l'UE déploient de l'IA, l'évaluation de solvabilité et le scoring crédit figurant parmi les usages dominants. [PDF officiel](https://www.eba.europa.eu/sites/default/files/2025-09/146b3558-d026-47bf-a872-f05e93ed30d2/Rising%20application%20of%20AI%20in%20EU%20banking%20and%20payments%20sector.pdf)
2. EBA, *Factsheet — AI Act implications for the EU banking and payments sector* (21 nov. 2025) : confirme que l'évaluation de solvabilité est classée à haut risque et introduit des garanties supplémentaires pour ces systèmes. [Index officiel des factsheets EBA](https://www.eba.europa.eu/factsheets?text=&document_type=5606&media_topics=All)

## Articles EU AI Act effectivement applicables

Texte vérifié directement sur le règlement (UE) 2024/1689 consolidé —
[EUR-Lex, CELEX:32024R1689](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32024R1689).

- **Annexe III, point 5(b)** (texte exact) : *« AI systems intended to be
  used to evaluate the creditworthiness of natural persons or establish
  their credit score, with the exception of AI systems used for the
  purpose of detecting financial fraud »* — classe le système à haut
  risque de plein droit.
- **Art. 27(1)** (texte exact) : la FRIA s'applique *« [to] deployers of
  high-risk AI systems referred to in points 5(b) and (c) of Annex III »*
  **quel que soit leur statut public ou privé** — contrairement à la
  clause générale de l'art. 27(1) qui, elle, ne vise que les organismes de
  droit public ou les entités privées assurant un service public pour les
  autres catégories de l'Annexe III.
- Art. 6(2) (classification via Annexe III), 9, 10, 11, 12, 13, 14, 15,
  16-21 (obligations du fournisseur), 26 (obligations du déployeur),
  43/47/49 (évaluation de conformité, déclaration UE, enregistrement).

Aucune erreur trouvée dans la version précédente de cette fiche sur ce
point ; les citations ci-dessus en sont la vérification à l'alinéa.

## Chaîne de correspondance vérifiable

```
Besoin métier (EBA, 92 % des banques UE) 
  → Annexe III, 5(b) + art. 27(1) (EUR-Lex CELEX:32024R1689)
  → Capability Matrix : CAP-MES-SIGNAL-COHERENCE, CAP-MES-SIGNAL-HALLUCINATION,
    CAP-EVIDENCE-ASSEMBLAGE-DE-DOSSIER, CAP-TRAC-EMPREINTE-D-OBSERVATION
    → https://neomundi-io.github.io/neomundi-evidence-gateway/capability-matrix/
  → Evidence Coverage : art. 11, 12, 15, 26, 72 classés « correspondance
    technique avec témoin », 6 dont 15 et 26 avec preuve expérimentale
    validée → https://neomundi-io.github.io/neomundi-evidence-gateway/evidence-coverage/
  → Topologie techniquement transférable : TOPO-LANGCHAIN-LCEL-CHAINE-SIMPLE
    (statut démontré, intégration d'une chaîne de génération de texte simple —
    le patron technique d'un module d'explication de décision)
    → https://neomundi-io.github.io/neomundi-evidence-gateway/topologies/
  → Mesure expérimentale : 208 observations réelles, campagne
    med-v1-qualification (voir ci-dessous)
```

## Preuves techniques disponibles — exemples chiffrés réels

⚠️ **Aucune des données ci-dessous n'a été mesurée sur un système de
scoring ou d'explication de crédit réel.** Toutes proviennent de
campagnes déjà exécutées dans d'autres domaines (santé, principalement) et
sont **techniquement transférables** à un module génératif bancaire parce
que le mécanisme de mesure (cohérence, hallucination d'un texte généré)
est indépendant du domaine métier du texte observé — mais cela reste à
démontrer sur un texte d'explication de crédit réel.

- **Art. 15 (transférable)** : 208 observations réelles mesurées sur 7
  fournisseurs d'IA (campagne `med-v1-qualification`, domaine médical),
  `coherence_score` moyen 0,8071 (min 0,7138 / max 0,8767). Démontre que
  le mécanisme de mesure de cohérence est opérationnel et reproductible
  sur plusieurs moteurs — pas qu'il a été exercé sur un texte financier.
- **Art. 12 (infrastructure, domaine-agnostique)** : registre de
  production chaîné, ~2 450 enregistrements fin novembre 2026
  (`ledger.jsonl`, 9,4 Mo), chaîne vérifiée sans anomalie.
- **Art. 26 (transférable)** : pipeline collecte→mesure→déclaration
  d'absence tournant en production réelle (216 observations/6 jours, 129
  effectivement mesurées, pannes fournisseur documentées plutôt que
  masquées — `anthropic`/`mistral`/`moonshot`, campagne baromètre métier,
  RAPPORT_METEO_PUBLIQUE_2026-11-22).
- **Art. 11 (infrastructure, domaine-agnostique)** : dossier signé de 248
  observations réelles, corrigé sur preuve (V1→V3), avec couverture
  Annexe IV déclarée par exigence.

Source : `EU_AI_ACT_NEOMUNDI.xlsx`, colonne « Preuve expérimentale réelle » ;
démonstration publique : [docs/demo](https://neomundi-io.github.io/neomundi-evidence-gateway/demo/).

## Capacités : démontrées dans ce métier / transférables / à démontrer

- **Démontrées dans ce métier** : aucune. Aucune campagne réelle sur un
  cas bancaire ou de crédit n'a été exécutée à ce jour.
- **Techniquement transférables** (mécanisme prouvé ailleurs, applicable
  par construction) : mesure de cohérence/hallucination d'un texte généré
  (art. 15), assemblage de dossier signé (art. 11), registre append-only
  (art. 12), déclaration d'absence (art. 26).
- **À démontrer** : exécution d'une campagne réelle sur un module
  d'explication de crédit effectif ; qualification de la topologie
  d'intégration retenue (LangChain ou équivalent) sur ce cas précis.

## Tâches à réaliser sans NeoMundi

- Construction et validation statistique du moteur de scoring lui-même
  (le cœur du système, hors périmètre de mesure runtime).
- Système de gestion des risques (art. 9) et de management de la qualité
  (art. 17) : processus organisationnels, non automatisables.
- Analyse d'impact sur les droits fondamentaux (art. 27) : rédaction du
  contenu (processus, catégories de personnes, risques spécifiques).
- Évaluation de conformité (art. 43), déclaration UE (art. 47),
  enregistrement (art. 49) : actes juridiques et administratifs.
- Gouvernance des données d'entraînement du scoring (art. 10) : le dataset
  d'entraînement reste hors du champ mesuré par NeoMundi.

## Tâches automatisées avec NeoMundi

- Mesure continue de la cohérence et de l'hallucination des textes
  explicatifs générés, à chaque décision.
- Assemblage automatique du dossier de preuves (art. 11), signé,
  vérifiable par un tiers sans lui faire confiance.
- Journalisation append-only et déclaration honnête des absences de
  mesure (art. 12, 26).
- Alimentation continue de la documentation de surveillance
  post-commercialisation (art. 72), hors le verbe « analyser ».

## Heures économisées — ESTIMATION (non mesurée, non sourcée)

Hypothèses de calcul **non adossées à une publication externe** — à
traiter comme des paramètres modifiables d'un futur simulateur, pas comme
un résultat :

| Tâche | Base manuelle estimée | Avec NeoMundi | Fréquence | Gain estimé |
|---|---|---|---|---|
| Compilation documentation technique (art. 11) | 24 h / version | 4 h (relecture) | 1x / trimestre | ~80 h / an |
| Revue d'observabilité post-commercialisation | 6 h / semaine | 1 h / semaine | 52 semaines | ~260 h / an |
| Investigation d'une panne de mesure silencieuse | 12 h / incident | 1 h (détection immédiate) | 2 incidents / an (hypothèse) | ~22 h / an |

**Total estimé : ~360 h/an.** Hypothèses : cadence de revue hebdomadaire,
4 versions majeures par an, 2 incidents de ce type par an — paramètres à
ajuster, aucune source externe ne les établit. Aucune de ces heures n'a
été mesurée sur un déploiement client réel.

## Obligations restant à la charge de l'entreprise

Système de gestion des risques (art. 9), gouvernance des données
d'entraînement (art. 10), supervision humaine effective (art. 14),
analyse d'impact sur les droits fondamentaux (art. 27), évaluation de
conformité et déclaration UE (art. 43/47/49), et toute relecture
juridique — NeoMundi ne produit aucun verdict de conformité.
