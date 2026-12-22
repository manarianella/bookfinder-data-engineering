
# BookFinder — Moteur de recherche de livres

## 1. Présentation du projet

Projet de Data Engineering réalisé en quatrième année du cycle ingénieur à ESIEE Paris, dans la filière Data Science et Intelligence Artificielle (DSIA), année 2026-2027.

BookFinder est un moteur de recherche permettant de rechercher, filtrer et découvrir des livres collectés automatiquement sur le site Books to Scrape.

L'objectif du projet est de construire un pipeline de données complet, allant de la collecte des informations sur le web jusqu'à leur restitution dans une interface utilisateur.

Notre application repose sur un système de collecte incrémentale, de nettoyage, de stockage, d'indexation et de recherche.

## 2. Équipe

| Membre | Contributions principales |
|---|---|
| Anella Manari | Interface utilisateur, API FastAPI, fonctionnalités de recherche, cache Redis et intégration |
| Zelal Sahin | Scraping, nettoyage, stockage MongoDB, déduplication Redis, indexation Elasticsearch et orchestration |
| Travail commun | Intégration, validation du pipeline et tests fonctionnels |

## 3. Technologies utilisées

| Technologie | Rôle dans le projet |
|---|---|
| Python | Développement du backend et du pipeline |
| Scrapy | Collecte des données sur le web |
| MongoDB | Stockage des données brutes et nettoyées |
| Redis | Mémorisation des URL déjà collectées et cache des recherches |
| Elasticsearch | Indexation et recherche des livres |
| FastAPI | Exposition des fonctionnalités via une API REST |
| HTML, CSS, JavaScript | Interface utilisateur |
| Nginx | Serveur web du frontend |
| Docker Compose | Orchestration des services |
| uv | Gestion des dépendances Python |
| Git et GitHub | Gestion de versions et collaboration |

## 4. Architecture du projet

```mermaid
flowchart TD
    A[Books to Scrape] --> B[Scrapy]
    B --> C[Pipeline de nettoyage]
    B <--> D[Redis - URL déjà vues]
    C --> E[MongoDB - Données brutes]
    C --> F[MongoDB - Données nettoyées]
    F --> G[Script d'indexation]
    G --> H[Elasticsearch]
    H <--> I[API FastAPI]
    I <--> J[Redis - Cache]
    I <--> K[Interface BookFinder]
    K <--> L[Utilisateur]
```

MongoDB constitue la source de données de référence. Elasticsearch est utilisé pour optimiser la recherche et Redis permet de réduire les traitements et les requêtes inutiles.

L'ensemble des services est orchestré avec Docker Compose.

## 5. Fonctionnalités

### Recherche de livres

- Recherche par titre et description.
- Recherche plein texte.
- Classement des résultats par pertinence.
- Filtrage par catégorie.
- Filtrage par prix maximum.
- Filtrage par note minimale.
- Combinaison des différents filtres.
- Affichage des compteurs par catégorie.
- Réinitialisation des filtres.

### Fonctionnalités avancées

- Autocomplétion des titres.
- Tolérance aux fautes d'orthographe.
- Surlignage des termes trouvés.
- Recommandation de livres similaires avec More Like This.

### Interface utilisateur

- Affichage des couvertures des livres.
- Affichage des titres, catégories, prix et notes.
- Consultation des informations des livres.
- Navigation vers les fiches originales.
- Chargement différé des couvertures.

## 6. Collecte des données

### Source

Les données sont collectées sur :

https://books.toscrape.com/

Ce site a été choisi car il propose un catalogue paginé accessible sans authentification et adapté à l'apprentissage du web scraping.

Le catalogue contient 1 000 livres répartis sur 50 pages.

### Informations collectées

Pour chaque livre, le scraper récupère notamment :

- Le titre.
- Le prix.
- La catégorie.
- La note.
- La disponibilité et le stock.
- La description.
- Le code UPC.
- L'URL de la couverture.
- L'URL de la fiche du livre.

### Collecte incrémentale

Redis conserve les URL des livres déjà enregistrés dans un ensemble nommé `bookfinder:urls_vues`.

Lors d'une nouvelle collecte, le scraper parcourt les pages du catalogue mais ne télécharge pas les fiches des livres déjà connus.

Une URL est ajoutée dans Redis après l'enregistrement du livre dans MongoDB.

Ce fonctionnement permet de limiter les requêtes HTTP, de réduire le temps de collecte et d'éviter les traitements inutiles.

## 7. Nettoyage des données

Le pipeline de nettoyage transforme les données brutes en données structurées et exploitables.

| Donnée brute | Donnée nettoyée |
|---|---|
| £51.33 | 51.33 |
| star-rating Three | 3 |
| In stock (19 available) | 19 |
| Default | Non classé |
| Texte contenant des espaces parasites | Texte normalisé |
| Description absente | Valeur nulle |

Les dates de collecte sont enregistrées au format ISO 8601 en UTC.

Le pipeline tente également de supprimer les extraits répétés et les mentions inutiles dans les descriptions.

