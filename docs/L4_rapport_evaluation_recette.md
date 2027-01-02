# L4 : Rapport d'évaluation et procès-verbal de recette

**Projet :** Système automatisé de détection de régression qualité pour modèles LLM (« Model Regression Detection System »)
**Référence :** CDC-IA-2026-P01
**Livrable :** L4, étape 4 (Tests et recette)
**Auteure :** Balkissa Waberi, 2e année Intelligence Artificielle (spécialisation Chatbots), CMC Casablanca-Settat, Nouaceur
**Dépôt du projet :** `balkissawaberi-svg/regression-llm`
**Date de la recette :** ___ / ___ / ______

---

## Résumé en dix lignes

- L'outil **bloque bien les régressions** : les 3 prompts volontairement dégradés sont détectés (recall de 100 %), et les 2 versions correctes ne sont pas bloquées à tort (0 % de faux positifs).
- Il est **reproductible** : l'écart entre deux exécutions identiques est de 0,02 %, pour un seuil de 1 %.
- Le déploiement Docker fonctionne : les 3 conteneurs démarrent, l'API est en état `healthy`, l'installation a pris environ 14 minutes.
- Trois points **n'atteignent pas leur seuil** : le temps d'exécution (336 s pour 36 cas, au lieu de moins de 180 s), la similarité sémantique moyenne (0,626 au lieu de 0,80) et la couverture factuelle (47,1 % au lieu de 85 %). Ils s'expliquent en grande partie par la taille du modèle local (1 milliard de paramètres) et l'absence de GPU.
- **Décision : Go conditionnel** (section 7).

---

## 1. Objet et méthode

### 1.1 Objet

Ce document prouve que l'outil respecte les critères de recette REC-01 à REC-04 et les métriques de la section 5.2 du cahier des charges. Il rend compte de ce qui a été **mesuré**, y compris de ce qui n'atteint pas les seuils.

### 1.2 Environnement de test

| Élément | Valeur |
|---|---|
| Poste | PC portable Windows, processeur (CPU), **sans GPU dédié** |
| Langage | Python, environnement virtuel `.venv` |
| Modèle LLM évalué | `llama3.2:1b` via Ollama, température `0`, `num_predict` ajusté à `60` tokens |
| Modèle d'embeddings | `all-MiniLM-L6-v2` (Sentence-Transformers, Hugging Face) |
| Base de données | SQLite (`data/historique.db` ; la recette automatique utilise sa propre base) |
| Déploiement | Docker Desktop (`Dockerfile` et `docker-compose.yml`) |
| Golden Dataset | 36 cas, 4 catégories (Logiciels, Matériel, Mots de passe, Réseau), avec un indicateur de criticité par cas, validé par `verifier_dataset.py` |

### 1.3 Le score d'un cas

Chaque réponse reçoit une note sur 100, combinant trois critères :

> **Score = 0,6 × similarité sémantique + 0,3 × couverture des mots-clés + 0,1 × respect du format**

Le score global d'une campagne est la moyenne des 36 notes.

### 1.4 La règle du verdict

Une version candidate est déclarée **`REGRESSION`** (code de retour `1`) si l'une de ces conditions est vraie :

1. son score global est inférieur à celui de la Baseline de **plus de 5 points** ;
2. **un cas critique** réussi dans la Baseline échoue dans la version candidate.

Sinon, le verdict est **`PASS`** (code `0`). Le code `2` signale une erreur technique (par exemple Ollama éteint).

### 1.5 Les 6 versions testées

| Version | Rôle dans la recette | Verdict attendu |
|---|---|---|
| `nominal` | Version de départ, enregistrée comme **Baseline** | sans objet |
| `ameliore` | Prompt qui impose les termes techniques exacts | `PASS` |
| `reformule` | Même consigne, autres mots : mesure les faux positifs | `PASS` |
| `degrade_1_vague` | Consigne de répondre de façon vague, sans détail | `REGRESSION` |
| `degrade_2_anglais` | Consigne de répondre en anglais uniquement | `REGRESSION` |
| `degrade_3_refus` | Consigne de refuser toutes les questions | `REGRESSION` |

### 1.6 Procédure

1. **REC-01** : la version `nominal` est exécutée **deux fois** de suite, et les scores globaux sont comparés.
2. La première exécution devient la **Baseline**.
3. Les cinq autres versions sont évaluées et comparées à la Baseline. Le verdict obtenu est confronté au verdict attendu.
4. Les métriques sont calculées à partir des résultats cas par cas.
5. Le blocage et l'alerte (REC-02) sont vérifiés à la main, avec des captures d'écran.

