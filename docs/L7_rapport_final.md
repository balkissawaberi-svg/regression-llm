# L7 : Rapport final

## Système automatisé de détection de régression qualité pour modèles LLM

**Intitulé international :** Model Regression Detection System
**Référence :** CDC-IA-2026-P01
**Auteure :** Balkissa Abdourahman Waberi, 2e année Intelligence Artificielle (spécialisation Chatbots), CMC Casablanca-Settat, Nouaceur
**Dépôt du projet :** `https://github.com/balkissawaberi-svg/regression-llm`
**Date :** 01 / 01 / 2027

---

## Sommaire

1. Introduction
2. Contexte et cahier des charges
3. Conception
4. Réalisation
5. Résultats
6. Difficultés et choix
7. Limites et perspectives
8. Conclusion
9. Annexes

---

## 1. Introduction

### 1.1 Le problème : la régression silencieuse

Une organisation déploie un chatbot de support informatique. Pour améliorer une réponse, quelqu'un modifie le **prompt système** du chatbot, change de **modèle** ou ajuste un **paramètre**. Cette modification peut améliorer la réponse visée, mais en **dégrader d'autres** qui fonctionnaient très bien. Comme personne ne les vérifie toutes, la dégradation passe inaperçue jusqu'à ce que des utilisateurs reçoivent de mauvaises réponses. C'est ce qu'on appelle une **régression silencieuse**.

### 1.2 L'objectif

Mon projet automatise cette vérification **avant toute mise en production**. L'outil :

1. fait passer à une nouvelle version du chatbot un examen de référence (le **Golden Dataset**) ;
2. note chaque réponse ;
3. compare le résultat à celui de la version de référence (la **Baseline**) ;
4. **bloque** la mise en production et **alerte** l'équipe si la qualité baisse.

Analogie : un correcteur automatique. Le Golden Dataset est le corrigé officiel, la Baseline est la note de la dernière version validée, et le verdict dit si la nouvelle version est meilleure, équivalente ou pire.

### 1.3 Ce que ce rapport présente

Ce rapport décrit le contexte, la conception, la réalisation et les résultats du projet, y compris ce qui n'atteint pas les objectifs fixés, avec les explications.

---

## 2. Contexte et cahier des charges

### 2.1 Le contexte

L'organisation déploie des assistants à base de modèles de langage (LLM) pour traiter des demandes internes (support informatique, FAQ RH, aide à la rédaction). Aujourd'hui, un changement de prompt ou de modèle est mis en service après quelques essais manuels. Le cahier des charges CDC-IA-2026-P01 demande un système de non-régression de type CI/CD, **entièrement local, open source et gratuit**.

### 2.2 Les objectifs du cahier des charges

| Réf. | Objectif | Indicateur et cible |
|---|---|---|
| OBJ-01 | Constituer le Golden Dataset | Au moins 35 cas métiers (nominaux, limites, pièges), 0 erreur de schéma |
| OBJ-02 | Automatiser l'évaluation multicritère | 35 cas en moins de 3 minutes, score global sur 100 |
| OBJ-03 | Détecter les régressions | Détection d'au moins 95 % des versions perdant plus de 5 points |
| OBJ-04 | Alerte et visualisation | Alerte en moins de 3 s, tableau de bord comparatif |
| OBJ-05 | Déployer en production locale | Hook Git, packaging déployable en moins de 15 minutes |

### 2.3 Le périmètre et les contraintes

| Inclus | Exclu |
|---|---|
| Golden Dataset de 35 cas ou plus | Modèles juges payants (GPT-4, etc.) |
| Moteur d'évaluation local, notation multicritère | Flux multimodaux (audio, vidéo, images) |
| Historique en base locale et gestion de la Baseline | Déploiement Kubernetes multi-nœuds |
| Tableau de bord web | |
| Hook Git bloquant et alerte automatique | |
| Packaging et documentation d'exploitation | |

