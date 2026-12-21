"""API FastAPI minimale : supervision /health et accès aux résultats pour le tableau de bord."""
from fastapi import FastAPI, HTTPException

import db

app = FastAPI(title="Détection de régression LLM")


@app.get("/health")
def health():
    try:
        nb = len(db.lister_campagnes())
    except Exception as erreur:
        raise HTTPException(status_code=503, detail=f"base inaccessible : {type(erreur).__name__}")
    return {"statut": "ok", "base": "ok", "nb_campagnes": nb}


@app.get("/campagnes")
def campagnes():
    return db.lister_campagnes()


@app.get("/campagnes/{campagne_id}/categories")
def categories(campagne_id: int):
    if not db.une_campagne(campagne_id):
        raise HTTPException(status_code=404, detail="campagne introuvable")
    return db.scores_par_categorie(campagne_id)


@app.get("/comparaison")
def comparaison(candidat: int, base: int | None = None):
    """Pour chaque cas : réponse attendue, ancienne réponse (Baseline), nouvelle réponse."""
    cand = db.une_campagne(candidat)
    if not cand:
        raise HTTPException(status_code=404, detail="campagne candidate introuvable")
    ref = db.une_campagne(base) if base else db.baseline_active()
    if not ref:
        raise HTTPException(status_code=404, detail="aucune campagne de référence")

    anciens = {r["id_cas"]: r for r in db.resultats_campagne(ref["id"])}
    cas = []
    for nouveau in db.resultats_campagne(candidat):
        ancien = anciens.get(nouveau["id_cas"])
        if not ancien:
            continue
        diff = round(nouveau["score_cas"] - ancien["score_cas"], 2)
        cas.append({
            "id_cas": nouveau["id_cas"],
            "categorie": nouveau["categorie"],
            "criticite": nouveau["criticite"],
            "question": nouveau["question"],
            "attendue": nouveau["reponse_attendue"],
            "ancienne": ancien["reponse"],
            "nouvelle": nouveau["reponse"],
            "score_ancien": ancien["score_cas"],
            "score_nouveau": nouveau["score_cas"],
            "diff": diff,
            "en_regression": diff < -10,
            "sens": nouveau["score_semantique"],
            "mots_trouves": nouveau["mots_trouves"],
            "mots_manquants": nouveau["mots_manquants"],
            "format": nouveau["score_format"],
            "detail_format": nouveau["detail_format"],
        })
    return {"candidat": cand, "base": ref, "cas": cas}