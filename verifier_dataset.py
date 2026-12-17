"""
Contrôle qualité du Golden Dataset (livrable L2, exigence EF-01).

Usage :  python verifier_dataset.py [chemin_du_fichier.json]
Code de retour : 0 = dataset valide, 1 = erreur(s) détectée(s).
"""
import json
import sys
from collections import Counter
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

MIN_CAS = 35
ECART_MAX = 2  # écart toléré entre la plus grande et la plus petite catégorie


# ---------- Partie A : le gabarit d'une fiche (règles 1, 4, 5, 6, 7) ----------
class Cas(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    id_cas: str = Field(pattern=r"^\d{3}$")
    categorie: Literal["Réseau", "Mots de passe", "Logiciels", "Matériel"]
    type_cas: Literal["nominal", "limite", "piege"]
    criticite: Literal["critique", "normale"]
    question_entree: str = Field(min_length=1)
    reponse_attendue: str = Field(min_length=1)
    mots_cles_obligatoires: list[str] = Field(min_length=2, max_length=4)

    @field_validator("mots_cles_obligatoires")
    @classmethod
    def mots_cles_non_vides(cls, liste):
        for mot in liste:
            if not mot.strip():
                raise ValueError("un mot-clé est vide")
        return liste


def charger(chemin):
    with open(chemin, encoding="utf-8") as f:
        return json.load(f)


def verifier_fiches(donnees):
    erreurs = []
    for position, fiche in enumerate(donnees, start=1):
        if not isinstance(fiche, dict):
            erreurs.append(f"Fiche n°{position} : ce n'est pas une fiche valide.")
            continue
        try:
            Cas(**fiche)
        except ValidationError as e:
            for err in e.errors():
                champ = err["loc"][0] if err["loc"] else "?"
                erreurs.append(
                    f"Cas {fiche.get('id_cas', '?')} : "
                    f"champ '{champ}' invalide ({err['msg']})"
                )
    return erreurs


# ---------- Partie B : règles sur l'ensemble du fichier (règles 2, 3, 8, 9) ----------
def verifier_ensemble(donnees):
    erreurs = []
    fiches = [f for f in donnees if isinstance(f, dict)]

    if len(donnees) < MIN_CAS:
        erreurs.append(f"{len(donnees)} cas trouvés, il en faut au moins {MIN_CAS}.")

    for id_cas, n in Counter(f.get("id_cas") for f in fiches).items():
        if n > 1:
            erreurs.append(f"id_cas '{id_cas}' utilisé {n} fois.")

    questions = Counter(str(f.get("question_entree", "")).strip().lower() for f in fiches)
    for q, n in questions.items():
        if q and n > 1:
            erreurs.append(f"Question en double ({n} fois) : '{q}'")

    categories = Counter(f.get("categorie") for f in fiches)
    if len(categories) < 3:
        erreurs.append("Il faut au moins 3 catégories.")
    elif max(categories.values()) - min(categories.values()) > ECART_MAX:
        erreurs.append(f"Catégories déséquilibrées : {dict(categories)}")

    return erreurs


# ---------- Chef d'orchestre ----------
def main():
    chemin = sys.argv[1] if len(sys.argv) > 1 else "golden_dataset.json"

    try:
        donnees = charger(chemin)
    except (FileNotFoundError, json.JSONDecodeError) as e:
        print(f"ERREUR : impossible de lire {chemin} ({e})")
        sys.exit(1)

    if not isinstance(donnees, list):
        print("ERREUR : le fichier doit contenir une liste de fiches.")
        sys.exit(1)

    erreurs = verifier_fiches(donnees) + verifier_ensemble(donnees)

    if erreurs:
        print(f"{len(erreurs)} erreur(s) trouvée(s) :")
        for e in erreurs:
            print(" -", e)
        sys.exit(1)

    print(f"OK : {len(donnees)} cas valides.")
    sys.exit(0)


if __name__ == "__main__":
    main()
