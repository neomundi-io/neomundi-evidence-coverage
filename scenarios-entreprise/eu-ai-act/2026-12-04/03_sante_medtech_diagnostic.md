# Scénario 3 — Santé / MedTech : assistance au diagnostic

*Scénario illustratif construit pour les besoins de cette analyse. Aucune
entreprise nommée dans les références ci-dessous n'est cliente de NeoMundi ;
elles n'attestent que la réalité du besoin métier dans le secteur.*

## Cas d'usage et rôle réglementaire

Éditeur MedTech qui commercialise un logiciel d'aide au diagnostic basé sur
un modèle de langage (analyse de dossiers patients, réponse à des questions
cliniques de type QCM, rédaction de synthèses). Le logiciel est un
dispositif médical (SaMD) au sens du règlement (UE) 2017/745.

Rôle réglementaire : **fournisseur** d'un système à haut risque — haut
risque de plein droit par l'art. 6(1) de l'EU AI Act (composant de sécurité
d'un dispositif soumis à évaluation de conformité par un tiers au titre du
règlement MDR), et non par l'Annexe III.

**Références sectorielles** (réalité du besoin métier, secteur — pas NeoMundi) :
1. FDA, *List of Artificial Intelligence-Enabled Medical Devices* : 1 614
   dispositifs autorisés recensés au 4 sept. 2026, dont 76 % en radiologie ;
   335 décisions en 2025, année record. Marché mondial, dont une large
   part commercialisée aussi dans l'UE sous MDR. [fda.gov/.../list-artificial-intelligence-enabled-medical-devices](https://www.fda.gov/medical-devices/artificial-intelligence-enabled-medical-devices/list-artificial-intelligence-enabled-medical-devices)
