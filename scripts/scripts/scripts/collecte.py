import json
import re
import html
import urllib.request
import xml.etree.ElementTree as ET

from pathlib import Path
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

# Sources d'actualités
FEEDS = [
    {
        "name": "Franceinfo",
        "url": "https://www.franceinfo.fr/titres.rss"
    }
]

MAX_ARTICLES = 40


def clean_text(value):
    """Nettoie le texte récupéré depuis le flux RSS."""
    value = html.unescape(value or "")
    value = re.sub(r"<[^>]*>", "", value)
    return re.sub(r"\s+", " ", value).strip()


def get_date(value):
    """Convertit la date en format international."""
    if not value:
        return ""

    try:
        date = parsedate_to_datetime(value)

        if date.tzinfo is None:
            date = date.replace(tzinfo=timezone.utc)

        return date.astimezone(timezone.utc).isoformat()

    except (ValueError, TypeError):
        return ""


def collect_feed(feed):
    """Récupère les titres et les liens d'une source."""

    request = urllib.request.Request(
        feed["url"],
        headers={"User-Agent": "NEWSORA-NewsCollector/1.0"}
    )

    with urllib.request.urlopen(request, timeout=25) as response:
        content = response.read()

    root = ET.fromstring(content)
    articles = []

    for item in root.findall(".//item"):
        title = clean_text(item.findtext("title"))
        link = clean_text(item.findtext("link"))
        pub_date = get_date(item.findtext("pubDate"))

        if not title or not link.startswith("https://"):
            continue

        articles.append({
            "title": title,
            "url": link,
            "source": feed["name"],
            "published_at": pub_date
        })

    print(f"{feed['name']} : {len(articles)} articles récupérés")

    return articles


def main():
    all_articles = []
    successful_feeds = 0

    for feed in FEEDS:
        try:
            articles = collect_feed(feed)
            all_articles.extend(articles)

            if articles:
                successful_feeds += 1

        except Exception as error:
            print(f"Erreur {feed['name']} : {error}")

    if successful_feeds == 0:
        raise RuntimeError("Aucune source n'a pu être récupérée.")

    # Supprimer les doublons
    unique = {}

    for article in all_articles:
        unique[article["url"]] = article

    articles = list(unique.values())

    # Trier les articles par date
    articles.sort(
        key=lambda article: article["published_at"],
        reverse=True
    )

    articles = articles[:MAX_ARTICLES]

    data = {
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "articles": articles
    }

    Path("actualites.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print(f"NEWSORA : {len(articles)} articles enregistrés.")


if __name__ == "__main__":
    main()
