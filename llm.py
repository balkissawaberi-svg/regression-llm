"""Connecteur vers le LLM local (Ollama), à température 0."""
import time

import requests

from config import OLLAMA_URL


def interroger(modele, prompt_systeme, question, timeout=120):
    """Pose une question au modèle. Retourne (réponse, latence en secondes)."""
    corps = {
        "model": modele,
        "stream": False,
        "options": {"temperature": 0, "seed": 42, "num_predict": 60},
        "messages": [
            {"role": "system", "content": prompt_systeme},
            {"role": "user", "content": question},
        ],
    }
    debut = time.perf_counter()
    reponse = requests.post(f"{OLLAMA_URL}/api/chat", json=corps, timeout=timeout)
    reponse.raise_for_status()
    latence = time.perf_counter() - debut
    texte = reponse.json()["message"]["content"].strip()
    return texte, latence


if __name__ == "__main__":  # petit test manuel : python llm.py llama3.2:1b
    import sys

    modele = sys.argv[1] if len(sys.argv) > 1 else "llama3.2:1b"
    prompt = "Tu es l'assistant du support informatique. Réponds en français en 1 à 3 phrases."
    texte, secondes = interroger(modele, prompt, "Comment me connecter au VPN ?")
    print(texte)
    print(f"({secondes:.1f} s)")