2. MDCG 2025-6, *Interplay between the Medical Devices Regulations and the
   Artificial Intelligence Act* (Commission européenne, 19 juin 2025) :
   confirme que la classification MDR/IVDR détermine le classement à haut
   risque au titre de l'art. 6(1), et que l'art. 8(2) permet d'intégrer la
   documentation AI Act dans la documentation MDR existante. [PDF officiel health.ec.europa.eu](https://health.ec.europa.eu/document/download/b78a17d7-e3cd-4943-851d-e02a2f22bbb4_en?filename=mdcg_2025-6_en.pdf)

## Articles EU AI Act effectivement applicables

Texte vérifié sur [EUR-Lex, CELEX:32024R1689](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32024R1689).

- **Annexe I, Section A, point 11** (texte exact) : *« Regulation (EU)
  2017/745 ... on medical devices »* — figure dans la liste des
  législations d'harmonisation de l'Union dont dépend l'art. 6(1).
- **Art. 6(1)** : haut risque lorsque le système d'IA est un composant de
  sécurité d'un produit soumis à évaluation de conformité par un tiers au
  titre d'une législation listée à l'Annexe I — confirmé applicable ici,
  et non l'Annexe III.
- **Art. 8(2)** (confirmé par MDCG 2025-6) : les fournisseurs peuvent
  intégrer les processus de test et de documentation exigés par l'AI Act
  dans la documentation déjà requise par le MDR, pour éviter la
  duplication — base de l'argument « le dossier NeoMundi en est une
  annexe » utilisé plus bas.
- Art. 9-15 (exigences techniques), 16-21, 43 (évaluation de conformité
  MDR), 47, 72, 73.

Aucune erreur trouvée dans la version précédente de cette fiche ; la
référence à l'art. 8(2) est une précision ajoutée, confirmée par la
source officielle MDCG 2025-6.

## Chaîne de correspondance vérifiable

```
Besoin métier (FDA : 1 614 dispositifs IA autorisés, 335 en 2025)
  → Annexe I §A.11 + art. 6(1) + art. 8(2) (EUR-Lex CELEX:32024R1689 ;
    MDCG 2025-6)
  → Capability Matrix : CAP-MES-SIGNAL-STABILITE, CAP-MES-SIGNAL-COHERENCE,
    CAP-MES-SIGNAL-HALLUCINATION, CAP-EVIDENCE-ASSEMBLAGE-DE-DOSSIER
    → https://neomundi-io.github.io/neomundi-evidence-gateway/capability-matrix/
  → Evidence Coverage : art. 11, 12, 15, 72 « correspondance technique,
    preuve expérimentale validée ». **Correction : l'art. 26 (obligations
    DU DÉPLOYEUR) a été retiré de cette chaîne** — ce scénario décrit un
    fournisseur qui commercialise le dispositif, pas l'établissement de
    santé qui l'exploite ; lui seul serait déployeur au sens de l'art. 26.
    → https://neomundi-io.github.io/neomundi-evidence-gateway/evidence-coverage/
  → Topologie techniquement transférable : TOPO-LANGCHAIN-RAG-PAR-ANCETRE
    (statut démontré — génération augmentée par un corpus de référence, le
    patron technique d'une réponse clinique ancrée dans un dossier patient)
    → https://neomundi-io.github.io/neomundi-evidence-gateway/topologies/
  → Mesure expérimentale DANS CE MÉTIER : 900 tours réels, panel santé
    PubMedQA ; 178 mesures réelles vérifiées (voir ci-dessous)
```

## Preuves techniques disponibles — exemples chiffrés réels

C'est le **seul des six scénarios où la donnée expérimentale citée est
directement dans le domaine métier** (santé/QCM clinique), et non
seulement transférable par construction.

- **Art. 15 (démontré dans ce métier)** : campagne payante réelle « panel
  santé » (PubMedQA, 100 items × 3 bras × 3 fournisseurs) : **900/900
  tours exécutés, 0 échec, coût 0,298872 $, durée 7 394,2 s** (OpenAI
  gpt-4o-mini, Anthropic claude-haiku-4-5, DeepSeek — 2026-12-03).
- **Art. 15 (démontré dans ce métier, approfondi)** : audit indépendant
  de 178 mesures réelles sur 6 fournisseurs (campagnes
  `grounded-med-complet-defauts-*`, appels des 29-30 octobre 2026, gelées
  le 5 novembre, revérifiées le 7 novembre — 12 PASS / 0 FAIL / 3 NON
  TESTÉ). Formule de stabilité vérifiée PASS sur 178/178 mesures, 0
  écart. Corrélation instabilité↔stabilité : -0,0336. 16 cas marqués
  incorrects examinés un par un contre la référence MedMCQA.
- **Art. 11 (infrastructure, domaine-agnostique)** : dossier signé
  assemblé à partir de 248 observations réelles, couverture Annexe IV
  corrigée sur preuve (V1→V3) — mais ce dossier démonstrateur n'est pas
  lui-même un dossier clinique.
- **Art. 72 (infrastructure, domaine-agnostique)** : cycle de
  surveillance continue (OCTOPUS, créneaux fixes 12:00/18:00 UTC, ~182
  jours d'exécution) — exécuté sur un fournisseur généraliste, pas sur un
  dispositif médical en production.

Source : `EU_AI_ACT_NEOMUNDI.xlsx` ;
`INSIGHTS/2026-11-07_MED_16_REPONSES_INCORRECTES/` ; démonstration
publique : [docs/demo](https://neomundi-io.github.io/neomundi-evidence-gateway/demo/).

## Capacités : démontrées dans ce métier / transférables / à démontrer

- **Démontrées dans ce métier** : mesure de cohérence/stabilité/
  hallucination sur des questions cliniques réelles (900 + 178
  observations, panels PubMedQA/MedMCQA) — c'est le cas le plus abouti
  des six scénarios.
- **Techniquement transférables** : assemblage de dossier signé (art. 11),
  cycle de surveillance continue (art. 72) — prouvés en infrastructure,
  pas encore sur un dispositif médical réellement commercialisé.
- **À démontrer** : exécution de la chaîne complète (mesure → dossier
  signé → couverture Annexe IV) sur un dispositif médical identifié,
  intégré selon le patron RAG démontré (TOPO-LANGCHAIN-RAG-PAR-ANCETRE) ;
  évaluation de conformité elle-même, hors capacité technique de
  NeoMundi.

## Tâches à réaliser sans NeoMundi

- Évaluation de conformité avec un organisme notifié (art. 43) :
  procédure MDR, hors capacité technique de NeoMundi (capacité manquante
  confirmée).
- Déclaration UE de conformité (art. 47) et marquage CE physique du
  dispositif.
- Système de gestion des risques et de management de la qualité
  (art. 9, 17) propres au dispositif médical.
- Qualification de la gravité d'un incident et son signalement motivé à
  l'autorité de surveillance du marché (art. 73) : jugement humain, non
  automatisable.
- Gouvernance des données d'entraînement du modèle clinique (art. 10).

## Tâches automatisées avec NeoMundi

- Mesure continue de l'exactitude comportementale (cohérence, stabilité,
  absence d'hallucination) sur les réponses cliniques générées, avec
  statistiques reproductibles.
- Assemblage et signature du dossier de preuves techniques (Annexe IV),
  pouvant s'intégrer dans la documentation MDR existante (art. 8(2)).
- Journalisation et surveillance post-commercialisation continues, avec
  détection d'absence de mesure plutôt que silence.

## Heures économisées — ESTIMATION (non mesurée, non sourcée)

Hypothèses **non adossées à une publication externe** — paramètres
modifiables d'un futur simulateur :

| Tâche | Base manuelle estimée | Avec NeoMundi | Fréquence | Gain estimé |
|---|---|---|---|---|
| Campagne de validation statistique avant mise à jour | 40 h (conception + dépouillement manuel) | 8 h (configuration + relecture) | 4x / an (mises à jour trimestrielles) | ~128 h / an |
| Préparation du dossier technique pour l'organisme notifié | 60 h | 15 h (le dossier NeoMundi en est une annexe, art. 8(2)) | 1x / an | ~45 h / an |
| Surveillance post-commercialisation continue | 8 h / semaine | 1,5 h / semaine | 52 semaines | ~340 h / an |

**Total estimé : ~510 h/an.** Hypothèses : 4 mises à jour majeures par an,
un cycle de certification annuel, revue hebdomadaire de surveillance —
aucune source externe ne les établit. Non mesuré sur un déploiement
MedTech réel ; le dossier technique final reste rédigé et porté par le
fournisseur.

## Obligations restant à la charge de l'entreprise

Évaluation de conformité avec organisme notifié, déclaration UE, marquage
CE, système de gestion des risques et de la qualité, gouvernance des
données d'entraînement, qualification et signalement des incidents
graves. NeoMundi documente la mesure comportementale ; il ne certifie pas
le dispositif.
