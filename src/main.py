from __future__ import annotations

import hashlib
import json
import logging
import sys
from datetime import datetime, timezone

from config import ARTICLE_LIMIT
import scrape
import state_management
import upload_vector_store

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
log = logging.getLogger("optisigns-sync")

# Special key stored inside state.json to remember which vector store we use.
VECTOR_STORE_KEY = "_vector_store_id"

LAST_RUN_FILE = state_management.STATE_FILE.parent / "last_run.json"

# Stable content hash used to detect real changes (ignores updated_at noise)
def compute_hash(body: str) -> str:
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


#Reuse the vector store id saved in state.json, or create it once
def get_vector_store_id(state: dict) -> str:
    vector_store_id = state.get(VECTOR_STORE_KEY)
    if vector_store_id:
        return vector_store_id

    vector_store_id = upload_vector_store.create_vector_store()
    state[VECTOR_STORE_KEY] = vector_store_id
    return vector_store_id


def sync() -> dict:
    started = datetime.now(timezone.utc)
    log.info("=== OptiSigns KB sync started ===")

    state = state_management.load_state()
    vector_store_id = get_vector_store_id(state)

    log.info("Fetching articles from Zendesk API...")
    articles = scrape.fetch_articles(ARTICLE_LIMIT)
    log.info(f"Fetched {len(articles)} articles from source.")

    remote_ids = {str(a.id) for a in articles}
    local_ids = {k for k in state.keys() if k != VECTOR_STORE_KEY}

    added = updated = skipped = removed = failed = 0

    for article in articles:
        content_hash = compute_hash(article.body)
        existing = state_management.get_article(state, article.id)

        if existing and existing.get("hash") == content_hash:
            skipped += 1
            continue

        try:
            path = scrape.save_article(article)

            # If this article already had a vector file, remove the old
            # version first so the vector store never has stale duplicates.
            if existing and existing.get("vector_file_ids"):
                for old_file_id in existing["vector_file_ids"]:
                    upload_vector_store.delete_file(vector_store_id, old_file_id)

            file_id = upload_vector_store.upload_and_attach_file(vector_store_id, path)

            state_management.update_article(
                state,
                article_id=article.id,
                title=article.title,
                slug=article.slug,
                updated_at=article.updated_at,
                hash_value=content_hash,
                vector_file_ids=[file_id],
            )

            if existing:
                updated += 1
                log.info(f"UPDATED  {article.id} - {article.title}")
            else:
                added += 1
                log.info(f"ADDED    {article.id} - {article.title}")

        except Exception as exc:
            failed += 1
            log.error(f"FAILED   {article.id} - {article.title}: {exc}")

    # Articles present in state but no longer returned by the API -> remove.
    stale_ids = local_ids - remote_ids
    for article_id in stale_ids:
        entry = state.get(article_id)
        if not entry:
            continue

        try:
            for file_id in entry.get("vector_file_ids", []):
                upload_vector_store.delete_file(vector_store_id, file_id)

            md_path = scrape.OUTPUT_DIR / f"{entry['slug']}.md"
            if md_path.exists():
                md_path.unlink()

            state_management.remove_article(state, int(article_id))
            removed += 1
            log.info(f"REMOVED  {article_id} - {entry['title']}")

        except Exception as exc:
            failed += 1
            log.error(f"FAILED to remove {article_id}: {exc}")

    state_management.save_state(state)

    duration = (datetime.now(timezone.utc) - started).total_seconds()

    summary = {
        "started_at": started.isoformat(),
        "duration_seconds": round(duration, 1),
        "vector_store_id": vector_store_id,
        "total_source_articles": len(articles),
        "added": added,
        "updated": updated,
        "skipped": skipped,
        "removed": removed,
        "failed": failed,
    }

    log.info("=== Sync summary ===")
    for k, v in summary.items():
        log.info(f"{k:>22}: {v}")
    log.info("=== OptiSigns KB sync finished ===")

    with open(LAST_RUN_FILE, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    return summary


if __name__ == "__main__":
    result = sync()
    sys.exit(1 if result["failed"] > 0 else 0)
