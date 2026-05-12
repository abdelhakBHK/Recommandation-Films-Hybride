import streamlit as st
import requests
import pandas as pd

# ==========================================
# 1. CONFIGURATION ET CHARGEMENT DES DONNÉES
# ==========================================
st.set_page_config(page_title="Moteur de Recommandation", page_icon="🎬", layout="centered")

# Chargement du catalogue de films en mémoire cache (pour que ce soit instantané)
@st.cache_data 
def charger_catalogue():
    return pd.read_csv("data/movies.csv")

catalogue_df = charger_catalogue()
# Récupération de tous les titres et tri par ordre alphabétique
liste_titres = sorted(catalogue_df['title'].astype(str).tolist())

# Création des "Personas" pour la soutenance (UX)
profils_demo = {
    "👤 Profil 1 (Amateur de Toy Story & Jumanji)": 1,
    "👤 Profil 2 (Fan d'Aventure)": 2,
    "👤 Profil 3 (Amateur de Comédies)": 3,
    "👤 Profil 42 (Cinéphile éclectique)": 42
}

# ==========================================
# 2. EN-TÊTE DE L'APPLICATION
# ==========================================
st.title("🎬 Moteur de Recommandation Hybride")
st.markdown("**Bases de données : Neo4j (Graphes) & MongoDB (Documents)**")
st.divider()

# Création des 2 onglets de comparaison
onglet_1, onglet_2 = st.tabs(["⚙️ Hybride Classique (Sans NLP)", "🧠 Hybride Ultime (Avec NLP)"])

# ==========================================
# ONGLET 1 : HYBRIDE CLASSIQUE
# ==========================================
with onglet_1:
    st.info("Utilise Neo4j pour le filtrage collaboratif et MongoDB pour l'affichage.")
    
    # Remplacement du champ numérique par le menu déroulant des profils
    nom_profil_1 = st.selectbox("Sélectionnez l'utilisateur :", list(profils_demo.keys()), key="sel_u1")
    user_id_1 = profils_demo[nom_profil_1] # Traduction du texte en ID numérique
    
    if st.button("Lancer la recherche classique", key="btn1"):
        with st.spinner("Analyse du graphe Neo4j et des documents MongoDB..."):
            try:
                res = requests.get(f"http://127.0.0.1:8000/recommandations/classique/{user_id_1}").json()
                if "Top_10" in res:
                    st.success("Recommandations trouvées via le réseau social :")
                    for film in res["Top_10"]:
                        st.markdown(f"**🍿 {film['Titre']}**")
                        st.caption(f"Genres : {film['Genres']}")
                else:
                    st.error(res.get("erreur", "Erreur."))
            except:
                st.error("L'API FastAPI n'est pas lancée. Vérifiez votre terminal.")

# ==========================================
# ONGLET 2 : HYBRIDE ULTIME (NLP)
# ==========================================
with onglet_2:
    st.info("Utilise Neo4j pour trouver les candidats ET l'IA NLP (Similarité Cosinus) pour réordonner les meilleurs scénarios.")
    
    col1, col2 = st.columns(2)
    with col1:
        # Sélection du profil utilisateur
        nom_profil_2 = st.selectbox("Sélectionnez l'utilisateur :", list(profils_demo.keys()), key="sel_u2")
        user_id_2 = profils_demo[nom_profil_2]
        
    with col2:
        # L'AMÉLIORATION UX : Barre de recherche avec autocomplétion
        titre_choisi = st.selectbox("🔍 Recherchez un film de référence :", liste_titres)
        # Traduction du titre en Movie ID en lisant le DataFrame Pandas
        movie_id_2 = int(catalogue_df[catalogue_df['title'] == titre_choisi]['movieId'].values[0])
        
    if st.button("Lancer l'IA (Re-ranking NLP)", key="btn2"):
        with st.spinner("Calcul des distances sémantiques..."):
            try:
                # On envoie bien les numéros (user_id_2 et movie_id_2) à FastAPI
                res = requests.get(f"http://127.0.0.1:8000/recommandations/nlp/{user_id_2}/{movie_id_2}").json()
                if "Top_10" in res:
                    st.success("Candidats filtrés et triés par l'Intelligence Artificielle !")
                    for film in res["Top_10"]:
                        st.markdown(f"** {film['Titre']}**")
                        st.caption(f"Affinité Scénario : {film['Score_NLP']}% | Genres : {film['Genres']}")
                else:
                    st.error(res.get("erreur", "Erreur NLP."))
            except:
                st.error("L'API FastAPI n'est pas lancée. Vérifiez votre terminal.")