"""Sync help articles to OpenAI, preview them, or query the existing vector store."""
import argparse
import os
import sys

from dotenv import load_dotenv
from openai import APIStatusError, OpenAI, OpenAIError

from src.cleaner import clean, split_article
from src.config import ARTICLE_COUNT, DATA, QUESTION, ROOT
from src.delta import chunk_files
from src.scraper import scrape
from src.vector_store import ask, find_store, sync


def prepare(from_local=False):
    folder = DATA / "articles"
    folder.mkdir(parents=True, exist_ok=True)
    articles = {}
    if from_local:
        paths = sorted(folder.glob("*.md"))
        if len(paths) != ARTICLE_COUNT or not all(p.stem.isdecimal() for p in paths):
            raise ValueError(f"Expected {ARTICLE_COUNT} saved articles in {folder}.")
        for path in paths:
            articles[int(path.stem)] = path.read_text(encoding="utf-8")
    else:
        for row in scrape():
            article_id = int(row["id"])
            markdown = clean(row)
            (folder / f"{article_id}.md").write_text(markdown, encoding="utf-8")
            articles[article_id] = markdown
    chunks = {key: chunk_files(key, split_article(md)) for key, md in articles.items()}
    source = "LOCAL" if from_local else "SCRAPE"
    print(f"[{source}] articles={len(chunks)} chunks_created={sum(map(len, chunks.values()))}")
    return chunks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--dry-run", action="store_true", help="Fetch and split articles without OpenAI")
    modes.add_argument("--from-local", action="store_true", help="Sync the saved articles without scraping")
    modes.add_argument("--ask", nargs="?", const=QUESTION, metavar="QUESTION",
                       help="Search the existing store. Defaults to the YouTube question.")
    args = parser.parse_args()
    if args.ask is not None and not args.ask.strip():
        parser.error("Provide a question or use --ask alone for the sample question.")
    if args.dry_run:
        prepare()
        print("[DRY RUN] No OpenAI calls or uploads.")
        return

    load_dotenv(ROOT / ".env")
    key = os.getenv("OPENAI_API_KEY") or os.getenv("API_KEY")
    if not key:
        raise ValueError("Set OPENAI_API_KEY or API_KEY, or use --dry-run.")
    syncing = args.ask is None
    if syncing:
        articles = prepare(args.from_local)
    with OpenAI(api_key=key, timeout=60, max_retries=1) as client:
        store = find_store(client, os.getenv("VECTOR_STORE_ID"), create=syncing)
        print(f"[STORE] {store.name} {store.id}", flush=True)
        if syncing:
            sync(client, store, articles)
        else:
            ask(client, store, args.ask)


if __name__ == "__main__":
    try:
        main()
    except APIStatusError as error:
        sys.exit(f"OpenAI API error {error.status_code} ({error.code or 'unknown'})")
    except OpenAIError as error:
        sys.exit(f"OpenAI request failed: {type(error).__name__}")
    except (ValueError, RuntimeError, TimeoutError) as error:
        sys.exit(str(error))
