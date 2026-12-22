"""
Copie les livres nettoyés de MongoDB vers Elasticsearch.

    uv run python scraper/indexation.py                 -> met à jour l'index
    uv run python scraper/indexation.py --reconstruire  -> supprime l'index et le recrée depuis Mongo
"""
import argparse
import os

from elasticsearch import Elasticsearch, helpers
from pymongo import MongoClient

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
MONGO_DB = os.getenv("MONGO_DB", "bookfinder")
ES_URL = os.getenv("ELASTICSEARCH_URL", "http://localhost:9200")
INDEX = os.getenv("ELASTICSEARCH_INDEX", "books")

# Mapping EXPLICITE : chaque champ a un type choisi (pas de mapping dynamique)
MAPPING = {
    "settings": {
        "number_of_shards": 1,
        "number_of_replicas": 0,
    },
    "mappings": {
        # "strict" : un champ inconnu fait échouer l'indexation au lieu d'être deviné
        "dynamic": "strict",
        "properties": {
            "upc": {"type": "keyword"},
            "titre": {"type": "text", "analyzer": "english"},
            "description": {"type": "text", "analyzer": "english"},
            "categorie": {
                "type": "text",
                "fields": {"keyword": {"type": "keyword"}},
            },
            "prix": {"type": "float"},
            "note": {"type": "integer"},
            "stock": {"type": "integer"},
            "en_stock": {"type": "boolean"},
            "image": {"type": "keyword", "index": False},
            "url": {"type": "keyword", "index": False},
            "date_collecte": {"type": "date"},
            "premiere_collecte": {"type": "date"},
        },
    },
}


def preparer_index(es, reconstruire):
    if reconstruire and es.indices.exists(index=INDEX):
        es.indices.delete(index=INDEX)
        print(f"Index '{INDEX}' supprimé")
    if not es.indices.exists(index=INDEX):
        es.indices.create(index=INDEX, **MAPPING)
        print(f"Index '{INDEX}' créé avec le mapping explicite")


def documents(livres):
    # _id = UPC : réindexer un livre l'écrase au lieu de le dupliquer
    for livre in livres.find({}, {"_id": 0}):
        yield {"_index": INDEX, "_id": livre["upc"], "_source": livre}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--reconstruire", action="store_true",
                        help="supprime l'index et le reconstruit entièrement depuis Mongo")
    args = parser.parse_args()

    mongo = MongoClient(MONGO_URI)
    livres = mongo[MONGO_DB]["livres"]
    es = Elasticsearch(ES_URL)

    preparer_index(es, args.reconstruire)

    succes, erreurs = helpers.bulk(es, documents(livres), raise_on_error=False)
    es.indices.refresh(index=INDEX)

    print(f"{succes} livres indexés, {len(erreurs)} erreurs")
    for erreur in erreurs[:5]:
        print("  ERREUR :", erreur)
    print(f"Mongo : {livres.count_documents({})} livres | "
          f"Elasticsearch : {es.count(index=INDEX)['count']} livres")
    mongo.close()


if __name__ == "__main__":
    main()