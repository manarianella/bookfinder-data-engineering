import os
import httpx
from fastapi import HTTPException

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Configuration Elasticsearch
ELASTICSEARCH_URL = os.getenv(
    "ELASTICSEARCH_URL",
    "http://localhost:9200"
)

ELASTICSEARCH_INDEX = os.getenv(
    "ELASTICSEARCH_INDEX",
    "books"
)

MODE_TEST = os.getenv("MODE_TEST", "true").lower() == "true"

# Création de notre API
app = FastAPI(
    title="BookFinder API",
    description="Moteur de recherche de livres",
    version="1.0.0"
)

# Autoriser notre interface à communiquer avec l'API
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:8000",
        "http://127.0.0.1:8000"
    ],
    allow_methods=["GET"],
    allow_headers=["*"]
)

# Données provisoires pour tester l'API
livres = [
    {
        "titre": "La forêt mystérieuse",
        "categorie": "Fantastique",
        "prix": 18.50,
        "note": 5
    },
    {
        "titre": "Voyage sur Mars",
        "categorie": "Science-fiction",
        "prix": 32.00,
        "note": 4
    },
    {
        "titre": "Un amour à Paris",
        "categorie": "Romance",
        "prix": 12.90,
        "note": 3
    },
    {
        "titre": "Le dernier royaume",
        "categorie": "Fantastique",
        "prix": 24.90,
        "note": 4
    },
    {
        "titre": "Le secret du manoir",
        "categorie": "Policier",
        "prix": 15.50,
        "note": 5
    },
    {
        "titre": "Au-delà des étoiles",
        "categorie": "Science-fiction",
        "prix": 29.90,
        "note": 5
    }
]


# Vérifier que l'API fonctionne
@app.get("/")
def accueil():
    return {"message": "Bienvenue sur l'API BookFinder"}


# Route de recherche des livres

@app.get("/search")
def rechercher(q: str = ""):
    mot_cle = q.strip()

    # Mode test : données fictives
    if MODE_TEST:
        resultats = [
            livre for livre in livres
            if mot_cle.lower() in livre["titre"].lower()
            or mot_cle.lower() in livre["categorie"].lower()
        ]

        return {
            "total": len(resultats),
            "resultats": resultats
        }

    # Mode réel : recherche Elasticsearch
    if mot_cle:
        requete = {
            "multi_match": {
                "query": mot_cle,
                "fields": [
                    "titre^3",
                    "description",
                    "categorie"
                ]
            }
        }
    else:
        requete = {"match_all": {}}

    try:
        reponse = httpx.post(
            f"{ELASTICSEARCH_URL}/{ELASTICSEARCH_INDEX}/_search",
            json={
                "query": requete,
                "size": 1000,
                "track_total_hits": True
            },
            timeout=10.0
        )

        reponse.raise_for_status()
        donnees = reponse.json()

        resultats = [
            document["_source"]
            for document in donnees["hits"]["hits"]
        ]

        return {
            "total": donnees["hits"]["total"]["value"],
            "resultats": resultats
        }

    except httpx.HTTPError as erreur:
        raise HTTPException(
            status_code=503,
            detail="Elasticsearch est indisponible."
        ) from erreur