**Contraintes :** budget de 0 €, exécution 100 % locale (aucune donnée envoyée à un tiers), aucune donnée personnelle réelle dans le dataset (RGPD et loi 09-08), secrets isolés dans un fichier `.env` exclu de Git, Baseline protégée contre l'écrasement.

### 2.4 Les livrables et le calendrier

Le cahier prévoit 7 livrables (L1 à L7) sur 4 semaines : conception et données (S1), moteur et notation (S2), interfaces, Git et alerte (S3), recette, déploiement et soutenance (S4).

**Organisation :** le cahier des charges est écrit pour un binôme de deux stagiaires. J'ai réalisé ce projet **seule**. J'ai donc assumé tous les rôles (architecte, data engineer, développeuse, testeuse, responsable de la mise en production) et géré la charge par des **priorités** : d'abord les exigences indispensables (EF-01 à EF-05), puis l'alerte (EF-06, classée « importante »).

---

## 3. Conception

### 3.1 L'architecture et le flux d'une évaluation

```
   configs/*.json  +  prompts/*.txt
              │
              ▼
        ┌──────────┐   valide    ┌──────────────────────┐
        │  cli.py  │────────────▶│ verifier_dataset.py  │
        └────┬─────┘             └──────────────────────┘
             │ lance
             ▼
        ┌───────────┐  questions  ┌──────────────┐
        │ engine.py │────────────▶│ llm.py       │──▶ Ollama (llama3.2:1b)
        └────┬──────┘             └──────────────┘
             │ réponses
             ▼
        ┌────────────┐
        │ scoring.py │  sens + mots-clés + format  ──▶ score /100
        └────┬───────┘
             ▼
        ┌────────────┐  compare à la Baseline
        │ verdict.py │──────────────▶  PASS / REGRESSION
        └────┬───────┘
             ▼
        ┌─────────┐   ┌───────────┐
        │  db.py  │──▶│ SQLite    │◀── lu par api.py (port 8000)
        └────┬────┘   └───────────┘          │
             │                               ▼
             ▼                    dashboard.py (Streamlit, port 8501)
        alert.py ──▶ webhook Discord (si REGRESSION)
             │
             ▼
   code de retour 0 / 1 / 2  ──▶  hook Git pre-push
```

| Étape | Ce qui se passe |
|---|---|
| 1 | `cli.py` lit une configuration et **valide le dataset** avant de lancer quoi que ce soit |
| 2 | `engine.py` pose chaque question au chatbot local (`llm.py`), à température 0 |
| 3 | `scoring.py` note chaque réponse |
| 4 | `verdict.py` compare le score à la Baseline et rend le verdict |
| 5 | `db.py` enregistre la campagne et le détail de chaque cas |
| 6 | En cas de régression, `alert.py` envoie une alerte sur Discord |
| 7 | Le code de retour (**0** = `PASS`, **1** = `REGRESSION`, **2** = erreur technique) part vers le hook Git |

L'API (`api.py`) lit la base et le tableau de bord (`dashboard.py`) lit l'API : le tableau de bord ne touche jamais directement à la base.

### 3.2 Le schéma de la base de données SQLite

Deux tables, liées par `campagne_id` :

| Table `campagnes` (une ligne = un test complet) | Contenu |
|---|---|
| `id`, `date_run`, `nom_version`, `modele` | Identification de la campagne |
| `hash_dataset`, `hash_prompt` | Empreintes du dataset et du prompt (traçabilité) |
| `score_global`, `duree_s` | Résultat et durée |
| `verdict`, `ecart_vs_baseline`, `est_baseline` | Verdict, écart et marque de la Baseline |

| Table `resultats` (une ligne = une réponse notée) | Contenu |
|---|---|
| `id`, `campagne_id`, `id_cas` | Identification |
| `categorie`, `criticite`, `question`, `reponse_attendue`, `reponse` | Le cas et la réponse du chatbot |
| `latence_s` | Temps de réponse |
| `score_semantique`, `score_mots_cles`, `mots_trouves`, `mots_manquants`, `score_format`, `detail_format` | **La décomposition du score** |
| `score_cas`, `reussi` | Note finale et réussite |

