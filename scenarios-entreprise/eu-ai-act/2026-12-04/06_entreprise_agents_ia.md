# Scénario 6 — Entreprise utilisant des agents IA

*Scénario illustratif construit pour les besoins de cette analyse. Aucune
entreprise nommée dans les références ci-dessous n'est cliente de NeoMundi ;
elles n'attestent que la réalité du besoin métier dans le secteur.*

## Correction technique apportée à cette fiche

La version précédente mettait en avant la topologie **n8n** comme preuve
principale pour un scénario d'« agents IA ». C'était une extrapolation
imprécise : le nœud n8n qualifié (`TOPO-N8N-HTTP-REQUEST-USAGE-
FOURNISSEUR`) est un connecteur d'automatisation de workflow en aval d'un
appel HTTP, pas un framework d'agent. Le registre de topologies qualifie
par ailleurs, et à un niveau de preuve supérieur (**E2** contre **E2**
mais avec un `Agent` et un `Runner` réels, pas un simple nœud HTTP), une
topologie **openai-agents** — un framework d'agents au sens propre.
Celle-ci est désormais la preuve principale ; n8n reste cité comme
preuve secondaire d'automatisation de workflow, pas comme un framework
d'agent.

## Cas d'usage et rôle réglementaire

Entreprise qui déploie des agents IA internes (copilotes métier,
automatisation de tickets) construits avec un framework d'agent
(OpenAI Agents SDK ou équivalent), appelant des fournisseurs de modèles
externes — sans interaction directe avec le grand public.

Rôle réglementaire : **déployeur de systèmes d'IA non classés à haut
risque** (usage interne, pas de cas Annexe III). Si un agent venait à
interagir directement avec des clients externes, l'art. 50 s'ajouterait
immédiatement — à vérifier au cas par cas selon l'usage réel de chaque
agent.

