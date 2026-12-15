import scrapy


class BooksSpider(scrapy.Spider):
    name = "books"
    allowed_domains = ["books.toscrape.com"]
    start_urls = ["https://books.toscrape.com/catalogue/page-1.html"]

    def parse(self, response):
        """Page de LISTE : on suit chaque livre, puis la page suivante."""
        for lien in response.css("article.product_pod h3 a::attr(href)").getall():
            yield response.follow(lien, callback=self.parse_livre)

        page_suivante = response.css("li.next a::attr(href)").get()
        if page_suivante:
            yield response.follow(page_suivante, callback=self.parse)

    def parse_livre(self, response):
        """Page d'UN livre : on récupère les données BRUTES, telles qu'affichées sur le site."""
        # Le tableau "Product Information" en bas de page : UPC, taxes, etc.
        tableau = {}
        for ligne in response.css("table.table tr"):
            tableau[ligne.css("th::text").get()] = ligne.css("td::text").get()

        image = response.css("div.item.active img::attr(src)").get()

        yield {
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