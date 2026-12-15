
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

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
    mot_cle = q.strip().lower()

    resultats = [
        livre for livre in livres
        if mot_cle in livre["titre"].lower()
        or mot_cle in livre["categorie"].lower()
    ]

    return {
        "total": len(resultats),
        "resultats": resultats
    }
