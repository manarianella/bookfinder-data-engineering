
import os
import json
import hashlib
import re
import html

from collections import Counter
from difflib import SequenceMatcher

import httpx
import redis

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware


# ==========================================
# Configuration Elasticsearch
# ==========================================

ELASTICSEARCH_URL = os.getenv(
    "ELASTICSEARCH_URL",
    "http://localhost:9200"
)

ELASTICSEARCH_INDEX = os.getenv(
    "ELASTICSEARCH_INDEX",
    "books"
)

MODE_TEST = os.getenv("MODE_TEST", "true").lower() == "true"


# ==========================================
# Configuration Redis
# ==========================================

REDIS_URL = os.getenv(
    "REDIS_URL",
    "redis://localhost:6379/0"
)

# Conservation du cache pendant 5 minutes
CACHE_TTL = 300

cache = redis.Redis.from_url(
    REDIS_URL,
    decode_responses=True,
    socket_connect_timeout=1,
    socket_timeout=1
)


# ==========================================
# Création de notre API
# ==========================================

app = FastAPI(
    title="BookFinder API",
    description="Moteur de recherche de livres",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:8000",
        "http://127.0.0.1:8000"
    ],
    allow_methods=["GET"],
    allow_headers=["*"]
)


# ==========================================
# Données fictives pour le mode test
# ==========================================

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


# ==========================================
# Tolérance aux fautes en mode test
# ==========================================

def correspondance_texte(recherche, texte):

    recherche = recherche.lower().strip()
    texte = texte.lower()

    if recherche in texte:
        return True

    if len(recherche) < 3:
        return False

    for mot in texte.split():

        similarite = SequenceMatcher(
            None, recherche, mot
        ).ratio()

        if similarite >= 0.75:
            return True

    return False


# ==========================================
# Surlignage en mode test
# ==========================================

def surligner_texte(texte, mot_cle):

    if not mot_cle:
        return html.escape(texte)

    morceaux = re.split(
        f"({re.escape(mot_cle)})",
        texte,
        flags=re.IGNORECASE
    )

    return "".join(
        f"<mark>{html.escape(morceau)}</mark>"
        if i % 2 == 1
        else html.escape(morceau)
        for i, morceau in enumerate(morceaux)
    )


# ==========================================
# Route d'accueil
# ==========================================

@app.get("/")
def accueil():
    return {
        "message": "Bienvenue sur l'API BookFinder"
    }


# ==========================================
# Route de recherche
# ==========================================

@app.get("/search")
def rechercher(
    q: str = "",
    categorie: str = "",
    prix_max: float | None = Query(default=None, ge=0),
    note_min: int = Query(default=0, ge=0, le=5)
):

    mot_cle = q.strip()

    # Créer une clé unique pour chaque recherche
    parametres = {
        "q": mot_cle,
        "categorie": categorie,
        "prix_max": prix_max,
        "note_min": note_min,
        "mode_test": MODE_TEST,
        "index": ELASTICSEARCH_INDEX
    }

    empreinte = hashlib.sha256(
        json.dumps(parametres, sort_keys=True).encode()
    ).hexdigest()

    cle_cache = f"bookfinder:search:v3:{empreinte}"

    # Vérifier si la recherche existe dans Redis
    try:
        resultat_cache = cache.get(cle_cache)

        if resultat_cache is not None:
            print("CACHE HIT", cle_cache, flush=True)
            return json.loads(resultat_cache)

        print("CACHE MISS", cle_cache, flush=True)

    except redis.RedisError:
        print("Redis indisponible", flush=True)

    # ======================================
    # MODE TEST : données fictives
    # ======================================

    if MODE_TEST:

        livres_filtres = []

        for livre in livres:

            texte_valide = (
                correspondance_texte(
                    mot_cle, livre["titre"]
                )
                or correspondance_texte(
                    mot_cle, livre["categorie"]
                )
            )

            prix_valide = (
                prix_max is None
                or livre["prix"] <= prix_max
            )

            note_valide = (
                livre["note"] >= note_min
            )

            if texte_valide and prix_valide and note_valide:
                livres_filtres.append(livre)

        # Compter les livres par catégorie
        compteurs = Counter(
            livre["categorie"]
            for livre in livres_filtres
        )

        # Appliquer le filtre de catégorie
        # et ajouter le surlignage
        resultats = [
            {
                **livre,
                "highlight": {
                    "titre": [
                        surligner_texte(
                            livre["titre"],
                            mot_cle
                        )
                    ]
                }
            }
            for livre in livres_filtres
            if not categorie or livre["categorie"] == categorie
        ]

        resultat = {
            "total": len(resultats),
            "resultats": resultats,
            "categories": dict(compteurs)
        }

    # ======================================
    # MODE RÉEL : Elasticsearch
    # ======================================

    else:

        # Recherche plein texte avec tolérance
        # aux fautes de frappe
        if mot_cle:

            recherche_texte = {
                "multi_match": {
                    "query": mot_cle,
                    "fields": [
                        "titre^3",
                        "description",
                        "categorie"
                    ],
                    "fuzziness": "AUTO"
                }
            }

        else:
            recherche_texte = {
                "match_all": {}
            }

        # Construction des filtres numériques
        filtres = []

        if prix_max is not None:
            filtres.append({
                "range": {
                    "prix": {
                        "lte": prix_max
                    }
                }
            })

        if note_min > 0:
            filtres.append({
                "range": {
                    "note": {
                        "gte": note_min
                    }
                }
            })

        # Construction de la requête Elasticsearch
        corps_requete = {
            "query": {
                "bool": {
                    "must": [recherche_texte],
                    "filter": filtres
                }
            },

            "size": 1000,

            "track_total_hits": True,

            # Surlignage des mots recherchés
            "highlight": {
                "pre_tags": ["<mark>"],
                "post_tags": ["</mark>"],
                "encoder": "html",
                "fields": {
                    "titre": {
                        "number_of_fragments": 0
                    },
                    "description": {}
                }
            },

            # Compteurs par catégorie
            "aggs": {
                "categories": {
                    "terms": {
                        "field": "categorie.keyword",
                        "size": 100
                    }
                }
            }
        }

        # Filtrer par catégorie sans modifier
        # les compteurs des autres catégories
        if categorie:
            corps_requete["post_filter"] = {
                "term": {
                    "categorie.keyword": categorie
                }
            }

        # Envoyer la requête à Elasticsearch
        try:

            reponse = httpx.post(
                f"{ELASTICSEARCH_URL}/{ELASTICSEARCH_INDEX}/_search",
                json=corps_requete,
                timeout=10.0
            )

            reponse.raise_for_status()

            donnees = reponse.json()

            # Récupérer les livres et leur surlignage
            resultats = [
                {
                    **document["_source"],
                    "highlight": document.get(
                        "highlight", {}
                    )
                }
                for document in donnees["hits"]["hits"]
            ]

            # Récupérer les compteurs par catégorie
            compteurs = {
                element["key"]: element["doc_count"]
                for element in
                donnees["aggregations"]["categories"]["buckets"]
            }

            resultat = {
                "total": donnees["hits"]["total"]["value"],
                "resultats": resultats,
                "categories": compteurs
            }

        except httpx.HTTPError as erreur:

            raise HTTPException(
                status_code=503,
                detail="Elasticsearch est indisponible."
            ) from erreur

    # ======================================
    # Enregistrement dans le cache Redis
    # ======================================

    try:

        cache.setex(
            cle_cache,
            CACHE_TTL,
            json.dumps(resultat)
        )

        print("CACHE STORE", cle_cache, flush=True)

    except redis.RedisError:

        print(
            "Impossible de sauvegarder le cache",
            flush=True
        )

    return resultat


