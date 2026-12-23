"""Recette automatique (L4) : vérifie REC-01, REC-03 et les métriques de la section 5.2."""
import os
from pathlib import Path

os.environ["RDET_DB"] = "data/recette.db"  # base SÉPARÉE : on ne touche pas à la vraie Baseline
Path("data/recette.db").unlink(missing_ok=True)

import json
import statistics

import db
import engine
import verdict
import verifier_dataset
from config import CHEMIN_DATASET

dataset = verifier_dataset.charger(CHEMIN_DATASET)


def lancer(nom):
    config = json.loads(Path(f"configs/{nom}.json").read_text(encoding="utf-8"))
    print(f"-> campagne « {nom} »...")
    return engine.lancer_campagne(config, dataset, afficher=False)


# ----- REC-01 : reproductibilité (deux exécutions identiques) -----
a = lancer("nominal")
b = lancer("nominal")
ecart_rec01 = abs(a["score_global"] - b["score_global"]) / a["score_global"] * 100
id_base = db.enregistrer_campagne(a, "BASELINE", None)
db.definir_baseline(id_base)

# ----- Versions candidates -----
attendus = {"ameliore": "PASS", "reformule": "PASS",
            "degrade_1_vague": "REGRESSION", "degrade_2_anglais": "REGRESSION",
            "degrade_3_refus": "REGRESSION"}
lignes, resultats_runs, verdicts = [], {}, {}
for nom, attendu in attendus.items():
    c = lancer(nom)
    d = verdict.decider(c["score_global"], a["score_global"], c["resultats"], a["resultats"], 5)
    db.enregistrer_campagne(c, d["verdict"], d["ecart"])
    resultats_runs[nom] = c
    verdicts[nom] = d["verdict"]
    ok = "oui" if d["verdict"] == attendu else "NON"
    lignes.append(f"| {nom} | {c['score_global']} | {d['ecart']:+} | {d['verdict']} | {attendu} | {ok} |")

# ----- Métriques -----
sens_moyen = statistics.mean(r["score_semantique"] for r in a["resultats"])
couverture = statistics.mean(r["score_mots_cles"] for r in a["resultats"]) * 100
degrades = [n for n in attendus if n.startswith("degrade")]
bloques = sum(1 for n in degrades if verdicts[n] == "REGRESSION")
recall = bloques / len(degrades) * 100

reussis_base = {r["id_cas"] for r in a["resultats"] if r["reussi"]}
rates_reformule = [r for r in resultats_runs["reformule"]["resultats"]
                   if r["id_cas"] in reussis_base and not r["reussi"]]
faux_positifs = len(rates_reformule) / max(1, len(reussis_base)) * 100

def etat(condition):
    return "OK" if condition else "À REVOIR"

rapport = f"""# PV de recette automatique

## Versions testées
| Version | Score /100 | Écart vs Baseline | Verdict obtenu | Verdict attendu | Conforme |
|---|---|---|---|---|---|
{chr(10).join(lignes)}

## Critères de recette et métriques
| Critère | Résultat mesuré | Seuil | État |
|---|---|---|---|
| REC-01 Reproductibilité (écart entre 2 exécutions) | {ecart_rec01:.2f} % | ≤ 1 % | {etat(ecart_rec01 <= 1)} |
| REC-03 Durée d'une campagne de {len(dataset)} cas | {a['duree_s']} s | < 180 s | {etat(a['duree_s'] < 180)} |
| Similarité sémantique moyenne (Baseline) | {sens_moyen:.3f} | ≥ 0.80 | {etat(sens_moyen >= 0.80)} |
| Couverture factuelle (Baseline) | {couverture:.1f} % | ≥ 85 % | {etat(couverture >= 85)} |
| Recall régression (3 prompts dégradés) | {recall:.0f} % | 100 % | {etat(recall == 100)} |
| Faux positifs (proxy : prompt reformulé) | {faux_positifs:.1f} % | ≤ 10 % | {etat(faux_positifs <= 10)} |
"""
Path("docs").mkdir(exist_ok=True)
Path("docs/PV_recette_auto.md").write_text(rapport, encoding="utf-8")
print(rapport)
print("Rapport écrit dans docs/PV_recette_auto.md")