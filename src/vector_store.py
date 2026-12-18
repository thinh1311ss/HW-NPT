"""OpenAI Vector Stores for syncing, Responses API for the optional CLI check."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from threading import Lock

from .config import MODEL, STORE_NAME, SYSTEM_PROMPT
from .delta import group_documents, plan


def find_store(client, resource=None, create=True):
    stores = client.vector_stores
    if resource:
        return stores.retrieve(resource)
    matches = [s for s in stores.list(limit=100) if s.name == STORE_NAME]
    if len(matches) > 1:
        raise ValueError("Multiple stores match. Set VECTOR_STORE_ID to the intended vs_ ID.")
    if matches:
        return matches[0]
    if not create:
        raise ValueError("Sync the articles before asking a question.")
    return stores.create(name=STORE_NAME)


def upload(client, store, filename, text):
    # Preserve Python's section boundaries and avoid adding overlap a second time.
    doc = client.vector_stores.files.upload_and_poll(
        vector_store_id=store.id,
        file=(filename, text.encode("utf-8"), "text/markdown"),
        attributes={"chunk_name": filename},
        chunking_strategy={"type": "static", "static": {
            "max_chunk_size_tokens": 4096, "chunk_overlap_tokens": 0,
        }},
        max_wait_seconds=120,
    )
    if doc.status != "completed":
        raise RuntimeError(f"Indexing {filename} ended with status {doc.status}")


def sync(client, store, articles):
    documents = client.vector_stores.files
    existing = group_documents(documents.list(vector_store_id=store.id, limit=100))
    stats = Counter()
    lock = Lock()

    def sync_article(article_id, files):
        previous = existing.get(article_id, [])
        for index, doc in enumerate(previous):
            if doc.status == "in_progress":
                previous[index] = documents.poll(doc.id, vector_store_id=store.id, max_wait_seconds=120)
        action, missing, obsolete = plan(files, previous)
        for filename, text in missing.items():
            upload(client, store, filename, text)
            with lock:
                stats["chunks"] += 1
        # Only detach superseded parts after all replacements have been indexed.
        for old in obsolete:
            documents.delete(old.id, vector_store_id=store.id)
        with lock:
            stats[action] += 1
            print(f"[ARTICLE] id={article_id} {action} uploaded={len(missing)}/{len(files)}", flush=True)

    pool = ThreadPoolExecutor(max_workers=16)
    try:
        tasks = [pool.submit(sync_article, key, files) for key, files in articles.items()]
        for task in as_completed(tasks):
            task.result()
    finally:
        pool.shutdown(wait=True, cancel_futures=True)
        done = stats["added"] + stats["updated"] + stats["skipped"]
        print(f"[SYNC] added={stats['added']} updated={stats['updated']} skipped={stats['skipped']} "
              f"incomplete={len(articles) - done}")
        print(f"[EMBEDDING] files_uploaded={stats['chunks']} chunks_embedded={stats['chunks']}")
    return stats


def ask(client, store, question):
    response = client.responses.create(
        model=MODEL,
        instructions=SYSTEM_PROMPT,
        input=question,
        tools=[{"type": "file_search", "vector_store_ids": [store.id], "max_num_results": 3}],
        tool_choice={"type": "file_search"},
        include=["file_search_call.results"],
        max_tool_calls=1,
        max_output_tokens=1024,
        reasoning={"effort": "low"},
        store=False,
    )
    if response.status != "completed" or not response.output_text:
        raise RuntimeError(f"No complete answer (response status {response.status}).")
    print(question, response.output_text, sep="\n\n")
    return response
