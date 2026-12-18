"""The complete set of active chunk names is the persisted article version."""
import hashlib
import re
from collections import defaultdict

MANAGED = re.compile(r"npt-(\d+)-[0-9a-f]{16}-\d+\.md")


def chunk_files(article_id, chunks):
    digest = hashlib.sha256("\0".join(chunks).encode("utf-8")).hexdigest()[:16]
    return {f"npt-{article_id}-{digest}-{i}.md": text for i, text in enumerate(chunks, 1)}


def group_documents(documents):
    grouped = defaultdict(list)
    for doc in documents:
        match = MANAGED.fullmatch((doc.attributes or {}).get("chunk_name", ""))
        if match:
            grouped[int(match[1])].append(doc)
    return grouped


def plan(files, previous):
    """Resume missing parts. Retire older copies only after every new part is active."""
    missing = dict(files)
    obsolete = []
    for doc in previous:
        name = doc.attributes["chunk_name"]
        if name in missing and doc.status == "completed":
            del missing[name]
        else:
            obsolete.append(doc)
    if not previous:
        action = "added"
    elif missing or obsolete:
        action = "updated"
    else:
        action = "skipped"
    return action, missing, obsolete
