import os
import httpx
from fastapi import HTTPException

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi import Query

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
def rechercher(
    q: str = "",
    categorie: str = "",
    prix_max: float | None = Query(default=None, ge=0),
    note_min: int = Query(default=0, ge=0, le=5)
):
    mot_cle = q.strip()

    # Mode test : données fictives
    if MODE_TEST:
        resultats = []

        for livre in livres:
            texte_valide = (
                mot_cle.lower() in livre["titre"].lower()
                or mot_cle.lower() in livre["categorie"].lower()
            )

            categorie_valide = (
                not categorie
                or livre["categorie"] == categorie
            )

            prix_valide = (
                prix_max is None
                or livre["prix"] <= prix_max
            )

            note_valide = livre["note"] >= note_min

            if (
                texte_valide
                and categorie_valide
                and prix_valide
                and note_valide
            ):
                resultats.append(livre)

        return {
            "total": len(resultats),
            "resultats": resultats
        }

    # Recherche Elasticsearch
    if mot_cle:
        recherche_texte = {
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
        recherche_texte = {"match_all": {}}

    # Construction des filtres Elasticsearch
    filtres = []

    if categorie:
        filtres.append({
            "term": {"categorie.keyword": categorie}
        })

    if prix_max is not None:
        filtres.append({
            "range": {"prix": {"lte": prix_max}}
        })

    if note_min > 0:
        filtres.append({
            "range": {"note": {"gte": note_min}}
        })

    requete = {
        "bool": {
            "must": [recherche_texte],
            "filter": filtres
        }
    }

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