**Références sectorielles** (réalité du besoin métier, secteur — pas NeoMundi) :
1. Gartner, *2026 CIO and Technology Executive Survey* (2 501 dirigeants
   technologiques interrogés) : 17 % des organisations ont déjà déployé
   des agents IA en production, 42 % prévoient de le faire dans les 12
   mois. [gartner.com/en/articles/hype-cycle-for-agentic-ai](https://www.gartner.com/en/articles/hype-cycle-for-agentic-ai)
2. McKinsey, *The State of AI: Global Survey 2026* (1 719 répondants, 97
   pays) : la part des organisations qui déploient des agents à l'échelle
   dans au moins une fonction est passée de 27 % à 40 % en un an, les
   fonctions IT, gestion des connaissances et ingénierie logicielle étant
   les plus citées — exactement le profil « copilote interne » de ce
   scénario. [mckinsey.com/.../the-state-of-ai](https://www.mckinsey.com/capabilities/quantumblack/our-insights/the-state-of-ai)

## Articles EU AI Act effectivement applicables

Texte vérifié sur [EUR-Lex, CELEX:32024R1689](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32024R1689).

- **Art. 4** (texte exact) : *« Providers and deployers of AI systems
  shall take measures to ensure, to their best extent, a sufficient level
  of AI literacy of their staff ... »*.
- **Art. 50(1)** (uniquement si un agent interagit directement avec des
  tiers).

**Précision confirmée** : sans classification à haut risque, la majorité
du Chapitre III (art. 6 à 27) ne s'applique pas à ce scénario tel que
décrit. Point déjà correctement écarté dans la version précédente.

## Chaîne de correspondance vérifiable

```
Besoin métier (McKinsey : 40 % des organisations déploient des agents à
  l'échelle dans au moins une fonction ; Gartner : 17 % en production)
  → Art. 4 (+ art. 50 conditionnel) (EUR-Lex CELEX:32024R1689)
  → Capability Matrix : CAP-INTEG-SPAN-SANS-AFFIRMER-LE-SERVI,
    CAP-SDK-MESURER-SANS-JAMAIS-LEVER, CAP-PROV-VERSION-DE-MESURE
    → https://neomundi-io.github.io/neomundi-evidence-gateway/capability-matrix/
  → Evidence Coverage : art. 15 (volontaire) « correspondance technique,
    preuve expérimentale validée »
    → https://neomundi-io.github.io/neomundi-evidence-gateway/evidence-coverage/
  → Topologie DÉMONTRÉE : TOPO-OPENAIAGENTS-RESPONSES-MODEL (statut
    démontré, niveau de preuve E2 — un `Agent` et un `Runner` réels du
    SDK openai-agents 0.26.0, sur la route par défaut OpenAIResponsesModel)
    → https://neomundi-io.github.io/neomundi-evidence-gateway/topologies/
  → Mesure expérimentale : 4 appels de modèle réels relus comme persistés
    (voir ci-dessous)
```

## Preuves techniques disponibles — exemples chiffrés réels

- **Topologie openai-agents réellement qualifiée**
  (`TOPO-OPENAIAGENTS-RESPONSES-MODEL`, statut `demontre`, niveau de
  preuve **E2**) : deux exécutions simples et une exécution avec outil
  d'un `Agent` réel, par le `Runner` réel, sur `OpenAIResponsesModel`
  (openai-agents 0.26.0) — **quatre appels de modèle relus comme
  persistés**.
- **Topologie n8n réellement qualifiée** (`TOPO-N8N-HTTP-REQUEST-USAGE-
  FOURNISSEUR`, statut `demontre`, niveau de preuve **E2**), citée comme
  preuve secondaire d'automatisation de workflow (pas un framework
  d'agent) : **4 observations réelles**, sur n8n 2.50.5 / Node 24.22.1 /
  Windows, un seul fournisseur local.
- **Topologie CrewAI connue mais à un niveau de preuve inférieur**
  (`TOPO-CREWAI-BUS-D-EVENEMENTS`, statut `demontre`, niveau **E1**
  seulement) : vingt-quatre cas déterministes hors ligne, **contre un
  bouchon local** — CrewAI lui-même n'est pas importé dans cette preuve.
  Citée pour mémoire, pas comme preuve de qualité équivalente.
- Les mêmes mesures de cohérence/stabilité/hallucination que les autres
  scénarios s'appliquent à tout texte produit par un agent (208
  observations réelles, 7 fournisseurs — campagne `med-v1-qualification`,
  transférable).

Source : `docs/data/topologies.json` ; démonstration publique :
[docs/topologies](https://neomundi-io.github.io/neomundi-evidence-gateway/topologies/).

## Capacités : démontrées dans ce métier / transférables / à démontrer

- **Démontrées dans ce métier** : instrumentation d'un agent réel
  (`Agent`/`Runner` openai-agents) avec quatre appels de modèle relus
  comme persistés — c'est une preuve de bout en bout, mais sur un
  échantillon de démonstration, pas une campagne de volume.
- **Techniquement transférables** : mesure de cohérence/stabilité/
  hallucination (art. 15), déjà démontrée sur 208 observations dans un
  autre domaine.
- **À démontrer** : passage à l'échelle au-delà de l'échantillon de
  démonstration ; qualification du chemin d'identifiants n8n si ce
  connecteur est retenu en complément ; toute preuve CrewAI au niveau E2
  (la preuve actuelle utilise un bouchon local, pas un appel réel).

## Tâches à réaliser sans NeoMundi

- Former le personnel qui conçoit et exploite ces agents (art. 4).
- Vérifier, agent par agent, si l'un d'eux interagit avec le public et
  bascule donc sous l'art. 50.
- Qualifier à l'échelle de production le framework d'agent retenu
  au-delà de l'échantillon de démonstration actuel (4 appels).

## Tâches automatisées avec NeoMundi

- Mesure de la qualité des réponses produites par chaque agent, sans
  modifier son comportement en production — démontré sur le `Runner`
  openai-agents réel.
- Traçabilité de chaque appel agent→fournisseur, avec déclaration
  explicite de ce qui est mesuré et de ce qui ne l'est pas.

## Heures économisées — ESTIMATION (non mesurée, non sourcée)

Hypothèses **non adossées à une publication externe** — paramètres
modifiables d'un futur simulateur :

| Tâche | Base manuelle estimée | Avec NeoMundi | Fréquence | Gain estimé |
|---|---|---|---|---|
| Diagnostic d'un agent qui produit des réponses dégradées | 1-2 jours (logs épars, pas de signal centralisé) | 2-3 h (dossier de mesure disponible) | 4-6 fois / an (hypothèse, proportionnel au nombre d'agents) | ~40 h / an |
| Audit qualité périodique des agents en production | 1 jour / trimestre | 2 h / trimestre | 4x / an | ~24 h / an |

**Total estimé : ~64 h/an.** Hypothèse : parc d'agents de taille modeste
(quelques agents en production), sans incident majeur — aucune source
externe ne l'établit. Non mesuré sur un déploiement réel ; la preuve
topologique elle-même porte sur quatre appels de démonstration, pas une
campagne de volume.

## Obligations restant à la charge de l'entreprise

Formation à la culture de l'IA du personnel concerné (art. 4),
vérification au cas par cas de l'exposition au public de chaque agent
(art. 50), et qualification à l'échelle de production du framework
d'agent retenu.