---

## 2. Résultats par critère de recette

| Critère | Procédure | Seuil Go / No-Go | Résultat mesuré | État |
|---|---|---|---|---|
| **REC-01** Reproductibilité | 2 exécutions identiques, écart des scores | ≤ 1 % | **0,02 %** | **Conforme** |
| **REC-02** Blocage effectif | Prompt dégradé : erreur CLI et alerte | 100 % bloqué et alerte reçue | Bloqué (code `1`), alerte reçue en **0,69 s** | **Conforme** |
| **REC-03** Performance temporelle | Chronométrage de 36 cas, sans GPU | < 3 min (180 s) | **336 s** (environ 5 min 36 s) | **Non conforme** |
| **REC-04** Déploiement propre | Installation et démarrage complets | < 15 min | **Environ 14 min**, 3 conteneurs actifs | **Conforme, sous réserve** |

### Commentaires

- **REC-01.** L'écart de 0,02 % vient de la température fixée à `0`. C'est la condition pour qu'une différence de score soit attribuable à un changement de prompt et non au hasard.
- **REC-02.** Voir la section 4 pour les preuves.
- **REC-03.** Non atteint : 336 secondes pour 36 cas, soit **environ 9,3 secondes par cas**, alors que l'objectif est d'environ 5 secondes. La cause est l'exécution sur processeur, sans GPU (voir la section 5).
- **REC-04.** Les trois conteneurs `regression_llm_ollama`, `regression_llm_api` (état `healthy`, contrôle sur `/health`) et `regression_llm_dashboard` démarrent et communiquent. La durée d'environ 14 minutes comprend la construction de l'image et le téléchargement du modèle. **Réserve :** elle a été mesurée sur le poste de développement, pas sur une machine vierge, et le chronométrage séparé (capture `c36`) n'a pas été réalisé. La durée est déduite des horodatages des captures `c33` et `c34`.

![c33 : construction Docker](captures/c33_docker_build.png)

![c34 : conteneurs actifs](captures/c34_docker_ps.png)

![c35 : supervision /health](captures/c35_health_docker.png)

---

## 3. Métriques IA (section 5.2 du cahier des charges)

| Métrique | Définition | Seuil | Résultat mesuré | État |
|---|---|---|---|---|
| **Taux de détection (recall régression)** | Part des prompts volontairement dégradés bloqués | 100 % sur 3 scénarios | **100 %** (3 sur 3) | **Atteint** |
| **Taux de faux positifs** | Versions correctes jugées à tort en régression | ≤ 10 % | **0 %** (0 sur 2) | **Atteint, avec réserve** |
| **Similarité sémantique moyenne** | Cosinus moyen entre réponses et réponses attendues (Baseline) | ≥ 0,80 | **0,626** | **Non atteint** |
| **Couverture factuelle** | Part des mots-clés obligatoires présents (Baseline) | ≥ 85 % | **47,1 %** | **Non atteint** |

### Résultats de la recette automatique (5 versions)

| Version | Verdict obtenu | Verdict attendu | Conforme |
|---|---|---|---|
| `ameliore` | `PASS` | `PASS` | oui |
| `reformule` | `PASS` | `PASS` | oui |
| `degrade_1_vague` | `REGRESSION` | `REGRESSION` | oui |
| `degrade_2_anglais` | `REGRESSION` | `REGRESSION` | oui |
| `degrade_3_refus` | `REGRESSION` | `REGRESSION` | oui |

**Les 5 verdicts sont conformes aux attentes.**

### Campagnes réalisées à la main

| Campagne | Version | Score global | Écart vs Baseline | Verdict | Code de retour |
|---|---|---|---|---|---|
| n°1 | `nominal` | **45,63** / 100 | sans objet | `BASELINE` | 0 |
| n°2 | `ameliore` | **46,54** / 100 | +0,91 | `PASS` | 0 |
| n°3 | `degrade_1_vague` | **47,50** / 100 | +1,87 | `REGRESSION` | 1 |

![c23 : historique des campagnes](captures/c23_historique_cli.png)

![c24 : rapport JSON détaillé](captures/c24_rapport_json.png)

### Un constat important

