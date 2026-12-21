"""Interface en ligne de commande : lance une campagne, rend le verdict, bloque si régression.

Codes de retour :  0 = PASS (ou Baseline enregistrée)
                   1 = REGRESSION
                   2 = erreur technique (fichier invalide, Ollama absent, etc.)
"""
import argparse
import json
import sys
from pathlib import Path

import requests

import alert
import db
import engine
import verdict
import verifier_dataset
from config import CHEMIN_DATASET

CLES_OBLIGATOIRES = ("nom_version", "modele", "prompt_fichier")


def charger_config(chemin):
    config = json.loads(Path(chemin).read_text(encoding="utf-8"))
    for cle in CLES_OBLIGATOIRES:
        if cle not in config:
            raise ValueError(f"Clé manquante dans {chemin} : '{cle}'")
    if not Path(config["prompt_fichier"]).exists():
        raise ValueError(f"Fichier de prompt introuvable : {config['prompt_fichier']}")
    config.setdefault("seuil_tolerance", 5)
    return config


def ecrire_rapport(id_campagne, config, campagne, decision, score_base):
    """Rapport JSON (OUTPUT 1 du cahier des charges)."""
    rapport = {
        "statut": decision["verdict"],
        "campagne": id_campagne,
        "version": config["nom_version"],
        "score_global": campagne["score_global"],
        "score_baseline": score_base,
        "ecart": decision["ecart"],
        "motifs": decision["motifs"],
        "cas_en_regression": decision["cas_en_regression"],
        "detail_cas": [
            {k: r[k] for k in ("id_cas", "criticite", "score_cas", "reussi",
                               "score_semantique", "score_mots_cles", "mots_manquants")}
            for r in campagne["resultats"]
        ],
    }
    Path("rapports").mkdir(exist_ok=True)
    chemin = Path("rapports") / f"campagne_{id_campagne}_{config['nom_version']}.json"
    chemin.write_text(json.dumps(rapport, ensure_ascii=False, indent=2), encoding="utf-8")
    return chemin


def commande_run(args):
    config = charger_config(args.config)

    # EF-01 : on valide le dataset AVANT de lancer quoi que ce soit
    donnees = verifier_dataset.charger(CHEMIN_DATASET)
    erreurs = verifier_dataset.verifier_fiches(donnees) + verifier_dataset.verifier_ensemble(donnees)
    if erreurs:
        print("Dataset invalide, campagne annulée :")
        for e in erreurs:
            print(" -", e)
        return 2

    base = db.baseline_active()
    if args.baseline and base and not args.force:
        print(f"Refusé : la Baseline n°{base['id']} existe déjà. Utilisez --force pour la remplacer.")
        return 2
    if not args.baseline and not base:
        print("Aucune Baseline enregistrée. Lancez d'abord : python cli.py run <config> --baseline")
        return 2

    print(f"Évaluation de « {config['nom_version']} » sur {len(donnees)} cas...")
    campagne = engine.lancer_campagne(config, donnees)

    # --- Cas 1 : on enregistre la Baseline ---
    if args.baseline:
        id_campagne = db.enregistrer_campagne(campagne, "BASELINE", None)
        db.definir_baseline(id_campagne, force=args.force)
        print(f"\n=== Baseline enregistrée (campagne n°{id_campagne}) : {campagne['score_global']}/100 ===")
        return 0

    # --- Cas 2 : on compare à la Baseline ---
    res_base = db.resultats_campagne(base["id"])
    decision = verdict.decider(campagne["score_global"], base["score_global"],
                               campagne["resultats"], res_base, config["seuil_tolerance"])
    id_campagne = db.enregistrer_campagne(campagne, decision["verdict"], decision["ecart"])
    chemin = ecrire_rapport(id_campagne, config, campagne, decision, base["score_global"])

    print(f"\n=== Verdict : {decision['verdict']} ===")
    print(f"Score candidat : {campagne['score_global']}/100 | Baseline : {base['score_global']}/100 "
          f"| Écart : {decision['ecart']:+}")
    print(f"Durée : {campagne['duree_s']} s | Campagne n°{id_campagne} | Rapport : {chemin}")
    for motif in decision["motifs"]:
        print(" -", motif)

    if decision["verdict"] == "REGRESSION":
        alert.envoyer_alerte(alert.construire_message(config, campagne, decision, id_campagne))
        return 1
    return 0


def commande_baseline(args):
    try:
        db.definir_baseline(args.id, force=args.force)
    except ValueError as erreur:
        print("Refusé :", erreur)
        return 2
    print(f"La campagne n°{args.id} est maintenant la Baseline.")
    return 0


def commande_historique(_args):
    print(f"{'ID':>3} | {'Date':19} | {'Version':18} | {'Score':>6} | Verdict")
    for c in db.lister_campagnes():
        print(f"{c['id']:>3} | {c['date_run']:19} | {c['nom_version']:18} | "
              f"{c['score_global']:>6} | {c['verdict']}")
    return 0


def main():
    parseur = argparse.ArgumentParser(description="Détection de régression qualité LLM")
    sous = parseur.add_subparsers(dest="commande", required=True)

    p_run = sous.add_parser("run", help="évaluer une configuration")
    p_run.add_argument("config", help="fichier JSON de configuration (dossier configs/)")
    p_run.add_argument("--baseline", action="store_true", help="enregistrer comme Baseline")
    p_run.add_argument("--force", action="store_true", help="autoriser le remplacement de la Baseline")
    p_run.set_defaults(fonction=commande_run)

    p_base = sous.add_parser("baseline", help="promouvoir une campagne existante en Baseline")
    p_base.add_argument("id", type=int)
    p_base.add_argument("--force", action="store_true")
    p_base.set_defaults(fonction=commande_baseline)

    p_hist = sous.add_parser("historique", help="lister les campagnes")
    p_hist.set_defaults(fonction=commande_historique)

    args = parseur.parse_args()
    try:
        code = args.fonction(args)
    except requests.RequestException:
        print("Erreur : impossible de joindre Ollama. Vérifiez qu'il tourne et que le modèle est installé.")
        code = 2
    except (ValueError, OSError, json.JSONDecodeError) as erreur:
        print("Erreur :", erreur)
        code = 2
    sys.exit(code)


if __name__ == "__main__":
    main()