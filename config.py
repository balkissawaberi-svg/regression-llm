"""Configuration centrale du projet : chemins, adresses, poids du score."""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()  # lit le fichier .env (secrets) s'il existe

RACINE = Path(__file__).parent
CHEMIN_DATASET = RACINE / "data" / "golden_dataset.json"
CHEMIN_DB = Path(os.getenv("RDET_DB", str(RACINE / "data" / "historique.db")))

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
API_URL = os.getenv("API_URL", "http://localhost:8000")
WEBHOOK_URL = os.getenv("WEBHOOK_URL", "")
WEBHOOK_TYPE = os.getenv("WEBHOOK_TYPE", "discord")  # "discord" ou "slack"

MODELE_EMBEDDINGS = "paraphrase-multilingual-MiniLM-L12-v2"

# Poids du score composite (hypothèse de départ, à valider pendant la recette)
POIDS_SENS = 0.6
POIDS_MOTS_CLES = 0.3
POIDS_FORMAT = 0.1

# Un cas est "réussi" s'il obtient au moins cette note sur 100
SEUIL_CAS_REUSSI = 70.0