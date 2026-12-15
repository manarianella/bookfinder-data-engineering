import os
import httpx
from fastapi import HTTPException

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi import Query
from collections import Counter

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

    # MODE TEST : données fictives
    if MODE_TEST:
        livres_filtres = []

        for livre in livres:
            texte_valide = (
                mot_cle.lower() in livre["titre"].lower()
                or mot_cle.lower() in livre["categorie"].lower()
            )

            prix_valide = (
                prix_max is None
                or livre["prix"] <= prix_max
            )

            note_valide = livre["note"] >= note_min

            if texte_valide and prix_valide and note_valide:
                livres_filtres.append(livre)

        # Compteurs par catégorie
        compteurs = Counter(
            livre["categorie"]
            for livre in livres_filtres
        )

        # Filtrer par catégorie
        resultats = [
            livre for livre in livres_filtres
            if not categorie or livre["categorie"] == categorie
        ]

        return {
            "total": len(resultats),
            "resultats": resultats,
            "categories": dict(compteurs)
        }

    # MODE RÉEL : Elasticsearch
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

    # Filtres numériques
    filtres = []

    if prix_max is not None:
        filtres.append({
            "range": {"prix": {"lte": prix_max}}
        })

    if note_min > 0:
        filtres.append({
            "range": {"note": {"gte": note_min}}
        })

    # Requête Elasticsearch
    requete = {
        "bool": {
            "must": [recherche_texte],
            "filter": filtres
        }
    }

    # Agrégations par catégorie
    corps_requete = {
        "query": requete,
        "size": 1000,
        "track_total_hits": True,
        "aggs": {
            "categories": {
                "terms": {
                    "field": "categorie.keyword",
                    "size": 100
                }
            }
        }
    }

    # Filtrer les résultats sans modifier les compteurs
    if categorie:
        corps_requete["post_filter"] = {
            "term": {"categorie.keyword": categorie}
        }

    try:
        reponse = httpx.post(
            f"{ELASTICSEARCH_URL}/{ELASTICSEARCH_INDEX}/_search",
            json=corps_requete,
            timeout=10.0
        )

        reponse.raise_for_status()
        donnees = reponse.json()

        resultats = [
            document["_source"]
            for document in donnees["hits"]["hits"]
        ]

        compteurs = {
            element["key"]: element["doc_count"]
            for element in donnees["aggregations"]["categories"]["buckets"]
        }

        return {
            "total": donnees["hits"]["total"]["value"],
            "resultats": resultats,
            "categories": compteurs
        }

    except httpx.HTTPError as erreur:
        raise HTTPException(
            status_code=503,
            detail="Elasticsearch est indisponible."
        ) from erreur


