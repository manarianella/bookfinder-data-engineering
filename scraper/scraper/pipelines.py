import re
from datetime import datetime, timezone

# La note est écrite en anglais dans la classe CSS : on la convertit en chiffre
NOTES = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}

# Catégories "bouche-trou" du site : ce ne sont pas de vraies catégories
CATEGORIES_VIDES = {"Default", "Add a comment"}


def nettoyer_texte(texte):
    """Enlève les espaces insécables, les retours à la ligne et les espaces en trop."""
    if texte is None:
        return None
    texte = texte.replace("\xa0", " ")
    texte = re.sub(r"\s+", " ", texte)   # plusieurs espaces ou \n  ->  un seul espace
    texte = texte.strip()
    return texte or None                 # chaîne vide -> None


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
    """'\\n   In stock (19 available)\\n' -> 19"""
    texte = nettoyer_texte(disponibilite) or ""
    nombre = re.search(r"\((\d+) available\)", texte)
    return int(nombre.group(1)) if nombre else 0


def nettoyer_description(description):
    """Enlève le '...more' final et l'extrait coupé répété au début."""
    texte = nettoyer_texte(description)
    if texte is None:
        return None
    texte = re.sub(r"\s*\.\.\.more$", "", texte)

    # Le site colle un extrait coupé AVANT le texte complet.
    # Si le début du texte réapparaît plus loin, on ne garde que la 2e version (la complète).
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