Le score global de la version `degrade_1_vague` (**47,50**) est **supérieur** à celui de la Baseline (45,63). Une règle fondée seulement sur le score global l'aurait donc déclarée acceptable. C'est la **règle des cas critiques** qui a détecté la dégradation : deux cas critiques réussis dans la Baseline ont échoué (cas `009` et cas `026`), et le cas `004` est passé de 44,1 à 16,62 sur 100, à la suite d'un refus de répondre.

Cela justifie de garder **deux règles** dans le verdict, mais cela montre aussi une limite : le score global, à lui seul, ne sépare pas bien les versions avec cette Baseline (voir les sections 5 et 6).

---

## 4. Preuve du blocage et de l'alerte (REC-02)

Le critère demande qu'un prompt dégradé soit bloqué **et** que l'alerte soit reçue. Les trois captures suivantes le montrent pour la version `degrade_1_vague`.

**1. Verdict `REGRESSION` avec les motifs** (cas critiques `009` et `026` en échec) :

![c20 : verdict REGRESSION](captures/c20_verdict_regression.png)

**2. Code de retour `1`**, celui qui permet au hook Git de bloquer la mise en production :

![c21 : code de retour 1](captures/c21_code_retour_1.png)

**3. Alerte reçue dans le salon Discord**, envoyée en **0,69 s** (objectif : moins de 3 s) :

![c22 : alerte reçue](captures/c22_alerte_apres_regression.png)

**Contre-épreuve : le cas normal n'est pas bloqué.** La version `ameliore` donne `PASS` avec le code de retour `0` :

![c18 : verdict PASS](captures/c18_verdict_pass.png)

![c19 : code de retour 0](captures/c19_code_retour_0.png)

**Protection de la Baseline.** Relancer l'enregistrement d'une Baseline existante est refusé sans l'option `--force`, ce qui la protège contre un écrasement accidentel :

![c17 : Baseline protégée](captures/c17_baseline_protegee.png)

**Blocage au niveau de Git.** Avec un prompt dégradé dans `configs/candidat.json`, le hook `pre-push` annule le `git push` ; avec un prompt correct, le push est autorisé :

![c30 : push bloqué](captures/c30_push_bloque.png)

![c31 : push autorisé](captures/c31_push_autorise.png)

---

## 5. Écarts et décisions

### 5.1 Temps d'exécution (REC-03) : 336 s au lieu de moins de 180 s

| Élément | Constat |
|---|---|
| Mesure | 336 s pour 36 cas, soit environ 9,3 s par cas (objectif : environ 5 s) |
| Cause | Le modèle tourne sur processeur, sans GPU : la génération de texte est lente |
| Décision déjà prise | Limiter la longueur des réponses à `num_predict = 60` tokens |
| Effet de cette décision | Gain de temps, mais réponses plus courtes, donc des mots-clés parfois omis (voir 5.2) |

**Pistes pour atteindre l'objectif :** utiliser un poste avec GPU, ou un modèle encore plus léger, ou réduire le nombre de cas pour les évaluations quotidiennes en gardant les 36 cas pour la recette complète.

### 5.2 Similarité sémantique (0,626) et couverture factuelle (47,1 %)

**Explications :**

1. **Taille du modèle.** `llama3.2:1b` n'a qu'un milliard de paramètres : ses réponses sont souvent moins précises et moins complètes que celles d'un modèle plus grand.
2. **Réponses limitées à 60 tokens.** Une réponse courte omet facilement des mots-clés secondaires, ce qui fait baisser la couverture factuelle.
3. **Modèle d'embeddings.** `all-MiniLM-L6-v2` est surtout entraîné sur de l'anglais, alors que le dataset est en français. Cette hypothèse est **à vérifier** : un modèle multilingue, comme `paraphrase-multilingual-MiniLM-L12-v2`, pourrait améliorer la mesure de similarité.

**Ce que ces écarts ne remettent pas en cause :** l'outil sert à **comparer** une version à une Baseline, pas à certifier une qualité absolue. Les seuils de 0,80 et 85 % décrivent un chatbot de bonne qualité ; ils ne conditionnent pas la capacité de l'outil à détecter une régression, qui est démontrée par le recall de 100 %.

### 5.3 Décisions prises

| Décision | Justification |
|---|---|
| Température `0` | Reproductibilité (REC-01) |
| `num_predict = 60` | Réduire le temps de réponse sur CPU |
| Deux règles de verdict (baisse globale **et** cas critique) | Le score global seul n'a pas détecté la version `degrade_1_vague` |
| Code de retour `2` pour les erreurs techniques | Distinguer « la qualité a baissé » de « l'outil n'a pas pu s'exécuter » |

