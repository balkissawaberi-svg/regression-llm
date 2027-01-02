# 🛡️ Détection Automatique de Régression pour Modèles LLM (`regression-llm`)

**Auteure :** Balkissa Abdourahman Waberi, 2ᵉ année Intelligence Artificielle (spécialisation Chatbots), CMC Casablanca-Settat (Nouaceur)

**Projet :** Model Regression Detection System (référence CDC-IA-2026-P01)

---

## 📑 Sommaire

1. [Objectif du projet](#-objectif-du-projet)
2. [Architecture et structure du dépôt](#️-architecture-et-structure-du-dépôt)
3. [Déroulement du projet étape par étape](#-déroulement-du-projet-étape-par-étape)
4. [Résultats de la recette et limites](#-résultats-de-la-recette-et-limites)
5. [Installation et démarrage rapide](#️-installation-et-démarrage-rapide)
6. [Livrables documentaires](#-livrables-documentaires)

---

## 🎯 Objectif du projet

Lorsqu'on modifie un *prompt*, un paramètre ou un modèle sur un chatbot en production, une amélioration sur un cas peut provoquer une **régression silencieuse** sur d'autres questions essentielles.

Ce projet met en place une chaîne complète de **non-régression automatisée** pour un assistant de support informatique (IT) :

1. Exécuter une batterie de **36 cas de test de référence** (*Golden Dataset*) sur un LLM local (**Ollama / `llama3.2:1b`**).
2. Évaluer chaque réponse selon **trois critères pondérés** (similarité sémantique `60 %`, couverture des mots-clés `30 %`, respect du format `10 %`).
3. Comparer la version candidate à une **Baseline** enregistrée dans une base **SQLite** et rendre un verdict automatique (**`PASS`** ou **`REGRESSION`**).
4. **Bloquer automatiquement tout `git push`** en cas de régression via un hook Git `pre-push`, et envoyer une **alerte temps réel sur Discord**.
5. Visualiser les résultats via une **API REST (FastAPI)** et un **tableau de bord interactif (Streamlit)**, et déployer l'ensemble avec **Docker Compose**.

Tout fonctionne **en local**, avec des outils libres, sans aucun frais et sans envoyer de données à un service externe.

---

## 🏗️ Architecture et structure du dépôt

### Le trajet d'une évaluation

`cli.py` lit une configuration, vérifie le dataset, puis `engine.py` pose chaque question au chatbot (`llm.py`). `scoring.py` note chaque réponse, `verdict.py` compare à la Baseline, `db.py` enregistre, et `alert.py` prévient si régression. Le code de retour (**`0`** = `PASS`, **`1`** = `REGRESSION`, **`2`** = erreur technique) part vers le hook Git. L'API (`api.py`) lit la base, et le tableau de bord (`dashboard.py`) lit l'API.

### Structure du dépôt

```text
regression-llm/
├── .env.example                 # Modèle des variables d'environnement (le vrai .env est exclu de Git)
├── .gitignore                   # Exclut .env, .venv, la base locale et les rapports
├── .gitattributes               # Impose les fins de ligne LF au hook
├── requirements.txt             # Dépendances Python du projet
├── config.py                    # Paramètres globaux et chargement de la configuration
├── verifier_dataset.py          # Script de validation structurelle du Golden Dataset
├── llm.py                       # Connecteur vers le modèle local Ollama (température = 0)
├── scoring.py                   # Moteur de notation multi-critères (0.6 / 0.3 / 0.1)
├── db.py                        # Gestion de la base SQLite (campagnes et résultats)
├── engine.py                    # Orchestrateur d'exécution des 36 cas de test
├── verdict.py                   # Règles de décision PASS / REGRESSION (seuil + cas critiques)
├── alert.py                     # Envoi des alertes via webhook Discord
├── cli.py                       # Interface en ligne de commande (run, baseline, historique)
├── api.py                       # API REST FastAPI (/health, /campagnes, /comparaison)
├── dashboard.py                 # Interface graphique Streamlit (3 onglets d'analyse)
├── recette.py                   # Script automatisé de recette et de non-régression
├── Dockerfile                   # Image Docker de l'application Python
├── docker-compose.yml           # Orchestration des 3 services (Ollama, API, Dashboard)
├── data/
│   └── golden_dataset.json      # Jeu de référence de 36 cas de support IT
├── prompts/                     # Variantes de prompts testées (nominal, amélioré, dégradés...)
├── configs/                     # Fichiers de configuration JSON par version candidate
├── hooks/
│   └── pre-push                 # Hook Git bloquant la mise en production en cas de régression
├── rapports/                    # Rapports JSON générés après chaque campagne
└── docs/
    ├── PV_recette_auto.md       # Procès-verbal généré automatiquement par recette.py
    ├── L4_rapport_evaluation_recette.md
    ├── L6_dossier_exploitation.md
    ├── L7_rapport_final.md
    └── captures/                # Captures d'écran chronologiques de réalisation (c01 à c35)
```

---

## 🚀 Déroulement du projet étape par étape

### Étape 0 : préparation de l'environnement et initialisation Git

Vérification des versions de Python, Git et Ollama, création et activation de l'environnement virtuel `.venv`, puis initialisation du dépôt distant sur GitHub.

| Vérification des outils | Environnement virtuel activé | Dépôt GitHub initialisé |
| :---: | :---: | :---: |
| ![Versions outils](docs/captures/c01_versions_outils.png) | ![Venv activé](docs/captures/c02_venv_active.png) | ![Dépôt GitHub](docs/captures/c03_depot_github_vide.png) |

---

### Étape 1 : construction et validation du Golden Dataset

Création d'un jeu de données de référence (`data/golden_dataset.json`) composé de **36 cas** répartis sur 4 catégories (*Logiciels*, *Matériel*, *Mots de passe*, *Réseau*), avec un niveau de criticité (`critique` / `normale`). Développement du script `verifier_dataset.py` pour détecter toute anomalie avant exécution.

| Validation du dataset conforme | Détection d'erreurs sur un dataset corrompu |
| :---: | :---: |
| ![Dataset valide](docs/captures/c04_dataset_valide.png) | ![Dataset erreurs](docs/captures/c05_dataset_casse_erreurs.png) |

---

### Étape 2 : installation des dépendances et sécurisation des secrets

Installation des bibliothèques Python (`requirements.txt`) et mise en place du fichier `.gitignore` afin d'exclure les secrets locaux (`.env`), l'environnement virtuel (`.venv`) et la base locale (`historique.db`).

| Installation des dépendances | Vérification de l'exclusion de `.env` |
| :---: | :---: |
| ![Install requirements](docs/captures/c06_install_requirements.png) | ![Gitignore](docs/captures/c07_gitignore_env_exclu.png) |

---

### Étape 3 : LLM local (Ollama) et connecteur `llm.py`

Téléchargement du modèle local `llama3.2:1b` via Ollama et développement de `llm.py` avec une **température fixée à `0`** pour garantir la reproductibilité des évaluations, et `num_predict` ajusté à `60` tokens pour limiter la latence sur CPU.

| Téléchargement du modèle | Liste des modèles locaux | Test du connecteur `llm.py` |
| :---: | :---: | :---: |
| ![Ollama pull](docs/captures/c08_ollama_pull.png) | ![Ollama list](docs/captures/c09_ollama_list.png) | ![Test LLM](docs/captures/c10_test_llm.png) |

---

### Étape 4 : moteur de notation multi-critères (`scoring.py`)

Calcul d'un score sur 100 combinant :

* **60 %** de similarité sémantique par embeddings (`all-MiniLM-L6-v2`) ;
* **30 %** de couverture des mots-clés factuels attendus ;
* **10 %** de respect du format de réponse.

![Test du scoring](docs/captures/c11_test_scoring.png)

---

### Étape 5 : persistance de l'historique dans SQLite (`db.py`)

Création de la base relationnelle `data/historique.db`, structurée en deux tables (`campagnes` et `resultats`), pour conserver l'historique complet des évaluations et comparer les réponses cas par cas.

![Tables SQLite](docs/captures/c12_base_sqlite_tables.png)

---

### Étapes 6 et 7 : moteur d'exécution (`engine.py`) et règles de verdict (`verdict.py`)

Configuration de 6 variantes de prompts (`nominal`, `ameliore`, `reformule` et 3 versions volontairement dégradées) et implémentation des règles de décision :

* **`REGRESSION` (code `1`)** si le score moyen chute de plus de **5 points** par rapport à la Baseline **ou** si au moins **un cas critique** réussi dans la Baseline échoue dans la version candidate ;
* **`PASS` (code `0`)** sinon.

![Test des règles de verdict](docs/captures/c13_test_verdict.png)

---

### Étape 8 : alerte automatique sur Discord (`alert.py`)

Configuration d'un webhook Discord, stocké dans `.env`, qui envoie une alerte dès qu'une régression est détectée (temps d'envoi mesuré : `0,69 s`).

| Notification reçue sur Discord | Mesure du temps d'envoi |
| :---: | :---: |
| ![Alerte Discord](docs/captures/c14_alerte_discord_recue.png) | ![Temps envoi](docs/captures/c15_temps_envoi.png) |

---

### Étape 9 : ligne de commande (`cli.py`) et campagnes de test

Développement de `cli.py`, qui permet :

* d'enregistrer et de **protéger la Baseline** (`45.63/100`) ;
* de valider une version améliorée (`ameliore` : `46.54/100`, verdict `PASS`, code `0`) ;
* de bloquer une version dégradée (`degrade_1_vague` : verdict `REGRESSION`, code `1`). Cette version a un score global de `47.50/100`, **supérieur** à la Baseline : c'est l'échec de deux **cas critiques** qui a déclenché le blocage.

| Enregistrement de la Baseline | Protection contre l'écrasement |
| :---: | :---: |
| ![Baseline enregistrée](docs/captures/c16_baseline_enregistree.png) | ![Baseline protégée](docs/captures/c17_baseline_protegee.png) |

| Verdict `PASS` (`ameliore`) | Code de retour `0` |
| :---: | :---: |
| ![Verdict PASS](docs/captures/c18_verdict_pass.png) | ![Code retour 0](docs/captures/c19_code_retour_0.png) |

| Verdict `REGRESSION` (`degrade_1_vague`) | Code de retour `1` | Alerte Discord déclenchée |
| :---: | :---: | :---: |
| ![Verdict REGRESSION](docs/captures/c20_verdict_regression.png) | ![Code retour 1](docs/captures/c21_code_retour_1.png) | ![Alerte régression](docs/captures/c22_alerte_apres_regression.png) |

| Consultation de l'historique | Rapport JSON détaillé généré |
| :---: | :---: |
| ![Historique CLI](docs/captures/c23_historique_cli.png) | ![Rapport JSON](docs/captures/c24_rapport_json.png) |

---

### Étape 10 : API REST avec FastAPI (`api.py`)

Exposition des données d'évaluation et de comparaison via une API FastAPI (port `8000`), avec un point de contrôle `/health` et la documentation interactive Swagger `/docs`.

| Point de contrôle `/health` | Documentation interactive `/docs` |
| :---: | :---: |
| ![Health API](docs/captures/c25_health.png) | ![Swagger Docs](docs/captures/c26_swagger_docs.png) |

---

### Étape 11 : tableau de bord Streamlit (`dashboard.py`)

Interface web (port `8501`) connectée à l'API, pour suivre l'évolution des campagnes, analyser les scores par catégorie et inspecter côte à côte la réponse attendue, l'ancienne et la nouvelle sur chaque cas en régression.

| Onglet Historique | Onglet Par catégorie | Onglet Inspecteur de cas |
| :---: | :---: | :---: |
| ![Dashboard historique](docs/captures/c27_dashboard_historique.png) | ![Dashboard catégories](docs/captures/c28_dashboard_categories.png) | ![Dashboard inspecteur](docs/captures/c29_dashboard_inspecteur.png) |

---

### Étape 12 : blocage automatique avant mise en production (`hooks/pre-push`)

Hook Git `pre-push` (fins de ligne LF garanties par `.gitattributes`) qui lance l'évaluation avant chaque `git push` et **annule l'envoi** si une régression est détectée.

| `git push` bloqué sur un prompt dégradé | `git push` autorisé après correction |
| :---: | :---: |
| ![Push bloqué](docs/captures/c30_push_bloque.png) | ![Push autorisé](docs/captures/c31_push_autorise.png) |

---

### Étape 13 : recette automatisée (`recette.py`)

Exécution de la campagne de recette complète, dont le procès-verbal est `docs/PV_recette_auto.md` :

* **5 versions testées, 5 verdicts conformes** aux attentes (`ameliore` et `reformule` en `PASS`, les 3 versions dégradées en `REGRESSION`) ;
* **100 %** de détection des régressions (recall, 3 sur 3) et **0 %** de faux positifs (0 sur 2) ;
* reproductibilité (REC-01) : **0,02 %** d'écart entre deux exécutions identiques.

Les points qui n'atteignent pas leurs seuils sont détaillés dans la section « Résultats de la recette et limites ».

![Résultat de la recette](docs/captures/c32_recette_resultat.png)

---

### Étape 14 : conteneurisation avec Docker Compose (`Dockerfile` et `docker-compose.yml`)

Empaquetage de l'application en trois services isolés : `regression_llm_ollama`, `regression_llm_api` (avec contrôle de santé intégré sur `/health`) et `regression_llm_dashboard`.

| Construction des conteneurs | État des services (`docker compose ps`) | Vérification de `/health` sous Docker |
| :---: | :---: | :---: |
| ![Docker build](docs/captures/c33_docker_build.png) | ![Docker ps](docs/captures/c34_docker_ps.png) | ![Health Docker](docs/captures/c35_health_docker.png) |

---

## 📊 Résultats de la recette et limites

| Critère | Seuil | Mesuré | État |
| :--- | :---: | :---: | :---: |
| REC-01 Reproductibilité | ≤ 1 % | **0,02 %** | ✅ |
| REC-02 Blocage effectif et alerte | 100 % | Bloqué (code `1`), alerte en **0,69 s** | ✅ |
| REC-03 Durée de 36 cas | < 180 s | **336 s** | ❌ |
| REC-04 Déploiement | < 15 min | **environ 14 min** (poste de développement) | ✅ |
| Recall régression | 100 % | **100 %** (3 sur 3) | ✅ |
| Faux positifs | ≤ 10 % | **0 %** (0 sur 2) | ✅ |
| Similarité sémantique moyenne | ≥ 0,80 | **0,626** | ❌ |
| Couverture factuelle | ≥ 85 % | **47,1 %** | ❌ |

**Verdict de recette : Go conditionnel.** L'outil détecte et bloque bien les régressions, de façon reproductible et avec alerte. En revanche, le temps d'exécution et la qualité absolue du chatbot évalué n'atteignent pas leurs seuils.

**Limites principales :**

* le modèle évalué est petit (1 milliard de paramètres) et tourne sur CPU, sans GPU ;
* la Baseline est de faible niveau (`45.63/100`), ce qui sépare peu les versions par le seul score global ; la règle des cas critiques est alors essentielle ;
* le jeu de test compte 36 cas, et le taux de faux positifs repose sur 2 versions seulement.

Le détail complet est dans `docs/L4_rapport_evaluation_recette.md` et `docs/L7_rapport_final.md`.

---

## ⚙️ Installation et démarrage rapide

### Avec Docker (recommandé)

```bash
git clone https://github.com/balkissawaberi-svg/regression-llm.git
cd regression-llm
copy .env.example .env        # Windows ; sous Linux ou macOS : cp .env.example .env
```

Ouvre `.env` et renseigne `WEBHOOK_URL` (URL du webhook Discord) et `WEBHOOK_TYPE=discord`. Puis :

```bash
docker compose up -d --build
docker compose exec ollama ollama pull llama3.2:1b
docker compose run --rm api python cli.py run configs/nominal.json --baseline
```

* API FastAPI : <http://localhost:8000/docs>
* Supervision : <http://localhost:8000/health>
* Tableau de bord Streamlit : <http://localhost:8501>

### Sans Docker

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
ollama pull llama3.2:1b
python cli.py run configs/nominal.json --baseline
```

### Utilisation courante

| Je veux... | Commande |
| :--- | :--- |
| Valider le dataset | `python verifier_dataset.py data/golden_dataset.json` |
| Évaluer une version | `python cli.py run configs/ameliore.json` |
| Voir l'historique | `python cli.py historique` |
| Remplacer la Baseline | `python cli.py baseline ID --force` |
| Lancer la recette automatique | `python recette.py` |
| Activer le blocage Git | `copy hooks\pre-push .git\hooks\pre-push` |

Avec Docker, préfixe les commandes `python ...` par `docker compose run --rm api`. Une évaluation de 36 cas dure environ 6 minutes sur un poste sans GPU.

---

## 📄 Livrables documentaires

* [`docs/PV_recette_auto.md`](docs/PV_recette_auto.md) : procès-verbal brut généré par `recette.py`
* [`docs/L4_rapport_evaluation_recette.md`](docs/L4_rapport_evaluation_recette.md) : rapport d'évaluation et PV de recette
* [`docs/L6_dossier_exploitation.md`](docs/L6_dossier_exploitation.md) : dossier d'exploitation et guide utilisateur
* [`docs/L7_rapport_final.md`](docs/L7_rapport_final.md) : rapport final et synthèse technique
