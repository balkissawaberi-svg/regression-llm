"""Tableau de bord Streamlit : historique, détail par catégorie, inspecteur de cas."""
import pandas as pd
import requests
import streamlit as st

from config import API_URL

st.set_page_config(page_title="Détection de régression LLM", layout="wide")
st.title("Détection de régression qualité LLM")


def appeler(chemin, **params):
    reponse = requests.get(f"{API_URL}{chemin}", params=params, timeout=10)
    reponse.raise_for_status()
    return reponse.json()


try:
    campagnes = appeler("/campagnes")
except requests.RequestException:
    st.error("L'API ne répond pas. Lancez-la avec : uvicorn api:app --port 8000")
    st.stop()

if not campagnes:
    st.info("Aucune campagne pour l'instant. Lancez : python cli.py run configs/nominal.json --baseline")
    st.stop()

df = pd.DataFrame(campagnes)
etiquettes = {c["id"]: f"n°{c['id']} - {c['nom_version']} ({c['verdict']})" for c in campagnes}
base = next((c for c in campagnes if c["est_baseline"]), None)

onglet1, onglet2, onglet3 = st.tabs(["Historique", "Par catégorie", "Inspecteur de cas"])

# ---------- 1. Historique ----------
with onglet1:
    st.subheader("Historique des campagnes")
    st.dataframe(
        df[["id", "date_run", "nom_version", "modele", "score_global", "verdict", "ecart_vs_baseline"]],
        hide_index=True, width="stretch",
    )
    st.subheader("Évolution du score global")
    st.line_chart(df.set_index("id")["score_global"])

# ---------- 2. Par catégorie ----------
with onglet2:
    st.subheader("Score moyen par catégorie")
    choix = st.selectbox("Campagne à analyser", df["id"], index=len(df) - 1,
                         format_func=etiquettes.get, key="cat_cand")
    tableau = pd.DataFrame(appeler(f"/campagnes/{choix}/categories")).set_index("categorie")
    colonnes = {"Candidate": tableau["score_moyen"]}
    if base:
        ref = pd.DataFrame(appeler(f"/campagnes/{base['id']}/categories")).set_index("categorie")
        colonnes["Baseline"] = ref["score_moyen"]
    st.bar_chart(pd.DataFrame(colonnes))
    st.dataframe(pd.DataFrame(colonnes), width="stretch")

# ---------- 3. Inspecteur de cas ----------
with onglet3:
    if not base:
        st.warning("Aucune Baseline définie : impossible de comparer.")
        st.stop()
    candidates = [c for c in campagnes if not c["est_baseline"]]
    if not candidates:
        st.info("Lancez une campagne candidate pour comparer avec la Baseline.")
        st.stop()
    choix = st.selectbox("Campagne candidate", [c["id"] for c in candidates],
                         index=len(candidates) - 1, format_func=etiquettes.get, key="insp_cand")
    donnees = appeler("/comparaison", candidat=choix)
    cas = donnees["cas"]
    en_regression = [c for c in cas if c["en_regression"]]
    st.metric("Cas en régression", f"{len(en_regression)} / {len(cas)}")

    seulement = st.checkbox("Afficher seulement les cas en régression", value=True)
    liste = en_regression if seulement else cas
    if not liste:
        st.success("Aucun cas à afficher.")
        st.stop()
    cle = st.selectbox("Cas", [c["id_cas"] for c in liste],
                       format_func=lambda i: next(f"{c['id_cas']} - {c['question']}" for c in liste if c["id_cas"] == i))
    c = next(x for x in liste if x["id_cas"] == cle)

    st.markdown(f"**Question :** {c['question']}  \n"
                f"**Catégorie :** {c['categorie']} | **Criticité :** {c['criticite']}")
    colonne_a, colonne_b, colonne_c = st.columns(3)
    colonne_a.markdown("**Réponse attendue**"); colonne_a.info(c["attendue"])
    colonne_b.markdown(f"**Ancienne réponse** ({c['score_ancien']}/100)"); colonne_b.info(c["ancienne"])
    colonne_c.markdown(f"**Nouvelle réponse** ({c['score_nouveau']}/100)"); colonne_c.warning(c["nouvelle"])

    st.markdown("#### Pourquoi cette note ? (décomposition du score)")
    d1, d2, d3 = st.columns(3)
    d1.metric("Sens (0 à 1)", c["sens"])
    d2.markdown("**Mots-clés**")
    d2.write("Trouvés : " + (", ".join(c["mots_trouves"]) or "aucun"))
    d2.write("Manquants : " + (", ".join(c["mots_manquants"]) or "aucun"))
    d3.metric("Format", "OK" if c["format"] == 1 else "Pénalité")
    d3.caption(c["detail_format"])