# ==========================================
# Route d'autocomplétion
# ==========================================

@app.get("/suggest")
def suggerer(q: str = ""):

    mot_cle = q.strip()

    # Attendre au moins deux caractères
    if len(mot_cle) < 2:
        return {"suggestions": []}

    # MODE TEST : données fictives
    if MODE_TEST:

        suggestions = [
            livre["titre"]
            for livre in livres
            if mot_cle.lower() in livre["titre"].lower()
        ]

        return {
            "suggestions": suggestions[:5]
        }

    # MODE RÉEL : Elasticsearch
    corps_requete = {
        "size": 5,
        "_source": ["titre"],
        "query": {
            "match_phrase_prefix": {
                "titre": {
                    "query": mot_cle
                }
            }
        }
    }

    try:

        reponse = httpx.post(
            f"{ELASTICSEARCH_URL}/{ELASTICSEARCH_INDEX}/_search",
            json=corps_requete,
            timeout=10.0
        )

        reponse.raise_for_status()

        donnees = reponse.json()

        suggestions = [
            document["_source"]["titre"]
            for document in donnees["hits"]["hits"]
        ]

        return {
            "suggestions": suggestions
        }

    except httpx.HTTPError as erreur:

        raise HTTPException(
            status_code=503,
            detail="Elasticsearch est indisponible."
        ) from erreur


# ==========================================
# Route des livres similaires
# ==========================================

@app.get("/similar")
def livres_similaires(titre: str):

    titre = titre.strip()

    if not titre:
        return {"resultats": []}

    # MODE TEST : données fictives
    if MODE_TEST:

        livre_reference = next(
            (
                livre for livre in livres
                if livre["titre"].lower() == titre.lower()
            ),
            None
        )

        if livre_reference is None:
            return {"resultats": []}

        resultats = [
            livre
            for livre in livres
            if livre["categorie"] == livre_reference["categorie"]
            and livre["titre"] != livre_reference["titre"]
        ]

        return {"resultats": resultats[:5]}

    # MODE RÉEL : Elasticsearch
    try:

        # Retrouver le livre de référence
        reponse = httpx.post(
            f"{ELASTICSEARCH_URL}/{ELASTICSEARCH_INDEX}/_search",
            json={
                "size": 1,
                "query": {
                    "match_phrase": {
                        "titre": titre
                    }
                }
            },
            timeout=10.0
        )

        reponse.raise_for_status()

        documents = reponse.json()["hits"]["hits"]

        if not documents:
            return {"resultats": []}

        livre_reference = documents[0]

        # Rechercher les livres similaires
        corps_requete = {
            "size": 5,
            "query": {
                "bool": {
                    "must": [
                        {
                            "more_like_this": {
                                "fields": [
                                    "titre",
                                    "description",
                                    "categorie"
                                ],
                                "like": [
                                    {
                                        "_index": ELASTICSEARCH_INDEX,
                                        "_id": livre_reference["_id"]
                                    }
                                ],
                                "min_term_freq": 1,
                                "min_doc_freq": 1,
                                "max_query_terms": 25
                            }
                        }
                    ],
                    "must_not": [
                        {
                            "ids": {
                                "values": [
                                    livre_reference["_id"]
                                ]
                            }
                        }
                    ]
                }
            }
        }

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

        return {"resultats": resultats}

    except httpx.HTTPError as erreur:

        raise HTTPException(
            status_code=503,
            detail="Elasticsearch est indisponible."
        ) from erreur
