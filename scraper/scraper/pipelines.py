import logging
import os
import re
from datetime import datetime, timezone

import redis
from pymongo import MongoClient
from scrapy.exceptions import DropItem

logger = logging.getLogger(__name__)
logging.getLogger("pymongo").setLevel(logging.WARNING)

# Même nom que dans le spider : l'ensemble Redis des URLs déjà enregistrées
CLE_URLS_VUES = "bookfinder:urls_vues"

# ============================================================
# 1) NETTOYAGE
# ============================================================

# La note est écrite en anglais dans la classe CSS : on la convertit en chiffre
NOTES = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}

# Catégories "bouche-trou" du site : ce ne sont pas de vraies catégories
CATEGORIES_VIDES = {"Default", "Add a comment"}


def nettoyer_texte(texte):
    """Enlève les espaces insécables, les retours à la ligne et les espaces en trop."""
    if texte is None:
        return None
    texte = texte.replace("\xa0", " ")
    texte = re.sub(r"\s+", " ", texte)
    texte = texte.strip()
    return texte or None


def nettoyer_prix(prix):
    """'£51.33' -> 51.33"""
    if not prix:
        return None
    nombre = re.search(r"\d+(?:\.\d+)?", prix)
    return float(nombre.group()) if nombre else None


def nettoyer_note(classe):
    """'star-rating Three' -> 3"""
    if not classe:
        return None
    return NOTES.get(classe.split()[-1])


def nettoyer_stock(disponibilite):
    """'In stock (19 available)' -> 19"""
    texte = nettoyer_texte(disponibilite) or ""
    nombre = re.search(r"\((\d+) available\)", texte)
    return int(nombre.group(1)) if nombre else 0


def nettoyer_description(description):
    """Enlève le '...more' final et l'extrait coupé répété au début."""
    texte = nettoyer_texte(description)
    if texte is None:
        return None
    texte = re.sub(r"\s*\.\.\.more$", "", texte)
    debut = texte[:50]
    if len(texte) > 100:
        position = texte.find(debut, 1)
        if position != -1:
            texte = texte[position:]
    return texte


def nettoyer_categorie(categorie):
    categorie = nettoyer_texte(categorie)
    if categorie is None or categorie in CATEGORIES_VIDES:
        return "Non classé"
    return categorie


class NettoyagePipeline:
    """Reçoit un livre BRUT du spider et ajoute sa version NETTOYÉE à côté."""

    def process_item(self, item, spider=None):
        brut = dict(item)
        stock = nettoyer_stock(brut.get("disponibilite"))

        nettoye = {
            "upc": nettoyer_texte(brut.get("upc")),
            "titre": nettoyer_texte(brut.get("titre")),
            "prix": nettoyer_prix(brut.get("prix")),
            "note": nettoyer_note(brut.get("note")),
            "stock": stock,
            "en_stock": stock > 0,
            "categorie": nettoyer_categorie(brut.get("categorie")),
            "description": nettoyer_description(brut.get("description")),
            "image": brut.get("image"),
            "url": brut.get("url"),
            "date_collecte": datetime.now(timezone.utc).isoformat(),
        }

        return {"brut": brut, "nettoye": nettoye}


# ============================================================
# 2) STOCKAGE DANS MONGODB (+ mémorisation de l'URL dans Redis)
# ============================================================

class MongoPipeline:
    """Enregistre chaque livre dans MongoDB : version brute + version nettoyée, sans doublon."""

    def open_spider(self, spider=None):
        # Adresse de Mongo : variable d'environnement, sinon localhost (scraper lancé depuis ton PC)
        self.client = MongoClient(os.getenv("MONGO_URI", "mongodb://localhost:27017"))
        base = self.client[os.getenv("MONGO_DB", "bookfinder")]

        self.bruts = base["livres_bruts"]   # ce que le site affichait, tel quel
        self.livres = base["livres"]        # la version nettoyée (celle qu'on indexera)

        # Index UNIQUE sur l'UPC : Mongo refuse physiquement deux livres avec le même UPC
        self.bruts.create_index("upc", unique=True)
        self.livres.create_index("upc", unique=True)

        # Redis : pour noter les URLs des livres bien enregistrés
        self.redis = redis.Redis.from_url(os.getenv("REDIS_URL", "redis://localhost:6379/0"))

        self.nouveaux = 0
        self.mis_a_jour = 0

    def process_item(self, item, spider=None):
        brut = item["brut"]
        nettoye = item["nettoye"]
        upc = nettoye.get("upc")

        # Sans UPC, impossible de dédoublonner : on refuse le livre au lieu de l'insérer
        if not upc:
            raise DropItem(f"Livre sans UPC ignoré : {brut.get('url')}")

        # upsert=True : "mets à jour si l'UPC existe, sinon crée-le"
        self.bruts.update_one({"upc": upc}, {"$set": brut}, upsert=True)
        resultat = self.livres.update_one(
            {"upc": upc},
            {
                "$set": nettoye,
                "$setOnInsert": {"premiere_collecte": nettoye["date_collecte"]},
            },
            upsert=True,
        )

        if resultat.upserted_id is not None:
            self.nouveaux += 1
        else:
            self.mis_a_jour += 1

        # Le livre est bien en base : on note son URL dans Redis pour ne plus la retélécharger
        self.redis.sadd(CLE_URLS_VUES, nettoye["url"])
        return item

    def close_spider(self, spider=None):
        logger.info(
            "Mongo : %d nouveaux livres, %d mis à jour, %d livres au total",
            self.nouveaux, self.mis_a_jour, self.livres.count_documents({}),
        )
        self.client.close()