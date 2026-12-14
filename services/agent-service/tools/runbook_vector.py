"""Vector search over the runbook (RAG retrieval step).

Each runbook section is turned into an embedding (a list of numbers that
captures its meaning) and stored in a Chroma vector database that lives in
memory. A question is embedded the same way, and the closest sections are
returned. So "customer cannot pay" can find "Payment failed over the limit"
even though the words are different.

Needs: pip install -r requirements-rag.txt
"""
import hashlib
import os
from pathlib import Path

import chromadb

from tools.runbook import RUNBOOK, _sections

# Cosine distance: 0 is identical, bigger is less alike. Sections farther
# than this are treated as "no match". Tune it with evals/compare_search.py.
MAX_DISTANCE = float(os.environ.get("RUNBOOK_MAX_DISTANCE", "0.75"))

_client = None
_collections = {}  # (path, modified time) -> collection


def _get_client():
    global _client
    if _client is None:
        _client = chromadb.EphemeralClient()
    return _client


def _collection(path, sections, embedding_function=None):
    """Build (once per file version) the vector collection for the runbook."""
    key = (str(path), Path(path).stat().st_mtime_ns, id(embedding_function))
    if key not in _collections:
        name = "runbook_" + hashlib.sha1(repr(key).encode()).hexdigest()[:16]
        kwargs = {"metadata": {"hnsw:space": "cosine"}}
        if embedding_function is not None:
            kwargs["embedding_function"] = embedding_function
        collection = _get_client().get_or_create_collection(name, **kwargs)
        collection.add(
            ids=[str(i) for i in range(len(sections))],
            documents=[f"{title}. {body}" for title, body in sections],
            metadatas=[{"title": title, "text": body} for title, body in sections],
        )
        _collections[key] = collection
    return _collections[key]


def search_runbook_vector(query, path=RUNBOOK, top=2, embedding_function=None,
                          max_distance=None):
    """Same result shape as the keyword search, plus the distance of each hit."""
    try:
        sections = _sections(Path(path).read_text())
        collection = _collection(path, sections, embedding_function)
    except OSError as error:
        return {"error": f"could not read runbook: {error}"}
    limit = MAX_DISTANCE if max_distance is None else max_distance
    found = collection.query(query_texts=[query], n_results=min(top, len(sections)))
    hits = []
    for meta, distance in zip(found["metadatas"][0], found["distances"][0]):
        if distance <= limit:
            hits.append({"title": meta["title"], "text": meta["text"],
                         "distance": round(distance, 3)})
    return {"query": query, "search": "vector", "sections": hits}
