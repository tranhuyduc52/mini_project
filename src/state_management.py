from __future__ import annotations

import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
STATE_FILE = BASE_DIR / "src/state.json"


def load_state() -> dict:
    """
    Load previous scraper state.

    Returns:
        {}
        if state.json doesn't exist.
    """

    if not STATE_FILE.exists():
        return {}

    with open(
        STATE_FILE,
        "r",
        encoding="utf-8",
    ) as f:
        return json.load(f)


def save_state(state: dict) -> None:

    with open(
        STATE_FILE,
        "w",
        encoding="utf-8",
    ) as f:

        json.dump(
            state,
            f,
            indent=2,
            ensure_ascii=False,
        )


def get_article(state: dict, article_id: int):

    return state.get(str(article_id))


def update_article(

    state: dict,

    article_id: int,

    title: str,

    slug: str,

    updated_at: str,

    hash_value: str,

    vector_file_ids: list[str],

):

    state[str(article_id)] = {

        "title": title,

        "slug": slug,

        "updated_at": updated_at,

        "hash": hash_value,

        "vector_file_ids": vector_file_ids,

    }


def remove_article(

    state: dict,

    article_id: int,

):

    state.pop(str(article_id), None)