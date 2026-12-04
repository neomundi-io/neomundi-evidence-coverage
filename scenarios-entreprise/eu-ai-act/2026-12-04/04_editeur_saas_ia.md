# Scénario 4 — Éditeur SaaS IA

*Scénario illustratif construit pour les besoins de cette analyse. Aucune
entreprise nommée dans les références ci-dessous n'est cliente de NeoMundi ;
elles n'attestent que la réalité du besoin métier dans le secteur.*

## Cas d'usage et rôle réglementaire

Éditeur qui commercialise un produit SaaS grand public (assistant de
rédaction, chatbot support client) construit au-dessus de modèles de
langage tiers (OpenAI, Anthropic, etc.) — il ne les entraîne pas, il les
orchestre.

Rôle réglementaire : **fournisseur d'un système d'IA**, non classé à haut
risque par défaut (ni Annexe III, ni Art. 6(1)). Il relève principalement
du Chapitre IV (transparence) et des dispositifs volontaires du
Chapitre V section 4 (codes de bonnes pratiques).

**Références sectorielles** (réalité du besoin métier, secteur — pas NeoMundi) :
1. Gartner, *Forecasts Worldwide AI Spending to Grow 47% in 2026* (19 mai
   2026) : dépense logicielle IA mondiale estimée à 458 Md$ en 2026 — la
   généralisation des produits SaaS IA comme catégorie de marché.
   [gartner.com/en/newsroom/press-releases/2026-05-19](https://www.gartner.com/en/newsroom/press-releases/2026-05-19-gartner-forecasts-worldwide-ai-spending-to-grow-47-percent-in-2026)
2. Commission européenne, *Guidelines on the transparency obligations
   under Article 50 AI Act* (20 juillet 2026, version finale) : confirme
   que les quatre obligations de transparence (interaction, marquage,
   reconnaissance d'émotion, hypertrucage) sont entrées en application le
   2 août 2026, celles de marquage de l'art. 50(2) s'appliquant aux
   systèmes déjà sur le marché à compter du 2 décembre 2026.
   [digital-strategy.ec.europa.eu](https://digital-strategy.ec.europa.eu/en/faqs/transparency-obligations-under-article-50-ai-act)

## Articles EU AI Act effectivement applicables

Texte vérifié sur [EUR-Lex, CELEX:32024R1689](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32024R1689).

- **Art. 50(1)** (texte exact) : *« Providers shall ensure that AI systems
  intended to interact directly with natural persons are designed and
  developed in such a way that the natural persons concerned are informed
  that they are interacting with an AI system »*.
- **Art. 50(2)** : marquage lisible par machine des contenus audio, image,
  vidéo et texte générés ou manipulés.
- Art. 95 (codes de conduite à application volontaire).

**Précision confirmée** : les art. 53/55 ne s'appliquent PAS à cet
éditeur — ils visent les fournisseurs du modèle (OpenAI, Anthropic), pas
l'intégrateur qui l'orchestre. Point déjà correctement écarté dans la
version précédente ; confirmé par le texte et par les lignes directrices
officielles de la Commission sur l'art. 50, qui distinguent explicitement
le rôle du fournisseur de système de celui du fournisseur de modèle.

## Chaîne de correspondance vérifiable

```
Besoin métier (Gartner : 458 Md$ de dépense logicielle IA en 2026)
  → Art. 50(1)-(2) (EUR-Lex CELEX:32024R1689 ; lignes directrices
    Commission européenne, 20 juillet 2026)
  → Capability Matrix : CAP-MES-SIGNAL-COHERENCE, CAP-MES-SIGNAL-HALLUCINATION,
    CAP-MES-ABSENCE-PAR-SIGNAL, CAP-PROV-VERSION-DE-MESURE
    → https://neomundi-io.github.io/neomundi-evidence-gateway/capability-matrix/
  → Evidence Coverage : art. 15, 72 « correspondance technique, preuve
    expérimentale validée » ; art. 50 absent du registre de capacités —
    capacité manquante confirmée
    → https://neomundi-io.github.io/neomundi-evidence-gateway/evidence-coverage/
  → Topologie techniquement transférable : TOPO-LITELLM-ROUTE-OPENAI-COMPATIBLE
    (statut démontré — routage multi-fournisseur via LiteLLM, le patron
    technique exact d'un éditeur qui bascule de backend sans perdre la
    mesure)
    → https://neomundi-io.github.io/neomundi-evidence-gateway/topologies/
  → Mesure expérimentale : 208 observations réelles, 7 fournisseurs ;
    baromètre métier (voir ci-dessous)
```

## Preuves techniques disponibles — exemples chiffrés réels

- **Art. 15 (transférable)** : 208 observations réelles sur 7 fournisseurs
  (OpenAI, Anthropic, DeepSeek, Google, Cohere, Infomaniak, Moonshot),
  `coherence_score` moyen 0,8071 — directement transférable à la mesure
  de la sortie du produit SaaS, quel que soit le modèle utilisé en
  arrière-plan.
- **Art. 72 (transférable)** : baromètre de production réel, 216
  observations/6 jours, 129 mesurées, pannes fournisseur documentées
  (19 échecs Moonshot) plutôt que masquées.
- **Topologie LiteLLM (démontrée, infrastructure)** : routage effectif
  vers une route compatible OpenAI, avec déclaration d'absence par signal
  — le mécanisme exact nécessaire pour continuer à mesurer après un
  changement de fournisseur.

**Limite honnête (art. 50)** : aucune capacité du registre ne produit
aujourd'hui le marquage lisible par machine des contenus générés exigé
par l'art. 50(2) — capacité manquante, confirmée, et cette échéance est
**déjà en vigueur** pour les nouveaux systèmes depuis le 2 août 2026, et
le sera pour les systèmes existants à compter du 2 décembre 2026 (source :
lignes directrices de la Commission ci-dessus) — l'absence de cette
capacité a donc un horizon réglementaire concret, pas seulement
théorique.

Source : `EU_AI_ACT_NEOMUNDI.xlsx` ; démonstration publique :
[docs/demo](https://neomundi-io.github.io/neomundi-evidence-gateway/demo/).

## Capacités : démontrées dans ce métier / transférables / à démontrer

- **Démontrées dans ce métier** : aucune.
- **Techniquement transférables** : mesure de cohérence/hallucination
  indépendante du fournisseur de modèle (art. 15), surveillance continue
  avec déclaration d'absence (art. 72), routage multi-fournisseur
  (topologie LiteLLM démontrée sur un autre cas d'usage).
- **À démontrer** : aucune piste technique identifiée pour l'art. 50(2)
  (marquage) — ce n'est pas une démonstration en attente, c'est une
  capacité absente du registre à ce jour.

## Tâches à réaliser sans NeoMundi

- Informer l'utilisateur qu'il interagit avec une IA (bandeau, mention
  dans l'interface) — acte produit, pas une mesure.
- Marquage lisible par machine des contenus générés (art. 50(2)) —
  aucune capacité NeoMundi ne le couvre à ce jour, échéance réglementaire
  déjà engagée.
- Politique de modération et de contenu, hors périmètre de mesure
  comportementale.

## Tâches automatisées avec NeoMundi

- Surveillance continue, volontaire, de la cohérence et de la fiabilité
  factuelle des réponses produites, quel que soit le fournisseur de
  modèle utilisé en arrière-plan (bascule de fournisseur sans perdre la
  mesure — patron technique démontré via LiteLLM).
- Détection d'une dégradation de qualité liée à un changement de
  fournisseur ou de version de modèle.

## Heures économisées — ESTIMATION (non mesurée, non sourcée)

Hypothèses **non adossées à une publication externe** — paramètres
modifiables d'un futur simulateur :

| Tâche | Base manuelle estimée | Avec NeoMundi | Fréquence | Gain estimé |
|---|---|---|---|---|
| Détection d'une régression de qualité après changement de fournisseur | 2-3 jours (enquête a posteriori sur plaintes clients) | < 1 jour (signal visible immédiatement) | 2-3 fois / an (hypothèse) | ~40 h / an |
| Reporting qualité pour un client entreprise exigeant | 4 h / rapport | 1 h (export du dossier) | 1x / mois | ~36 h / an |

**Total estimé : ~75 h/an.** Hypothèse : produit multi-fournisseur avec
quelques changements de backend par an et une clientèle B2B demandant des
preuves de qualité — aucune source externe ne l'établit. Non mesuré sur
un déploiement SaaS réel ; valeur surtout en réduction de risque
réputationnel, difficile à chiffrer en heures seules.

## Obligations restant à la charge de l'entreprise

Transparence vis-à-vis de l'utilisateur final (art. 50(1)), marquage des
contenus générés (art. 50(2) — capacité manquante chez NeoMundi,
échéance 2 décembre 2026 pour les systèmes existants), modération de
contenu, et toute adhésion volontaire à un code de conduite (art. 95).
