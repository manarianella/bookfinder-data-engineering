import os

import redis
import scrapy

# Nom de l'ensemble Redis qui contient les URLs des livres déjà enregistrés
CLE_URLS_VUES = "bookfinder:urls_vues"

# Champs sans lesquels un livre est inutilisable
CHAMPS_OBLIGATOIRES = ["titre", "prix", "upc"]


class BooksSpider(scrapy.Spider):
    name = "books"
    allowed_domains = ["books.toscrape.com"]
    start_urls = ["https://books.toscrape.com/catalogue/page-1.html"]

    def __init__(self, complet="0", *args, **kwargs):
        super().__init__(*args, **kwargs)
        # complet=1 : on ignore Redis et on revisite tous les livres (ex : mettre les prix à jour)
        self.complet = complet == "1"
        self.redis = redis.Redis.from_url(os.getenv("REDIS_URL", "redis://localhost:6379/0"))

    # ------------------------------------------------------------------
    # Pages de LISTE
    # ------------------------------------------------------------------
    def parse(self, response):
        liens = response.css("article.product_pod h3 a::attr(href)").getall()

        # Une page de liste sans aucun livre = le HTML du site a sûrement changé
        if not liens:
            self.logger.error("Aucun livre trouvé sur %s : le sélecteur est peut-être cassé", response.url)
            self.crawler.stats.inc_value("alertes/page_liste_vide")

        for lien in liens:
            url = response.urljoin(lien)

            # Collecte incrémentale : URL déjà en base -> on ne la télécharge pas
            if not self.complet and self.redis.sismember(CLE_URLS_VUES, url):
                self.crawler.stats.inc_value("livres/deja_vus")
                continue

            yield scrapy.Request(url, callback=self.parse_livre, errback=self.erreur_requete)

        page_suivante = response.css("li.next a::attr(href)").get()
        if page_suivante:
            yield response.follow(page_suivante, callback=self.parse, errback=self.erreur_requete)

    # ------------------------------------------------------------------
    # Page d'UN livre
    # ------------------------------------------------------------------
    def parse_livre(self, response):
        tableau = {}
        for ligne in response.css("table.table tr"):
            tableau[ligne.css("th::text").get()] = ligne.css("td::text").get()

        image = response.css("div.item.active img::attr(src)").get()

        livre = {
            "url": response.url,
            "titre": response.css("div.product_main h1::text").get(),
            "prix": response.css("div.product_main p.price_color::text").get(),
            "note": response.css("div.product_main p.star-rating::attr(class)").get(),
            "disponibilite": " ".join(response.css("div.product_main p.availability::text").getall()),
            "categorie": response.css("ul.breadcrumb li:nth-child(3) a::text").get(),
            "description": response.css("#product_description + p::text").get(),
            "upc": tableau.get("UPC"),
            "image": response.urljoin(image) if image else None,
        }

        # Détection d'un changement du site : un champ obligatoire vide -> on alerte et on N'insère PAS
        manquants = [champ for champ in CHAMPS_OBLIGATOIRES if not livre[champ]]
        if manquants:
            self.logger.warning("Champs manquants %s sur %s : structure du site modifiée ?", manquants, response.url)
            self.crawler.stats.inc_value("alertes/livres_invalides")
            return

        if not livre["description"]:
            self.crawler.stats.inc_value("livres/sans_description")

        yield livre

    # ------------------------------------------------------------------
    # Erreurs réseau / HTTP (404, 429 après les tentatives, timeout...)
    # ------------------------------------------------------------------
    def erreur_requete(self, failure):
        reponse = getattr(failure.value, "response", None)
        code = reponse.status if reponse is not None else type(failure.value).__name__
        self.logger.error("Échec de %s (%s)", failure.request.url, code)
        self.crawler.stats.inc_value(f"erreurs/{code}")

    # ------------------------------------------------------------------
    # Bilan à la fin du scraping
    # ------------------------------------------------------------------
    def closed(self, reason):
        stats = self.crawler.stats
        self.logger.info(
            "BILAN : %s livres déjà vus (non retéléchargés), %s livres invalides, %s pages de liste vides",
            stats.get_value("livres/deja_vus", 0),
            stats.get_value("alertes/livres_invalides", 0),
            stats.get_value("alertes/page_liste_vide", 0),
        )
        if stats.get_value("alertes/livres_invalides", 0) or stats.get_value("alertes/page_liste_vide", 0):
            self.logger.error("ALERTE : des données manquent, vérifier si le site a changé !")