Les livres dont les champs obligatoires sont absents sont refusés.

## 8. Stockage MongoDB

La base de données `bookfinder` contient deux collections principales.

| Collection | Contenu |
|---|---|
| livres_bruts | Données originales collectées |
| livres | Données nettoyées et structurées |

La conservation des données brutes permet de retrouver les informations initialement collectées et de faciliter le diagnostic ou un futur retraitement.

Le code UPC est utilisé comme clé métier, car il identifie un ouvrage dans notre catalogue.

Un index unique est créé sur le champ `upc` dans chacune des collections.

Les opérations d'écriture utilisent le mécanisme `upsert`, permettant d'insérer un nouveau livre ou de mettre à jour un livre déjà existant.

## 9. Utilisation de Redis

Redis remplit deux fonctions principales.

### Déduplication des URL

L'ensemble `bookfinder:urls_vues` contient les URL déjà collectées.

Les opérations d'appartenance à cet ensemble permettent de déterminer rapidement si une fiche doit être téléchargée.

### Cache des recherches

Les résultats des recherches sont enregistrés dans Redis avec une durée de vie de 300 secondes (5 minutes).

Cette durée constitue un compromis entre rapidité de réponse et actualisation des résultats.

Les paramètres de recherche sont utilisés pour générer une clé de cache unique.

- CACHE MISS : la recherche n'est pas présente dans Redis.
- CACHE STORE : le résultat est enregistré dans Redis.
- CACHE HIT : le résultat est directement récupéré depuis Redis.

En cas d'indisponibilité du cache Redis, l'API peut effectuer la recherche directement dans Elasticsearch.

## 10. Indexation Elasticsearch

Les livres nettoyés sont copiés depuis MongoDB vers un index Elasticsearch nommé `books`.

Le mapping est défini explicitement et utilise le mode `dynamic: strict`, afin d'éviter l'indexation automatique de champs non prévus.

| Champ | Type Elasticsearch | Justification |
|---|---|---|
| upc | keyword | Identifiant exact |
| titre | text | Recherche plein texte |
| description | text | Recherche plein texte |
| categorie | text et keyword | Recherche textuelle et filtres exacts |
| prix | float | Comparaisons numériques |
| note | integer | Filtrage numérique |
| stock | integer | Quantité disponible |
| en_stock | boolean | État de disponibilité |
| date_collecte | date | Date de collecte |
| premiere_collecte | date | Première apparition du livre |
| image et url | keyword non indexé | Informations destinées à l'affichage |

L'analyzer `english` est utilisé pour les titres et les descriptions, car les livres du catalogue sont principalement en anglais.

La recherche utilise notamment la tolérance aux fautes, le surlignage et les agrégations permettant de calculer les compteurs par catégorie.

L'identifiant des documents Elasticsearch correspond au code UPC, ce qui évite de créer des doublons lors des réindexations.

## 11. Installation et lancement

### Prérequis

- Git.
- Docker.
- Docker Compose.
- Une connexion Internet.

### Récupération du projet

```bash
git clone https://github.com/manarianella/bookfinder-data-engineering.git
cd bookfinder-data-engineering
```

### Lancement de l'application

```bash
docker compose up -d --build
```

Cette commande démarre :

- MongoDB.
- Redis.
- Elasticsearch.
- Le scraper.
- L'API FastAPI.
- Le frontend.

Lors du premier lancement, la collecte complète peut prendre environ 20 à 25 minutes, en fonction de la connexion et de la cadence des requêtes.

Le scraper collecte les données, réalise l'indexation puis s'arrête normalement. Les autres services restent disponibles.

Attendre la fin de la première indexation avant d'utiliser la recherche.

### Accès aux services

| Service | Adresse |
|---|---|
| Interface BookFinder | http://localhost:8000 |
| API FastAPI | http://localhost:8001 |
| Documentation Swagger | http://localhost:8001/docs |
| Elasticsearch | http://localhost:9200 |

### Suivre la collecte

```bash
docker compose logs -f scraper
```

### Vérifier les services

```bash
docker compose ps -a
```

### Arrêter l'application

```bash
docker compose down
```

Les données sont conservées grâce aux volumes Docker.

Ne pas utiliser l'option `-v` si l'on souhaite conserver les données collectées.

## 12. Routes de l'API

| Méthode | Route | Fonction |
|---|---|---|
| GET | /search | Recherche de livres et filtres |
| GET | /suggest | Autocomplétion |
| GET | /similar | Recherche de livres similaires |

### Exemples de requêtes

Recherche par mot-clé :

```bash
curl "http://localhost:8001/search?q=dragon"
```

Recherche avec plusieurs filtres :

```bash
curl "http://localhost:8001/search?categorie=Romance&prix_max=30&note_min=4"
```

Autocomplétion :

```bash
curl "http://localhost:8001/suggest?q=Dor"
```

Livres similaires :

```bash
curl -G "http://localhost:8001/similar" \
  --data-urlencode "titre=Throne of Glass (Throne of Glass #1)"
```

