## 🚀 Guide d'Installation et d'Exécution

1. Lancer l'infrastructure :
docker-compose up -d
2.
Préparer l'environnement Python
python -m venv env
source env/Scripts/activate
pip install -r requirements.txt

3.
⚙️ Ingestion des données
Si les bases de données sont vides, vous pouvez exécuter les scripts d'importation (le dataset doit être placé dans le dossier /data
python import_neo4j.py
python import_mongo.py

4. Lancer le Backend :
uvicorn api:app --reload

5. Lancer le Frontend :
streamlit run app.py


