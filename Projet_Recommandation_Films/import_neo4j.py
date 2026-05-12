import pandas as pd
from neo4j import GraphDatabase
print("Tentative de connexion à Neo4j...")
URI = "neo4j://localhost:7687"
AUTH = ("neo4j", "BhkProjet2026") 
driver = GraphDatabase.driver(URI, auth=AUTH)


print("Lecture du fichier ratings.csv...")
df_ratings = pd.read_csv("data/ratings.csv")
ratings_data = df_ratings.to_dict('records')
cypher_query = """
UNWIND $ratings AS row
MERGE (u:User {userId: toInteger(row.userId)})
MERGE (m:Movie {movieId: toInteger(row.movieId)})
MERGE (u)-[r:RATED {rating: toFloat(row.rating)}]->(m)
"""
taille_du_lot = 10000 
total_donnees = len(ratings_data)
print(f"Création du graphe avec {total_donnees} relations...")
print("Début de l'insertion par lots pour ne pas saturer la mémoire :")

with driver.session() as session:
    for i in range(0, total_donnees, taille_du_lot):
        # On découpe notre part de gâteaux&
        lot = ratings_data[i : i + taille_du_lot]
        
        session.run(cypher_query, ratings=lot)
        
        donnees_inserees = min(i + taille_du_lot, total_donnees)
        print(f"✅ Avancement : {donnees_inserees} / {total_donnees} relations créées...")

print("🎉 Graphe Neo4j créé avec un succès total !")
driver.close()