## 13. Rejouabilité du pipeline

L'index Elasticsearch peut être entièrement reconstruit à partir des données nettoyées conservées dans MongoDB.

```bash
docker compose run --rm --no-deps scraper \
  /app/.venv/bin/python /app/scraper/indexation.py --reconstruire
```

Cette commande :

1. Supprime l'index Elasticsearch existant.
2. Recrée l'index avec le mapping explicite.
3. Récupère les livres nettoyés depuis MongoDB.
4. Réindexe les documents.

Il n'est donc pas nécessaire de relancer le scraping pour reconstruire le moteur de recherche.

## 14. Robustesse du pipeline

Plusieurs mécanismes permettent de détecter et gérer les anomalies :

- Gestion des erreurs HTTP et réseau.
- Nouvelles tentatives en cas d'erreurs temporaires.
- Limitation de la cadence des requêtes.
- Utilisation d'AutoThrottle.
- Respect des règles robots.txt.
- Détection des pages de liste sans livre.
- Vérification des champs obligatoires : titre, prix et UPC.
- Compteurs d'erreurs et messages dans les logs.
- Refus des documents présentant des champs obligatoires absents.

Des tests simulant un changement de structure HTML ont permis de vérifier que le scraper détecte les anomalies et refuse les fiches invalides.

## 15. Résultats des tests

Les tests ont été réalisés sur les données du catalogue Books to Scrape.

### Comparaison des collectes

| Indicateur | Première collecte | Deuxième collecte |
|---|---:|---:|
| Durée du scraping | 1 286 secondes | 67 secondes |
| Requêtes HTTP | 1 051 | 51 |
| Nouvelles fiches collectées | 1 000 | 0 |
| Livres stockés dans MongoDB | 1 000 | 1 000 |
| Livres indexés | 1 000 | 1 000 |
| Erreurs d'indexation | 0 | 0 |

La collecte incrémentale a permis de réduire le temps de scraping d'environ 94,8 % lors du deuxième lancement.

### Tests fonctionnels

| Test | Résultat |
|---|---|
| Collecte des 1 000 livres | Réussi |
| Conservation des données brutes | Réussi |
| Nettoyage et stockage | Réussi |
| Absence de nouveaux doublons | Réussi |
| Recherche plein texte | Réussi |
| Filtres individuels | Réussi |
| Filtres combinés | Réussi |
| Autocomplétion | Réussi |
| Tolérance aux fautes | Réussi |
| Surlignage | Réussi |
| Recommandation de livres similaires | Fonctionnement démontré |
| Cache Redis et expiration | Réussi |
| Reconstruction depuis MongoDB | Réussi |
| Détection d'une page HTML modifiée | Réussi |
| Refus d'un livre invalide | Réussi |
| Redémarrage global avec Docker Compose | Réussi |

## 16. Choix de la langue et de la devise

L'interface utilisateur est en français afin de faciliter son utilisation par un public francophone.

Les titres, descriptions et catégories sont conservés dans leur langue d'origine pour préserver la fidélité des données collectées.

Ce choix justifie également l'utilisation de l'analyzer `english` dans Elasticsearch.

Les prix sont exprimés en livres sterling (£), conformément à la devise du catalogue source.

Aucune conversion monétaire n'est effectuée afin de garantir la cohérence des données.

## 17. Limites et perspectives d'amélioration

Le projet présente certaines limites :

- La collecte repose sur une seule source de données.
- Les sélecteurs CSS dépendent de la structure du site.
- La disparition du lien de pagination n'est pas systématiquement détectée.
- Certains livres ne possèdent pas de description.
- Les recommandations peuvent être vides lorsque les similarités sont insuffisantes.
- La collecte incrémentale ne détecte pas automatiquement les modifications des livres déjà connus. Un mode de collecte complète permet de les actualiser.
- Le renouvellement périodique de la collecte n'est pas planifié automatiquement.
- L'environnement Docker est destiné à une utilisation locale et pédagogique, et non à un déploiement public sécurisé.

Parmi les améliorations envisageables :

- Planification automatique des collectes.
- Ajout de nouvelles sources de livres.
- Validation plus stricte des champs après nettoyage.
- Pagination des résultats.
- Recherche sémantique par embeddings.
- Monitoring et alertes automatiques.
- Amélioration de la pertinence des recommandations.

## 18. Conclusion

BookFinder permet de mettre en pratique les principales étapes d'un projet de Data Engineering : collecte, nettoyage, stockage, indexation, mise en cache et restitution des données.

L'utilisation combinée de Scrapy, MongoDB, Redis, Elasticsearch, FastAPI et Docker Compose nous a permis de construire un pipeline fonctionnel, reproductible et incrémental.

Les différents tests réalisés démontrent notamment l'intérêt de la collecte incrémentale, la persistance des données et la possibilité de reconstruire le moteur de recherche sans effectuer une nouvelle collecte.

Ce projet nous a également permis de développer nos compétences en architecture de données, en développement d'API et en collaboration avec Git.
