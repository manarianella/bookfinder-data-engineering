FROM python:3.12-slim

# Installation de uv
RUN pip install --no-cache-dir uv

WORKDIR /app

# Dépendances Python (scrapy, pymongo, redis, elasticsearch)
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev
ENV PATH="/app/.venv/bin:$PATH"

# Code du scraper
COPY scraper/ ./scraper/
WORKDIR /app/scraper

# 1) collecte incrémentale  2) indexation Mongo -> Elasticsearch
CMD ["sh", "-c", "scrapy crawl books && python indexation.py"]