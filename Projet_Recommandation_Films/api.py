from fastapi import FastAPI
from neo4j import GraphDatabase
from pymongo import MongoClient
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np

app = FastAPI(title="Moteur de Recommandation Hybride")

# --- Connexions ---
neo4j_driver = GraphDatabase.driver("neo4j://localhost:7687", auth=("neo4j", "BhkProjet2026"))
mongo_collection = MongoClient("mongodb://localhost:27017/")["reco_films"]["movies"]

@app.get("/")
def home():
    return {"Message": "API en ligne"}

# ==========================================
# ROUTE 1 : HYBRIDE CLASSIQUE (Onglet 1)
# ==========================================
@app.get("/recommandations/classique/{user_id}")
def recommandation_classique(user_id: int):
    # 1. Neo4j : Trouver les films recommandés par filtrage collaboratif
    cypher_query = """
    MATCH (u:User {userId: $user_id})-[r1:RATED]->(film_connu:Movie) WHERE r1.rating >= 4.0
    MATCH (film_connu)<-[r2:RATED]-(voisin:User) WHERE r2.rating >= 4.0
    MATCH (voisin)-[r3:RATED]->(reco:Movie) WHERE r3.rating >= 4.0 AND NOT (u)-[:RATED]->(reco)
    RETURN reco.movieId AS movieId, COUNT(voisin) AS score
    ORDER BY score DESC LIMIT 10
    """
    liste_ids = []
    with neo4j_driver.session() as session:
        for record in session.run(cypher_query, user_id=user_id):
            liste_ids.append(record["movieId"])
            
    if not liste_ids: return {"erreur": "Pas assez de données pour cet utilisateur."}

    # 2. MongoDB : Récupérer les détails
    films_mongodb = list(mongo_collection.find({"movieId": {"$in": liste_ids}}))
    resultats = [{"Titre": f["title"], "Genres": f["genres"]} for f in films_mongodb if f["movieId"] in liste_ids]
    
    return {"Top_10": resultats}

# ==========================================
# ROUTE 2 : HYBRIDE ULTIME AVEC NLP (Onglet 2)
# ==========================================
@app.get("/recommandations/nlp/{user_id}/{movie_id}")
def recommandation_nlp(user_id: int, movie_id: int):
    with neo4j_driver.session() as session:
        # 1. Vérifier si le film demandé a bien été lu par l'IA (On enlève le str())
        cible_record = session.run("MATCH (m:Movie {movieId: $id}) RETURN m.embedding AS emb", id=movie_id).single()
        if not cible_record or not cible_record["emb"]:
            return {"erreur": f"Le film cible ({movie_id}) n'a pas encore été vectorisé par votre script NLP."}
        
        v_cible = np.array(cible_record["emb"]).reshape(1, -1)

        # 2. PLAN A : Le vrai Hybride (Collaboratif + NLP)
        cypher_hybride = """
        MATCH (u:User {userId: $user_id})-[r1:RATED]->(film_connu:Movie) WHERE r1.rating >= 4.0
        MATCH (film_connu)<-[r2:RATED]-(voisin:User) WHERE r2.rating >= 4.0
        MATCH (voisin)-[r3:RATED]->(candidat:Movie) 
        WHERE r3.rating >= 4.0 AND NOT (u)-[:RATED]->(candidat) 
          AND candidat.embedding IS NOT NULL AND candidat.movieId <> $movie_id
        RETURN DISTINCT candidat.movieId AS movieId, candidat.embedding AS v_candidat
        LIMIT 50
        """
        # On enlève le str() ici aussi
        resultats = session.run(cypher_hybride, user_id=user_id, movie_id=movie_id)
        candidats = [{"movieId": r["movieId"], "v_candidat": r["v_candidat"]} for r in resultats]

        # 3. PLAN B (Fallback)
        if len(candidats) == 0:
            cypher_fallback = """
            MATCH (candidat:Movie)
            WHERE candidat.embedding IS NOT NULL AND candidat.movieId <> $movie_id
            RETURN candidat.movieId AS movieId, candidat.embedding AS v_candidat
            LIMIT 50
            """
            # On enlève le str() ici aussi
            resultats = session.run(cypher_fallback, movie_id=movie_id)
            candidats = [{"movieId": r["movieId"], "v_candidat": r["v_candidat"]} for r in resultats]

    if not candidats:
        return {"erreur": "Aucun vecteur trouvé dans Neo4j. Attendez la fin du script import_nlp_local.py !"}

    # 4. Calcul de la Similarité Cosinus
    resultats_nlp = []
    for c in candidats:
        v_candidat = np.array(c["v_candidat"]).reshape(1, -1)
        score = cosine_similarity(v_cible, v_candidat)[0][0]
        resultats_nlp.append({"movieId": c["movieId"], "score": score})

    # Trier et garder les 10 meilleurs
    top_10 = sorted(resultats_nlp, key=lambda x: x["score"], reverse=True)[:10]
    top_10_ids = [c["movieId"] for c in top_10]

    # 5. MongoDB : Récupérer les vrais titres
    films_mongodb = list(mongo_collection.find({"movieId": {"$in": top_10_ids}}))
    
    resultats_finaux = []
    for candidat in top_10:
        details = next((f for f in films_mongodb if f["movieId"] == candidat["movieId"]), None)
        if details:
            resultats_finaux.append({
                "Titre": details["title"], 
                "Genres": details["genres"], 
                "Score_NLP": round(float(candidat["score"]) * 100, 2)
            })

    return {"Top_10": resultats_finaux}