"""Alerte proactive : envoie un message sur un webhook (Discord ou Slack)."""
import time

import requests

from config import WEBHOOK_TYPE, WEBHOOK_URL


def construire_message(config, campagne, decision, id_campagne):
    lignes = [
        f"🚨 RÉGRESSION détectée : version « {config['nom_version']} » (campagne n°{id_campagne})",
        f"Score : {campagne['score_global']}/100 (écart vs Baseline : {decision['ecart']:+})",
    ]
    lignes += [f"• {motif}" for motif in decision["motifs"][:5]]
    return "\n".join(lignes)


def envoyer_alerte(message):
    """Envoie le message. Retourne True si l'alerte est partie. Ne plante jamais."""
    if not WEBHOOK_URL:
        print("Alerte non envoyée : WEBHOOK_URL est vide dans le fichier .env")
        return False
    donnees = {"content": message} if WEBHOOK_TYPE == "discord" else {"text": message}
    debut = time.perf_counter()
    try:
        reponse = requests.post(WEBHOOK_URL, json=donnees, timeout=3)
        reponse.raise_for_status()
    except requests.RequestException as erreur:
        print(f"Alerte non envoyée : {type(erreur).__name__}")
        return False
    print(f"Alerte envoyée en {time.perf_counter() - debut:.2f} s")
    return True