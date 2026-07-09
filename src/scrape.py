import os
import re
import requests
from markdownify import markdownify as md
from bs4 import BeautifulSoup
from pathlib import Path
from dataclasses import dataclass

@dataclass
class Article:

    id: int
    title: str
    slug: str
    html_url: str
    updated_at: str
    body: str

BASE_URL = "https://support.optisigns.com"
API_URL = f"{BASE_URL}/api/v2/help_center/en-us/articles.json"

OUTPUT_DIR = (
    Path(__file__).resolve().parent.parent
    / "articles"
)

OUTPUT_DIR.mkdir(exist_ok=True)

def slugify(text: str):
    text = text.lower()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    text = re.sub(r"-+", "-", text)
    return text.strip("-")


def clean_html(html: str):
    """
    Remove scripts/styles if any.
    The Zendesk API body is already quite clean.
    """

    soup = BeautifulSoup(html, "html.parser")

    for tag in soup(["script", "style"]):
        tag.decompose()

    return str(soup)


def html_to_markdown(html: str):
    html = clean_html(html)

    markdown = md(
        html,
        heading_style="ATX",
    )

    return markdown.strip()


def fetch_articles(limit: int | None = None) -> list[Article]:
    """
    Fetch articles from the Zendesk Help Center.

    Args:
        limit:
            Number of articles to fetch.
            None -> fetch all articles.
    """

    articles = []

    url = f"{API_URL}?per_page=100"

    while url:

        print(f"Fetching {url}")

        response = requests.get(url)
        response.raise_for_status()

        data = response.json()

        for item in data["articles"]:

            slug = item["html_url"].split("/")[-1]

            articles.append(
                Article(
                    id=item["id"],
                    title=item["title"],
                    slug=slug,
                    html_url=item["html_url"],
                    updated_at=item["updated_at"],
                    body=item["body"],
                )
            )

            # Stop immediately once enough articles have been collected
            if limit is not None and len(articles) >= limit:
                return articles

        url = data["next_page"]

    return articles

def save_article(article: Article):

    markdown = html_to_markdown(article.body)
    path = OUTPUT_DIR / f"{article.slug}.md"

    with open(
        path,
        "w",
        encoding="utf-8",
    ) as f:
        f.write(
            f"# {article.title}\n\n"
        )
        f.write(markdown)

    return path

if __name__ == "__main__":

    articles = fetch_articles(30)
    
    for article in articles:
        save_article(article)