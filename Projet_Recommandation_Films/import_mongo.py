import pandas as pd
from pymongo import MongoClient


print("Tentative de connexion à MongoDB...")
client = MongoClient("mongodb://localhost:27017/")

db = client["reco_films"]

collection = db["movies"]

collection.drop() 
print("Lecture du fichier CSV...")
df_movies = pd.read_csv("data/movies.csv")


df_movies['genres'] = df_movies['genres'].apply(lambda x: x.split('|'))

movies_data = df_movies.to_dict(orient="records")

print(f"Injection de {len(movies_data)} films dans MongoDB en cours...")

collection.insert_many(movies_data)

print("✅ Importation dans MongoDB terminée avec un succès total !")