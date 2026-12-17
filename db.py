"""Base SQLite : historique des campagnes, résultats cas par cas, Baseline protégée."""
import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime

from config import CHEMIN_DB

SCHEMA = """
CREATE TABLE IF NOT EXISTS campagnes (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    date_run          TEXT    NOT NULL,
    nom_version       TEXT    NOT NULL,
    modele            TEXT    NOT NULL,
    hash_dataset      TEXT    NOT NULL,
    hash_prompt       TEXT    NOT NULL,
    score_global      REAL    NOT NULL,
    duree_s           REAL    NOT NULL,
    verdict           TEXT    NOT NULL,
    ecart_vs_baseline REAL,
    est_baseline      INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS resultats (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    campagne_id       INTEGER NOT NULL REFERENCES campagnes(id),
    id_cas            TEXT    NOT NULL,
    categorie         TEXT    NOT NULL,
    criticite         TEXT    NOT NULL,
    question          TEXT    NOT NULL,
    reponse_attendue  TEXT    NOT NULL,
    reponse           TEXT    NOT NULL,
    latence_s         REAL    NOT NULL,
    score_semantique  REAL    NOT NULL,
    score_mots_cles   REAL    NOT NULL,
    mots_trouves      TEXT    NOT NULL,
    mots_manquants    TEXT    NOT NULL,
    score_format      REAL    NOT NULL,
    detail_format     TEXT    NOT NULL,
    score_cas         REAL    NOT NULL,
    reussi            INTEGER NOT NULL
);

CREATE UNIQUE INDEX IF NOT EXISTS une_seule_baseline
    ON campagnes(est_baseline) WHERE est_baseline = 1;
"""


@contextmanager
def connexion():
    CHEMIN_DB.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(CHEMIN_DB)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA)  # crée les tables si elles n'existent pas
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def _en_dict(ligne):
    """Transforme une ligne SQL en dictionnaire (et les listes JSON en vraies listes)."""
    d = dict(ligne)
    for cle in ("mots_trouves", "mots_manquants"):
        if cle in d:
            d[cle] = json.loads(d[cle])
    return d


def enregistrer_campagne(campagne, verdict, ecart):
    """Enregistre une campagne et tous ses résultats. Retourne l'id de la campagne."""
    with connexion() as conn:
        curseur = conn.execute(
            """INSERT INTO campagnes (date_run, nom_version, modele, hash_dataset,
               hash_prompt, score_global, duree_s, verdict, ecart_vs_baseline)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (datetime.now().isoformat(timespec="seconds"), campagne["nom_version"],
             campagne["modele"], campagne["hash_dataset"], campagne["hash_prompt"],
             campagne["score_global"], campagne["duree_s"], verdict, ecart),
        )
        campagne_id = curseur.lastrowid
        for r in campagne["resultats"]:
            conn.execute(
                """INSERT INTO resultats (campagne_id, id_cas, categorie, criticite,
                   question, reponse_attendue, reponse, latence_s, score_semantique,
                   score_mots_cles, mots_trouves, mots_manquants, score_format,
                   detail_format, score_cas, reussi)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (campagne_id, r["id_cas"], r["categorie"], r["criticite"], r["question"],
                 r["reponse_attendue"], r["reponse"], r["latence_s"], r["score_semantique"],
                 r["score_mots_cles"], json.dumps(r["mots_trouves"], ensure_ascii=False),
                 json.dumps(r["mots_manquants"], ensure_ascii=False), r["score_format"],
                 r["detail_format"], r["score_cas"], r["reussi"]),
            )
        return campagne_id


def baseline_active():
    """La campagne de référence actuelle, ou None s'il n'y en a pas."""
    with connexion() as conn:
        ligne = conn.execute("SELECT * FROM campagnes WHERE est_baseline = 1").fetchone()
        return dict(ligne) if ligne else None


def definir_baseline(campagne_id, force=False):
    """Fait de cette campagne la Baseline. Refuse d'écraser l'ancienne sans force=True."""
    with connexion() as conn:
        ancienne = conn.execute("SELECT id FROM campagnes WHERE est_baseline = 1").fetchone()
        if ancienne and not force:
            raise ValueError(f"La Baseline n°{ancienne['id']} existe déjà (utilisez --force).")
        conn.execute("UPDATE campagnes SET est_baseline = 0 WHERE est_baseline = 1")
        conn.execute(
            "UPDATE campagnes SET est_baseline = 1, verdict = 'BASELINE' WHERE id = ?",
            (campagne_id,),
        )


def lister_campagnes():
    with connexion() as conn:
        lignes = conn.execute("SELECT * FROM campagnes ORDER BY id").fetchall()
        return [dict(ligne) for ligne in lignes]


def une_campagne(campagne_id):
    with connexion() as conn:
        ligne = conn.execute("SELECT * FROM campagnes WHERE id = ?", (campagne_id,)).fetchone()
        return dict(ligne) if ligne else None


def resultats_campagne(campagne_id):
    with connexion() as conn:
        lignes = conn.execute(
            "SELECT * FROM resultats WHERE campagne_id = ? ORDER BY id_cas", (campagne_id,)
        ).fetchall()
        return [_en_dict(ligne) for ligne in lignes]


def scores_par_categorie(campagne_id):
    with connexion() as conn:
        lignes = conn.execute(
            """SELECT categorie, ROUND(AVG(score_cas), 1) AS score_moyen, COUNT(*) AS nb_cas
               FROM resultats WHERE campagne_id = ? GROUP BY categorie ORDER BY categorie""",
            (campagne_id,),
        ).fetchall()
        return [dict(ligne) for ligne in lignes]