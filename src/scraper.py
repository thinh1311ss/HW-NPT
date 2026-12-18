"""Fetch the most recently updated public English articles in Zendesk order."""
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from .config import ARTICLE_COUNT, HELP_CENTER


def candidates(session):
    page = 1
    while True:
        params = {"per_page": min(ARTICLE_COUNT, 100), "sort_by": "updated_at", "sort_order": "desc", "page": page}
        response = session.get(f"{HELP_CENTER}.json", params=params, timeout=20)
        response.raise_for_status()
        batch = response.json()
        yield from batch["articles"]
        if not batch.get("next_page"):
            return
        page += 1


def scrape():
    seen = set()
    with requests.Session() as session:
        retry = Retry(total=2, backoff_factor=1, status_forcelist=[429, 502, 503, 504])
        session.mount("https://", HTTPAdapter(max_retries=retry))
        for row in candidates(session):
            article_id = int(row["id"])
            if article_id in seen or row.get("draft") or not (row.get("body") or "").strip():
                continue
            if not row["html_url"].startswith(f"https://support.optisigns.com/hc/en-us/articles/{article_id}"):
                raise ValueError(f"Unexpected URL for article {article_id}")
            seen.add(article_id)
            yield row
            if len(seen) == ARTICLE_COUNT:
                break
    if len(seen) < ARTICLE_COUNT:
        raise ValueError(f"Found {len(seen)} of {ARTICLE_COUNT} articles. Sync stopped before upload.")
