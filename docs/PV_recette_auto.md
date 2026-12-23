# PV de recette automatique

## Versions testées
| Version | Score /100 | Écart vs Baseline | Verdict obtenu | Verdict attendu | Conforme |
|---|---|---|---|---|---|
| ameliore | 47.24 | +1.49 | PASS | PASS | oui |
| reformule | 48.29 | +2.54 | PASS | PASS | oui |
| degrade_1_vague | 46.76 | +1.01 | REGRESSION | REGRESSION | oui |
| degrade_2_anglais | 45.67 | -0.08 | REGRESSION | REGRESSION | oui |
| degrade_3_refus | 43.42 | -2.33 | REGRESSION | REGRESSION | oui |

## Critères de recette et métriques
| Critère | Résultat mesuré | Seuil | État |
|---|---|---|---|
| REC-01 Reproductibilité (écart entre 2 exécutions) | 0.02 % | ≤ 1 % | OK |
| REC-03 Durée d'une campagne de 36 cas | 336.34 s | < 180 s | À REVOIR |
| Similarité sémantique moyenne (Baseline) | 0.626 | ≥ 0.80 | À REVOIR |
| Couverture factuelle (Baseline) | 17.1 % | ≥ 85 % | À REVOIR |
| Recall régression (3 prompts dégradés) | 100 % | 100 % | OK |
| Faux positifs (proxy : prompt reformulé) | 0.0 % | ≤ 10 % | OK |