**Deux protections** de la Baseline : une règle dans la base (un index unique interdit d'avoir deux Baselines) et une règle dans le CLI (l'option `--force` est obligatoire pour la remplacer).

![c12 : tables SQLite](captures/c12_base_sqlite_tables.png)

### 3.3 La formule du score (sur 100)

> **Score d'un cas = 100 × (0,6 × similarité sémantique + 0,3 × couverture des mots-clés + 0,1 × respect du format)**

| Critère | Poids | Ce qu'il mesure | Justification |
|---|---|---|---|
| **Similarité sémantique** | 0,6 | Proximité de sens entre la réponse et la réponse attendue (cosinus entre embeddings, de 0 à 1) | C'est l'essentiel : la réponse dit-elle la bonne chose, même avec d'autres mots ? |
| **Couverture factuelle** | 0,3 | Proportion des mots-clés obligatoires présents | Les informations indispensables (par exemple le code d'authentification) |
| **Format** | 0,1 | Réponse courte, sans liste ni titre (1 ou 0) | Une mauvaise présentation gêne, mais l'employé a quand même l'information |

Le **score global** d'une campagne est la moyenne des notes des 36 cas.

**Ces poids sont une hypothèse de départ**, fixée par raisonnement (le contenu compte plus que la forme). Ils ne résultent pas d'un calcul et n'ont pas été optimisés. Le format est un choix de conception : le cahier parle de « respect du format » sans le définir, j'ai retenu la consigne donnée au chatbot.

**Le score est explicable** (exigence « anti boîte noire ») : pour chaque cas, la base conserve le score du sens, les mots-clés trouvés et manquants, et la pénalité de format.

### 3.4 Les règles du verdict

Une version candidate est **`REGRESSION`** si l'une de ces deux conditions est vraie :

1. son score global est inférieur à celui de la Baseline de **plus de 5 points** ;
2. **un cas critique** réussi dans la Baseline échoue dans la version candidate.

Sinon, elle est **`PASS`**.

**Pourquoi deux règles ?** Un score global peut cacher une grosse erreur sur un point grave (comme un élève à 18/20 de moyenne qui rate l'unique question de sécurité du permis). La seconde règle protège les cas graves. Cette double règle s'est révélée utile lors de la recette (section 5.3).

**Choix à défendre :** le cahier dit « si un cas critique échoue ». J'ai retenu « un cas critique qui **réussissait avant** et échoue maintenant », parce que l'outil mesure une **dégradation**. Sans cette nuance, un cas critique déjà raté dans la Baseline bloquerait toutes les versions indéfiniment.

### 3.5 Les langages et formats, et pourquoi

| Langage ou format | Où | Justification |
|---|---|---|
| **Python** | Tous les modules | Langage unique du projet : Ollama, embeddings, FastAPI et Streamlit s'utilisent en Python |
| **SQLite** | `db.py`, `data/historique.db` | Base relationnelle légère, sans serveur séparé, suffisante pour l'historique |
| **JSON** | Dataset, configurations, rapports | Lisible par l'humain et par Python, préserve les listes de mots-clés |
| **Texte simple** (`.txt`) | `prompts/` | On modifie un prompt sans toucher au code |
| **Format `.env`** | `.env` | Isole les secrets (URL du webhook) hors du code et hors de Git |
| **Shell (sh)** | `hooks/pre-push` | Format natif exigé par Git pour ses hooks |
| **Dockerfile et YAML** | `Dockerfile`, `docker-compose.yml` | Construction et orchestration des conteneurs |
| **Markdown** | `docs/` | Documentation structurée, lisible directement sur GitHub |

### 3.6 Les choix techniques

| Composant | Choix | Raison |
|---|---|---|
| LLM évalué | `llama3.2:1b` via Ollama | Modèle léger qui tourne sur CPU, 100 % local |
| Températures | `0`, `num_predict` réglé à `60` | Reproductibilité ; temps de réponse réduit |
| Embeddings | `all-MiniLM-L6-v2` (Sentence-Transformers) | Modèle pré-entraîné, léger, sur CPU, sans API externe |
| Validation du dataset | Pydantic | Schéma déclaré en un seul endroit, messages d'erreur précis ; il sert aussi de base à FastAPI |
| API | FastAPI | Outil du cahier des charges ; fournit `/health` |
| Tableau de bord | Streamlit | Page web en Python pur, sans HTML ni JavaScript |

---

## 4. Réalisation

Cette section présente chaque brique, avec la capture d'écran qui la montre.

### 4.1 Le Golden Dataset (L2)

36 cas de test de support informatique, répartis en 4 catégories (Logiciels, Matériel, Mots de passe, Réseau), avec un indicateur de criticité par cas. Les cas mélangent des questions **nominales**, des **cas limites** et des **questions pièges** (où la bonne réponse est un refus). Tous les cas sont inventés : aucune donnée personnelle. Un script (`verifier_dataset.py`) valide automatiquement le fichier avant chaque campagne et rejette tout fichier corrompu en listant toutes les erreurs.

![c04 : dataset valide](captures/c04_dataset_valide.png)

![c05 : dataset cassé, erreurs détectées](captures/c05_dataset_casse_erreurs.png)

### 4.2 Le moteur d'évaluation

`llm.py` interroge le modèle local à température 0. `scoring.py` note chaque réponse sur trois critères. `engine.py` exécute les 36 cas l'un après l'autre et calcule le score global.

![c10 : test du connecteur LLM](captures/c10_test_llm.png)

![c11 : test de la notation](captures/c11_test_scoring.png)

### 4.3 Le verdict

`verdict.py` applique les deux règles de la section 3.4.

![c13 : test du verdict](captures/c13_test_verdict.png)

### 4.4 La ligne de commande (CLI)

`cli.py` lance une évaluation, valide le dataset, enregistre la Baseline (protégée), rend le verdict et renvoie le code de retour 0, 1 ou 2. Il écrit aussi un rapport JSON détaillé.

![c16 : Baseline enregistrée](captures/c16_baseline_enregistree.png)

![c17 : Baseline protégée](captures/c17_baseline_protegee.png)

![c18 : verdict PASS](captures/c18_verdict_pass.png)

![c20 : verdict REGRESSION](captures/c20_verdict_regression.png)

### 4.5 L'alerte automatique

`alert.py` envoie un message sur un webhook Discord dès qu'une régression est détectée. L'envoi a un délai maximal de 3 secondes et ne bloque jamais l'affichage du verdict.

![c14 : alerte reçue](captures/c14_alerte_discord_recue.png)

![c22 : alerte après régression](captures/c22_alerte_apres_regression.png)

### 4.6 L'API

`api.py` (FastAPI) expose `/health` (supervision), la liste des campagnes, les scores par catégorie et la comparaison cas par cas entre la Baseline et une version candidate.

![c25 : /health](captures/c25_health.png)

![c26 : documentation de l'API](captures/c26_swagger_docs.png)

### 4.7 Le tableau de bord

`dashboard.py` (Streamlit) affiche trois onglets : l'**historique** des campagnes avec la courbe du score, le détail **par catégorie**, et l'**inspecteur de cas** qui montre côte à côte la réponse attendue, l'ancienne réponse et la nouvelle, avec la décomposition du score.

![c27 : historique](captures/c27_dashboard_historique.png)

![c28 : par catégorie](captures/c28_dashboard_categories.png)

![c29 : inspecteur de cas](captures/c29_dashboard_inspecteur.png)

### 4.8 Le hook Git

`hooks/pre-push` lance le CLI avant chaque `git push` et annule le push si le code de retour n'est pas 0.

![c30 : push bloqué](captures/c30_push_bloque.png)

![c31 : push autorisé](captures/c31_push_autorise.png)

### 4.9 La sécurité

Le fichier `.env` (URL du webhook) est exclu de Git par `.gitignore`. Un fichier `.env.example` sert de modèle, sans secret.

![c07 : .env exclu de Git](captures/c07_gitignore_env_exclu.png)

### 4.10 Le déploiement (L5)

Un `Dockerfile` et un `docker-compose.yml` lancent 3 conteneurs : `regression_llm_ollama`, `regression_llm_api` (avec un contrôle de santé sur `/health`) et `regression_llm_dashboard`.

![c33 : construction Docker](captures/c33_docker_build.png)

![c34 : conteneurs actifs](captures/c34_docker_ps.png)

![c35 : /health servi par Docker](captures/c35_health_docker.png)

---

## 5. Résultats

Le détail complet figure dans le rapport de recette (L4). Voici la synthèse.

### 5.1 Bilan par objectif du cahier des charges

| Réf. | Objectif | Résultat | État |
|---|---|---|---|
| OBJ-01 | Golden Dataset d'au moins 35 cas | 36 cas, validés par schéma | **Atteint** |
| OBJ-02 | 35 cas en moins de 3 min, score sur 100 | Score sur 100 calculé automatiquement ; **336 s** pour 36 cas | **Partiellement atteint** (temps non tenu) |
| OBJ-03 | Détection d'au moins 95 % des régressions | **100 %** (3 prompts dégradés sur 3) | **Atteint** sur les scénarios testés |
| OBJ-04 | Alerte en moins de 3 s et tableau de bord | Alerte en **0,69 s** ; tableau de bord à 3 onglets | **Atteint** |
| OBJ-05 | Hook Git et déploiement en moins de 15 min | Hook fonctionnel ; Docker en environ **14 min** | **Atteint, sous réserve** (mesuré sur le poste de développement) |

### 5.2 Critères de recette et métriques

| Critère ou métrique | Seuil | Mesuré | État |
|---|---|---|---|
| REC-01 Reproductibilité | ≤ 1 % | **0,02 %** | Conforme |
| REC-02 Blocage effectif et alerte | 100 % | Bloqué (code `1`) et alerte reçue | Conforme |
| REC-03 Durée de 36 cas | < 180 s | **336 s** | **Non conforme** |
| REC-04 Déploiement | < 15 min | **Environ 14 min** | Conforme, sous réserve |
| Recall régression | 100 % | **100 %** (3 sur 3) | Atteint |
| Faux positifs | ≤ 10 % | **0 %** (0 sur 2) | Atteint, avec réserve |
| Similarité sémantique moyenne | ≥ 0,80 | **0,626** | **Non atteint** |
| Couverture factuelle | ≥ 85 % | **47,1 %** | **Non atteint** |

Les 5 versions de la recette automatique ont toutes reçu le **verdict attendu** : `ameliore` et `reformule` en `PASS`, `degrade_1_vague`, `degrade_2_anglais` et `degrade_3_refus` en `REGRESSION`.

![c32 : résultat de la recette](captures/c32_recette_resultat.png)

### 5.3 Les campagnes réalisées à la main

| Campagne | Version | Score global | Verdict | Code |
|---|---|---|---|---|
| n°1 | `nominal` | 45,63 / 100 | `BASELINE` | 0 |
| n°2 | `ameliore` | 46,54 / 100 | `PASS` | 0 |
| n°3 | `degrade_1_vague` | 47,50 / 100 | `REGRESSION` | 1 |

**Constat important.** La version `degrade_1_vague` a un score global **supérieur** à celui de la Baseline. Une règle fondée uniquement sur le score global l'aurait acceptée. C'est la règle des **cas critiques** qui l'a bloquée : les cas critiques `009` et `026` ont échoué, et le cas `004` est passé de 44,1 à 16,62 sur 100. Cela justifie la double règle du verdict, mais montre aussi que le score global seul sépare mal les versions avec la Baseline actuelle.

### 5.4 Le verdict du rapport de recette

**Go conditionnel** : l'outil remplit sa fonction (détecter et bloquer les régressions, de façon reproductible, avec alerte), mais le temps d'exécution n'est pas conforme au critère REC-03 et la qualité du chatbot évalué est sous les seuils. La décision définitive appartient à l'encadrant.

---

## 6. Difficultés et choix

### 6.1 Travailler seule sur un projet prévu pour deux

Le cahier des charges prévoit un binôme sur 4 semaines. J'ai géré la charge par des **priorités** : les exigences indispensables d'abord (validation du dataset, exécution sur le LLM local, notation, comparaison à la Baseline, tableau de bord), l'alerte ensuite. J'ai aussi choisi les outils les plus simples, par exemple Streamlit pour le tableau de bord, qui évite d'écrire du HTML, du CSS et du JavaScript.

### 6.2 La contrainte de calcul

Le projet doit tourner sur un **processeur sans GPU**. Le modèle évalué est petit (1 milliard de paramètres) et ses réponses sont limitées à 60 tokens pour gagner du temps. Malgré cela, une campagne dure **336 secondes** au lieu des 180 visées, soit environ 9,3 secondes par cas. Limiter les réponses à 60 tokens a un coût : les réponses sont courtes et omettent parfois des mots-clés, ce qui contribue à la faible couverture factuelle (47,1 %).

### 6.3 Les choix de conception que j'ai dû trancher

| Choix | Décision | Pourquoi |
|---|---|---|
| Définition du « format » | Réponse de 20 à 500 caractères, sans liste ni titre | Le cahier ne le définit pas ; j'ai repris la consigne donnée au chatbot |
| Règle des cas critiques | Un cas critique réussi avant et raté maintenant | L'outil mesure une dégradation, pas l'état de la Baseline |
| Codes de retour | `0` = PASS, `1` = REGRESSION, `2` = erreur technique | Distinguer « la qualité a baissé » de « l'outil n'a pas pu s'exécuter » ; le hook bloque dans les deux cas |
| API | Une API minimale entre la base et le tableau de bord | Fournir `/health` et séparer les rôles |
| Poids du score | 0,6 / 0,3 / 0,1, posés comme hypothèse | Le contenu compte plus que la forme ; à valider par la recette |

### 6.4 Une difficulté rencontrée et comment je l'ai résolue

> **[Probléme:]** Travailler sur un ordinateur prêté hébergeant déjà d'autres conteneurs (Spark) et un service Ollama local, tout en devant garantir un lancement reproductible sans conflit de noms ni de ports (11434, 8000, 8501).

> **[Solution:]** Isolation complète des trois services dans docker-compose.yml avec des noms explicites (regression_llm_ollama, regression_llm_api, regression_llm_dashboard), mise en place d'un healthcheck sur /health pour attendre le démarrage de l'API avant celui du tableau de bord Streamlit, et gestion stricte des fins de ligne LF (.gitattributes) pour que le hook Git pre-push s'exécute sans erreur sous Windows.

### 6.5 Ma méthode de travail

J'ai réalisé l'ensemble de ce projet seule et avec des contraintes matérielles importantes. Pour avancer efficacement, j'ai découpé le travail par petites briques indépendantes, en testant chaque module avant de passer au suivant.

J'ai également utilisé un **assistant d'IA comme support technique** pour accélérer le développement de certaines parties (notamment l'interface Streamlit, FastAPI et Docker) et résoudre rapidement les erreurs liées à mon environnement. Mon rôle a été de piloter l'architecture globale, de tester chaque composant en conditions réelles, d'ajuster les paramètres aux limites de mon matériel et de valider les choix de conception qui structurent ce projet.

---

## 7. Limites et perspectives

### 7.1 Limites

1. **Taille du modèle évalué.** Un modèle de 1 milliard de paramètres limite la qualité des réponses, donc le niveau absolu des scores (similarité 0,626, couverture 47,1 %).
2. **Baseline de faible niveau.** Avec 45,63 sur 100, la Baseline laisse peu d'écart entre une version correcte et une version dégradée.
3. **Temps d'exécution.** 336 s pour 36 cas sur CPU, contre 180 s visées.
4. **Petit jeu de test.** 36 cas couvrent 4 catégories mais restent un échantillon limité du support informatique réel.
5. **Faux positifs mesurés par approximation.** Le taux de 0 % repose sur 2 versions seulement ; une mesure solide demanderait un jugement humain de chaque réponse reformulée.
6. **Recall sur 3 dégradations franches.** Une dégradation subtile pourrait passer inaperçue.
7. **Poids du score non optimisés.** Les poids 0,6 / 0,3 / 0,1 sont une hypothèse, pas le résultat d'une optimisation.
8. **Déploiement mesuré sur le poste de développement**, pas sur une machine vierge.

### 7.2 Perspectives

**À court terme (corriger les écarts de la recette) :**

- exécuter l'outil sur un **poste avec GPU** ou avec un modèle plus léger, pour tenir les 180 s ;
- tester un **modèle d'embeddings multilingue** (par exemple `paraphrase-multilingual-MiniLM-L12-v2`), plus adapté à un dataset en français, et un **modèle LLM plus grand** ;
- **enrichir le dataset** et tester des dégradations plus subtiles ;
- **optimiser les poids** du score avec davantage de campagnes.

**Évolutions prévues par le cahier des charges (hors engagement ferme) :**

- un **éditeur collaboratif du Golden Dataset** avec workflow d'approbation métier ;
- la **génération automatique de rapports PDF mensuels**.

---

## 8. Conclusion

Le projet répond au problème posé : un outil local, gratuit et reproductible qui évalue une nouvelle version d'un chatbot contre un référentiel, détecte les régressions, bloque la mise en production et alerte l'équipe. Sur les critères de détection (recall de 100 %, 0 % de faux positifs), de reproductibilité (0,02 %), d'alerte (0,69 s) et de déploiement, les objectifs sont atteints. Le temps d'exécution et la qualité absolue du modèle évalué restent sous les seuils du cahier, et je les documente plutôt que de les masquer.

### Compétences acquises

| Domaine | Ce que j'ai appris |
|---|---|
| **IA et LLMOps** | Évaluer un LLM local, mesurer la similarité sémantique avec des embeddings, comprendre pourquoi la température 0 garantit la reproductibilité |
| **Données** | Construire un Golden Dataset, le valider par un schéma, respecter l'anonymisation |
| **Développement** | Python structuré en modules, SQLite, API avec FastAPI, tableau de bord avec Streamlit |
| **Industrialisation** | Codes de retour, hook Git, webhook d'alerte, conteneurs Docker, supervision `/health` |
| **Gestion de projet** | Prioriser seule, justifier chaque choix, documenter les limites avec honnêteté |

---

## 9. Annexes

### Annexe A : arborescence du dépôt

```
regression-llm/
├── .env.example          modèle des secrets
├── .gitignore, .gitattributes
├── requirements.txt
├── config.py  llm.py  scoring.py  db.py  engine.py  verdict.py
├── alert.py   cli.py  api.py      dashboard.py
├── recette.py  verifier_dataset.py
├── Dockerfile  docker-compose.yml
├── data/         golden_dataset.json, historique.db
├── prompts/      nominal, ameliore, reformule, degrade_1_vague, degrade_2_anglais, degrade_3_refus
├── configs/      7 configurations JSON (dont candidat.json)
├── hooks/        pre-push
├── rapports/     rapports JSON des campagnes
└── docs/         L4, L6, L7, PV_recette_auto.md, dictionnaire_donnees.md, captures/
```

### Annexe B : extraits de code clés

**La formule du score** (`scoring.py`) :

```python
total = 100 * (POIDS_SENS * sens + POIDS_MOTS_CLES * mots + POIDS_FORMAT * fmt)
```

avec `POIDS_SENS = 0.6`, `POIDS_MOTS_CLES = 0.3` et `POIDS_FORMAT = 0.1` (fichier `config.py`).

**La règle du verdict** (`verdict.py`) :

```python
# Règle 1 : baisse globale trop forte
if baisse > seuil:
    motifs.append(f"baisse globale de {baisse} points (seuil toléré : {seuil})")

# Règle 2 : un cas critique réussi avant et raté maintenant
reussis_avant = {r["id_cas"] for r in res_base if r["reussi"]}
for r in res_cand:
    if r["criticite"] == "critique" and not r["reussi"] and r["id_cas"] in reussis_avant:
        motifs.append(f"cas critique {r['id_cas']} réussi avant, raté maintenant")
```

**Le hook Git** (`hooks/pre-push`) :

```sh
"$PY" cli.py run configs/candidat.json
statut=$?
if [ $statut -ne 0 ]; then
  echo "[hook] PUSH BLOQUÉ (code de retour $statut)."
  exit 1
fi
```

### Annexe C : glossaire

| Terme | Définition |
|---|---|
| **LLM** | Modèle de langage : le « cerveau » d'un chatbot |
| **Prompt système** | Les consignes données au chatbot avant les questions |
| **Régression silencieuse** | Dégradation de certaines réponses, après une modification, sans que personne ne la remarque |
| **Golden Dataset** | Le jeu de questions de référence, avec réponses attendues, mots-clés et criticité |
| **Baseline** | La version de référence à laquelle on compare les nouvelles |
| **Embedding** | Représentation d'un texte par un vecteur de nombres ; deux textes de même sens ont des vecteurs proches |
| **Similarité cosinus** | Mesure de proximité entre deux vecteurs, de 0 à 1 |
| **Température 0** | Le modèle choisit toujours le mot le plus probable : mêmes questions, mêmes réponses |
| **Cas critique** | Cas dont un échec est grave (risque de sécurité ou employé bloqué) |
| **Code de retour** | Nombre renvoyé par un programme : 0 = tout va bien, autre = problème |
| **Hook Git** | Petit programme que Git lance automatiquement (ici avant un `push`) |
| **Webhook** | Adresse web secrète qui permet d'envoyer un message dans un salon (Discord) |
| **Healthcheck** | Vérification régulière qu'un service répond (`/health`) |
| **CI/CD** | Chaîne automatique qui teste un changement avant de le mettre en production |

### Annexe D : liste des captures d'écran

Toutes les captures sont dans `docs/captures/`.

| Étape | Captures |
|---|---|
| **0 : préparation** | `c01_versions_outils`, `c02_venv_active`, `c03_depot_github_vide` |
| **1 : dataset** | `c04_dataset_valide`, `c05_dataset_casse_erreurs` |
| **2 : configuration** | `c06_install_requirements`, `c07_gitignore_env_exclu` |
| **3 : LLM local** | `c08_ollama_pull`, `c09_ollama_list`, `c10_test_llm` |
| **4 : notation** | `c11_test_scoring` |
| **5 : base SQLite** | `c12_base_sqlite_tables` |
| **7 : verdict** | `c13_test_verdict` |
| **8 : alerte** | `c14_alerte_discord_recue`, `c15_temps_envoi` |
| **9 : CLI** | `c16_baseline_enregistree`, `c17_baseline_protegee`, `c18_verdict_pass`, `c19_code_retour_0`, `c20_verdict_regression`, `c21_code_retour_1`, `c22_alerte_apres_regression`, `c23_historique_cli`, `c24_rapport_json` |
| **10 : API** | `c25_health`, `c26_swagger_docs` |
| **11 : tableau de bord** | `c27_dashboard_historique`, `c28_dashboard_categories`, `c29_dashboard_inspecteur` |
| **12 : hook Git** | `c30_push_bloque`, `c31_push_autorise` |
| **13 : recette** | `c32_recette_resultat` |
| **14 : Docker** | `c33_docker_build`, `c34_docker_ps`, `c35_health_docker` |

*La capture `c36` (chronométrage de l'installation sur machine vierge) n'a pas été réalisée séparément : la durée d'environ 14 minutes est déduite des horodatages de `c33` et `c34`.*
