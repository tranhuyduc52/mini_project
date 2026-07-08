import os
import re
import requests
from markdownify import markdownify as md

BASE_URL = "https://support.optisigns.com"
API_URL = f"{BASE_URL}/api/v2/help_center/en-us/articles.json"

OUTPUT_DIR = "articles"
TARGET_COUNT = 30

os.makedirs(OUTPUT_DIR, exist_ok=True)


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
    from bs4 import BeautifulSoup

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


saved = 0
url = API_URL + "?per_page=100"

while url and saved < TARGET_COUNT:

    print(f"Fetching: {url}")

    r = requests.get(url)
    r.raise_for_status()

    data = r.json()

    for article in data["articles"]:

        title = article["title"]
        body = article["body"]

        slug = article.get("html_url", "").split("/")[-1]

        if not slug:
            slug = slugify(title)

        filename = os.path.join(OUTPUT_DIR, f"{slug}.md")

        markdown = html_to_markdown(body)

        with open(filename, "w", encoding="utf-8") as f:
            f.write(f"# {title}\n\n")
            f.write(markdown)

        saved += 1
        print(f"[{saved}] Saved -> {filename}")

        if saved >= TARGET_COUNT:
            break

    url = data.get("next_page")

print(f"\nDone. Saved {saved} articles.")