import pandas as pd
from sentence_transformers import SentenceTransformer
from neo4j import GraphDatabase

# 1. Connexion à Neo4j
URI = "neo4j://localhost:7687"
AUTH = ("neo4j", "BhkProjet2026") # Vérifie bien ton mot de passe !
driver = GraphDatabase.driver(URI, auth=AUTH)

print("🧠 Chargement du modèle NLP (Local)...")
model = SentenceTransformer('all-MiniLM-L6-v2')

print("📂 Lecture des fichiers CSV de MovieLens...")
movies_df = pd.read_csv("data/movies.csv")
tags_df = pd.read_csv("data/tags.csv")

# Regrouper les tags par film
tags_group = tags_df.groupby('movieId')['tag'].apply(lambda x: ' '.join(str(v) for v in x)).reset_index()

def save_vector_to_neo4j(movie_id, embedding):
    query = """
    MATCH (m:Movie {movieId: $movie_id})
    SET m.embedding = $embedding
    """
    with driver.session() as session:
        # CORRECTION ICI : On utilise int(movie_id) au lieu de str(movie_id)
        session.run(query, movie_id=int(movie_id), embedding=embedding)

print("🚀 Vectorisation et envoi vers Neo4j en cours...")
# On prend les 100 premiers films pour que ça aille vite pour ton test
films_a_traiter = movies_df
for index, row in films_a_traiter.iterrows():
    movie_id = int(row['movieId'])
    titre = row['title']
    genres = str(row['genres']).replace('|', ' ')
    
    tags_row = tags_group[tags_group['movieId'] == movie_id]
    tags = tags_row.iloc[0]['tag'] if not tags_row.empty else ""
    
    # Création du texte sémantique
    texte = f"Titre: {titre}. Genres: {genres}. Mots-clés: {tags}"
    
    # Transformation en vecteur
    embedding = model.encode(texte).tolist()
    
    # Sauvegarde DANS Neo4j
    save_vector_to_neo4j(movie_id, embedding)
    print(f"✅ Film {movie_id} vectorisé dans Neo4j !")

print("🎉 Terminé ! Les vecteurs sont dans le graphe.")