import scrapy


class BooksSpider(scrapy.Spider):
    # Nom utilisé pour lancer le spider : scrapy crawl books
    name = "books"

    # Le spider refuse de sortir de ce site (sécurité)
    allowed_domains = ["books.toscrape.com"]

    # Première page visitée
    start_urls = ["https://books.toscrape.com/catalogue/page-1.html"]

    def parse(self, response):
        # Sur une page de liste, chaque livre est dans une balise <article class="product_pod">
        for livre in response.css("article.product_pod"):
            yield {
                "titre": livre.css("h3 a::attr(title)").get(),
                "url": response.urljoin(livre.css("h3 a::attr(href)").get()),
            }

        # Bouton "next" en bas de page : s'il existe, on va à la page suivante
        page_suivante = response.css("li.next a::attr(href)").get()
        if page_suivante:
            yield response.follow(page_suivante, callback=self.parse)