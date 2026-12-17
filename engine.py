"""Moteur d'évaluation : interroge le LLM sur chaque cas, note, calcule le score global."""
import hashlib
import time
from pathlib import Path

import llm
import scoring
from config import CHEMIN_DATASET, SEUIL_CAS_REUSSI


def empreinte_fichier(chemin):
    """Empreinte (hash) d'un fichier : change dès qu'un seul caractère change."""
    return hashlib.sha256(Path(chemin).read_bytes()).hexdigest()[:12]


def empreinte_texte(texte):
    return hashlib.sha256(texte.encode("utf-8")).hexdigest()[:12]


def lancer_campagne(config, dataset, afficher=True):
    """Évalue la configuration sur tous les cas du dataset."""
    prompt = Path(config["prompt_fichier"]).read_text(encoding="utf-8").strip()
    resultats = []
    debut = time.perf_counter()

    for i, cas in enumerate(dataset, start=1):
        reponse, latence = llm.interroger(config["modele"], prompt, cas["question_entree"])
        note = scoring.noter_cas(reponse, cas)
        reussi = note["score_cas"] >= SEUIL_CAS_REUSSI
        resultats.append({
            "id_cas": cas["id_cas"],
            "categorie": cas["categorie"],
            "criticite": cas["criticite"],
            "question": cas["question_entree"],
            "reponse_attendue": cas["reponse_attendue"],
            "reponse": reponse,
            "latence_s": round(latence, 2),
            **note,
            "reussi": int(reussi),
        })
        if afficher:
            etat = "OK" if reussi else "RATÉ"
            print(f"[{i:02d}/{len(dataset)}] cas {cas['id_cas']} : {note['score_cas']:5.1f}/100 {etat}")

    duree = time.perf_counter() - debut
    score_global = round(sum(r["score_cas"] for r in resultats) / len(resultats), 2)
    return {
        "nom_version": config["nom_version"],
        "modele": config["modele"],
        "hash_dataset": empreinte_fichier(CHEMIN_DATASET),
        "hash_prompt": empreinte_texte(prompt),
        "score_global": score_global,
        "duree_s": round(duree, 2),
        "resultats": resultats,
    }