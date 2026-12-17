"""Comparaison d'une campagne candidate à la Baseline et verdict PASS / REGRESSION."""


def cas_en_regression(res_cand, res_base, marge=10.0):
    """Cas dont la note a baissé de plus de `marge` points par rapport à la Baseline."""
    anciens = {r["id_cas"]: r for r in res_base}
    liste = []
    for r in res_cand:
        ancien = anciens.get(r["id_cas"])
        if ancien and ancien["score_cas"] - r["score_cas"] > marge:
            liste.append({
                "id_cas": r["id_cas"],
                "criticite": r["criticite"],
                "score_avant": ancien["score_cas"],
                "score_apres": r["score_cas"],
            })
    return liste


def decider(score_cand, score_base, res_cand, res_base, seuil):
    """Règle du verdict (EF-04). Retourne un dictionnaire avec le détail."""
    baisse = round(score_base - score_cand, 2)
    motifs = []

    # Règle 1 : baisse globale trop forte
    if baisse > seuil:
        motifs.append(f"baisse globale de {baisse} points (seuil toléré : {seuil})")

    # Règle 2 : un cas critique réussi avant et raté maintenant
    reussis_avant = {r["id_cas"] for r in res_base if r["reussi"]}
    for r in res_cand:
        if r["criticite"] == "critique" and not r["reussi"] and r["id_cas"] in reussis_avant:
            motifs.append(f"cas critique {r['id_cas']} réussi avant, raté maintenant")

    return {
        "verdict": "REGRESSION" if motifs else "PASS",
        "ecart": round(score_cand - score_base, 2),
        "motifs": motifs,
        "cas_en_regression": cas_en_regression(res_cand, res_base),
    }