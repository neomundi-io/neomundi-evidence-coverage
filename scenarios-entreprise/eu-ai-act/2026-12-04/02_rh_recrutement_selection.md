# Scénario 2 — RH / Recrutement : sélection de candidats

*Scénario illustratif construit pour les besoins de cette analyse. Aucune
entreprise nommée dans les références ci-dessous n'est cliente de NeoMundi ;
elles n'attestent que la réalité du besoin métier dans le secteur.*

## Cas d'usage et rôle réglementaire

Entreprise privée qui utilise un outil de présélection de CV et un agent
conversationnel d'entretien automatisé (résumé de profil, questions
scriptées, synthèse pour le recruteur). L'outil est acheté à un éditeur
tiers ; l'entreprise instrumente elle-même les sorties du chatbot
d'entretien en complément, indépendamment de ce que l'éditeur fournit.

Rôle réglementaire : **déployeur** d'un système à haut risque (Annexe III,
point 4(a)). L'éditeur de l'outil est le fournisseur.

**Références sectorielles** (réalité du besoin métier, secteur — pas NeoMundi) :
1. SHRM, *2025 Talent Trends* (2 040 professionnels RH interrogés) : 43 %
   des organisations utilisent l'IA pour des tâches RH (contre 26 % en
   2024), 69 % des professionnels RH l'utilisent en recrutement, 44 % pour
   le tri de CV. [shrm.org/topics-tools/research/2025-talent-trends](https://www.shrm.org/topics-tools/research/2025-talent-trends)
2. Eurofound, *Algorithmic management in European workplaces* (29 oct.
   2026, European Working Conditions Survey 2024) : 18 % des salariés de
   l'UE déclarent que l'affectation de leurs tâches est déterminée par un
   programme informatique — la gestion algorithmique visée par l'Annexe
   III, point 4. [eurofound.europa.eu](https://www.eurofound.europa.eu/en/publications/all/algorithmic-management-in-european-workplaces)

## Articles EU AI Act effectivement applicables

Texte vérifié sur [EUR-Lex, CELEX:32024R1689](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32024R1689).

- **Annexe III, point 4(a)** (texte exact) : *« AI systems intended to be
  used for the recruitment or selection of natural persons, in particular
  to place targeted job advertisements, to analyse and filter job
  applications, and to evaluate candidates »*.
- Art. 6(2) (classification), 13 (transparence reçue du fournisseur), 26
  (obligations du déployeur), 50(1) (si l'agent conversationnel interagit
  directement avec le candidat).

**Précision confirmée** : l'art. 27(1) ne vise, hors organismes publics ou
entités privées chargées d'un service public, que les cas de l'Annexe III
**5(b) et (c)** (crédit, assurance) — le recrutement (point 4) n'y figure
pas. Une entreprise privée de recrutement ordinaire n'est donc PAS
soumise à la FRIA. C'était déjà correctement écarté dans la version
précédente de cette fiche ; confirmé ici à l'alinéa près.

## Chaîne de correspondance vérifiable

```
Besoin métier (SHRM 43 %, Eurofound 18 % des salariés UE)
  → Annexe III, 4(a) (EUR-Lex CELEX:32024R1689)
  → Capability Matrix : CAP-MES-SIGNAL-COHERENCE, CAP-MES-ABSENCE-PAR-SIGNAL,
    CAP-TRAC-EMPREINTE-D-OBSERVATION, CAP-MCP-SURFACE-SANS-ASSESSMENT
    → https://neomundi-io.github.io/neomundi-evidence-gateway/capability-matrix/
  → Evidence Coverage : art. 12, 15, 26 « correspondance technique, preuve
    expérimentale validée » ; art. 13 « correspondance déclarée, preuve
    expérimentale à démontrer »
    → https://neomundi-io.github.io/neomundi-evidence-gateway/evidence-coverage/
  → Topologie techniquement transférable : TOPO-OPENAIAGENTS-RESPONSES-MODEL
    (statut démontré — agent conversationnel via l'OpenAI Agents SDK, le
    patron technique d'un chatbot d'entretien)
    → https://neomundi-io.github.io/neomundi-evidence-gateway/topologies/
  → Mesure expérimentale : 208 observations réelles, campagne
    med-v1-qualification ; registre baromètre métier (voir ci-dessous)
```

## Preuves techniques disponibles — exemples chiffrés réels

⚠️ Aucune campagne réelle n'a mesuré un outil de recrutement. Les données
ci-dessous sont **techniquement transférables**, pas démontrées dans ce
métier.

- **Art. 15 (transférable)** : mêmes mesures de cohérence/hallucination
  que pour tout texte généré — 208 observations réelles, 7 fournisseurs,
  moyenne `coherence_score` 0,8071 (campagne `med-v1-qualification`,
  domaine médical).
- **Art. 26 (transférable)** : mécanisme de déclaration d'absence éprouvé
  en production réelle (216 observations/6 jours, 129 mesurées, pannes
  documentées — RAPPORT_METEO_PUBLIQUE_2026-11-22).
- **Art. 12 (infrastructure, domaine-agnostique)** : registre append-only
  chaîné, ~2 450 enregistrements, signature détachée par enregistrement
  (observation VERITAS du 2026-11-08, exemple réel : appel Anthropic
  claude-sonnet-5-5, 34/133 jetons, signature Ed25519).

**Limite honnête (art. 13)** : le mécanisme d'exposition de la mesure à un
agent (MCP) existe en code et en test, mais aucun appel réel n'a été
trouvé dans les dépôts explorés à ce jour — à démontrer, pas encore
prouvé.

Source : `EU_AI_ACT_NEOMUNDI.xlsx`, colonne « Preuve expérimentale réelle » ;
démonstration publique : [docs/demo](https://neomundi-io.github.io/neomundi-evidence-gateway/demo/).

## Capacités : démontrées dans ce métier / transférables / à démontrer

- **Démontrées dans ce métier** : aucune.
- **Techniquement transférables** : mesure de cohérence/hallucination
  d'un résumé ou d'une synthèse d'entretien générée (art. 15), registre
  append-only signé (art. 12), déclaration d'absence (art. 26), la
  topologie d'agent conversationnel (OpenAI Agents SDK) elle-même
  démontrée sur un autre cas d'usage.
- **À démontrer** : exposition réelle d'une mesure à un agent via MCP
  (art. 13) ; exécution d'une campagne sur un chatbot de recrutement
  réel.

## Tâches à réaliser sans NeoMundi

- Vérifier que l'outil acheté respecte les exigences de l'Annexe III par
  son fournisseur (documentation technique, déclaration UE) — NeoMundi ne
  peut pas attester de la conformité du produit d'un tiers qu'il
  n'observe pas.
- Désigner les personnes en charge de la supervision humaine du processus
  de recrutement.
- Informer les représentants du personnel et les candidats conformément
  aux obligations propres au droit du travail.
- Vérifier au cas par cas si l'entreprise entre dans le périmètre de
  l'art. 27 (organisme public, service public délégué).

## Tâches automatisées avec NeoMundi

- Mesure continue et indépendante de la cohérence et de la fiabilité
  factuelle des résumés/synthèses générés par l'outil de recrutement.
- Journalisation signée de chaque interaction candidat-chatbot.
- Déclaration honnête des échecs de mesure côté fournisseur du chatbot
  (aucune mesure gonflée en silence).

## Heures économisées — ESTIMATION (non mesurée, non sourcée)

Hypothèses **non adossées à une publication externe** — paramètres
modifiables d'un futur simulateur :

| Tâche | Base manuelle estimée | Avec NeoMundi | Fréquence | Gain estimé |
|---|---|---|---|---|
| Audit ponctuel qualité des résumés générés | 3 h / audit | 0,5 h (lecture du rapport) | 1x / mois | ~30 h / an |
| Journalisation manuelle des interactions candidat | 2 h / semaine | automatique | 52 semaines | ~100 h / an |

**Total estimé : ~130 h/an.** Hypothèse : volume de recrutement moyen
(quelques centaines d'entretiens assistés par an), sans audit externe
imposé. Chiffre non mesuré sur un déploiement réel, aucune source externe
ne l'établit.

## Obligations restant à la charge de l'entreprise

Vérification de la conformité du fournisseur de l'outil, supervision
humaine effective des décisions de recrutement, information des candidats
et des représentants du personnel, et — le cas échéant seulement —
l'analyse d'impact sur les droits fondamentaux.