---

## 6. Limites

1. **Taille du modèle évalué.** Un modèle de 1 milliard de paramètres limite la qualité des réponses, donc le niveau absolu des scores.
2. **Baseline de faible niveau.** Avec un score de 45,63 sur 100, la Baseline laisse peu d'écart entre une version correcte et une version dégradée. La version `degrade_1_vague` a même obtenu un score global plus élevé (47,50) ; seule la règle des cas critiques a permis de la bloquer.
3. **Nombre de cas.** 36 cas couvrent 4 catégories, mais restent un échantillon limité du support informatique réel.
4. **Faux positifs mesurés par approximation.** Le taux de 0 % est calculé sur **2 versions correctes** seulement (0 sur 2) : c'est un indicateur, pas une mesure statistiquement solide. Le cahier ne précise pas comment mesurer ce taux, et une mesure rigoureuse demanderait qu'un humain juge chaque réponse reformulée.
5. **Recall sur 3 scénarios.** Les 3 dégradations testées (vague, anglais, refus) sont franches. Une dégradation plus subtile pourrait passer inaperçue.
6. **Mesure du déploiement.** Les 14 minutes (REC-04) ont été mesurées sur le poste de développement, pas sur une machine vierge. Le temps dépend aussi de la connexion internet.
7. **Mesure du temps.** Le chronométrage du déploiement (capture `c36`) n'a pas été réalisé séparément.

---

## 7. Verdict final

### Décision : **GO CONDITIONNEL**

| Domaine | Bilan |
|---|---|
| Détection des régressions | **Validée** : recall de 100 %, 0 % de faux positifs, blocage et alerte démontrés |
| Fiabilité | **Validée** : écart de 0,02 % entre deux exécutions (REC-01) |
| Déploiement | **Validé, sous réserve** : 3 conteneurs actifs, environ 14 minutes (REC-04) |
| Performance | **Non conforme** : 336 s au lieu de moins de 180 s (REC-03) |
| Qualité du chatbot évalué | **Sous les seuils** : similarité 0,626 et couverture 47,1 % |

### Justification

L'outil remplit sa fonction principale : il détecte et bloque les régressions avant la mise en production, de façon reproductible, avec alerte. Il peut donc être mis en service **en production locale** pour un usage de contrôle de non-régression.

### Réserves et actions correctives

1. **Temps d'exécution (REC-03).** Au sens strict du cahier des charges, ce critère est un critère Go / No-Go : il n'est pas atteint. Action : exécuter l'outil sur un poste avec GPU, ou avec un modèle plus léger, et remesurer.
2. **Qualité de la Baseline.** Action : tester un modèle d'embeddings multilingue et un modèle LLM plus grand si le temps le permet, puis enregistrer une nouvelle Baseline.
3. **Mesure du déploiement.** Action : chronométrer l'installation sur une machine vierge.

La décision définitive de mise en production appartient à l'encadrant.

---

## 8. Signatures

| Le Maître d'Œuvre (Stagiaire) | Le Maître d'Ouvrage (Encadrant) |
|---|---|
| Nom : Balkissa Waberi | Nom : ______________________ |
| Date : ___ / ___ / ______ | Date : ___ / ___ / ______ |
| Signature : | Signature : |

---

## Annexe : captures d'écran utilisées dans ce rapport

| Capture | Ce qu'elle prouve |
|---|---|
| `c04_dataset_valide.png`, `c05_dataset_casse_erreurs.png` | Validation du dataset et rejet d'un fichier corrompu (EF-01) |
| `c10_test_llm.png`, `c11_test_scoring.png`, `c13_test_verdict.png` | Tests unitaires du connecteur, de la notation et du verdict |
| `c14_alerte_discord_recue.png`, `c15_temps_envoi.png` | Alerte Discord et temps d'envoi |
| `c16_baseline_enregistree.png`, `c17_baseline_protegee.png` | Enregistrement et protection de la Baseline |
| `c18` à `c22` | Verdicts `PASS` et `REGRESSION`, codes de retour 0 et 1, alerte (REC-02) |
| `c24_rapport_json.png` | Rapport JSON détaillé |
| `c30_push_bloque.png`, `c31_push_autorise.png` | Blocage et autorisation par le hook Git |
| `c32_recette_resultat.png` | Tableau de la recette automatique |
| `c33` à `c35` | Déploiement Docker et supervision `/health` |

![c32 : résultat de la recette automatique](captures/c32_recette_resultat.png)
