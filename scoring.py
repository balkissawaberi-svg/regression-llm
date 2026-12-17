"""Notation d'une réponse : sens + mots-clés + format, puis score composite /100."""
import re
import unicodedata
from functools import lru_cache

import numpy as np

from config import MODELE_EMBEDDINGS, POIDS_FORMAT, POIDS_MOTS_CLES, POIDS_SENS

LONGUEUR_MIN = 20
LONGUEUR_MAX = 500


@lru_cache(maxsize=1)
def _modele():
    """Charge le modèle d'embeddings une seule fois (le premier appel est lent)."""
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(MODELE_EMBEDDINGS)


def normaliser(texte):
    """Minuscules, apostrophes unifiées, sans accents : pour comparer des mots."""
    texte = texte.lower().replace("’", "'")
    texte = unicodedata.normalize("NFD", texte)
    return "".join(c for c in texte if unicodedata.category(c) != "Mn")


def score_semantique(reponse, attendue):
    """Similarité cosinus entre les deux textes, bornée entre 0 et 1."""
    vecteurs = _modele().encode([reponse, attendue], normalize_embeddings=True)
    cosinus = float(np.dot(vecteurs[0], vecteurs[1]))
    return max(0.0, min(1.0, cosinus))


def score_mots_cles(reponse, mots_cles):
    """Proportion des mots-clés obligatoires présents dans la réponse."""
    texte = normaliser(reponse)
    trouves = [m for m in mots_cles if normaliser(m) in texte]
    manquants = [m for m in mots_cles if normaliser(m) not in texte]
    return len(trouves) / len(mots_cles), trouves, manquants


def score_format(reponse):
    """1.0 si la réponse est courte et sans liste ni titre, sinon 0.0 (pénalité)."""
    if not (LONGUEUR_MIN <= len(reponse) <= LONGUEUR_MAX):
        return 0.0, "longueur hors limites"
    for ligne in reponse.splitlines():
        if re.match(r"^\s*(#|\*|-|\d+[.)])\s", ligne):
            return 0.0, "liste ou titre interdit"
    return 1.0, "ok"


def noter_cas(reponse, cas):
    """Note un cas et renvoie TOUTE la décomposition (score explicable)."""
    sens = score_semantique(reponse, cas["reponse_attendue"])
    mots, trouves, manquants = score_mots_cles(reponse, cas["mots_cles_obligatoires"])
    fmt, detail_fmt = score_format(reponse)
    total = 100 * (POIDS_SENS * sens + POIDS_MOTS_CLES * mots + POIDS_FORMAT * fmt)
    return {
        "score_semantique": round(sens, 4),
        "score_mots_cles": round(mots, 4),
        "mots_trouves": trouves,
        "mots_manquants": manquants,
        "score_format": fmt,
        "detail_format": detail_fmt,
        "score_cas": round(total, 2),
    }


if __name__ == "__main__":  # test manuel : python scoring.py
    cas = {
        "reponse_attendue": "Ouvrez le client VPN, saisissez votre identifiant et votre mot de passe, puis validez le code d'authentification.",
        "mots_cles_obligatoires": ["VPN", "mot de passe", "code"],
    }
    essais = {
        "complète": "Lancez le client VPN, entrez votre identifiant et votre mot de passe, puis saisissez le code reçu.",
        "sans le code": "Lancez le client VPN et saisissez votre identifiant et votre mot de passe.",
        "hors sujet": "Pour imprimer, vérifiez que l'imprimante est allumée et contient du papier.",
    }
    for nom, rep in essais.items():
        r = noter_cas(rep, cas)
        print(f"{nom:13} -> {r['score_cas']:5.1f}/100 | sens {r['score_semantique']:.2f} | "
              f"manquants {r['mots_manquants']} | format {r['detail_format']}")