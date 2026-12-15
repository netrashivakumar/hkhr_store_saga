import os
import re
from pathlib import Path

RUNBOOK = Path(__file__).resolve().parent.parent / "runbook" / "runbook.md"

STOP_WORDS = {"the", "a", "an", "is", "of", "to", "and", "in", "it", "why", "did",
              "was", "what", "how", "for", "order", "this", "my", "after", "on"}


def _sections(text):
    """Split the runbook into (title, body) pairs at '## ' headings."""
    parts = re.split(r"^## ", text, flags=re.MULTILINE)
    sections = []
    for part in parts[1:]:
        title, _, body = part.partition("\n")
        sections.append((title.strip(), body.strip()))
    return sections


def _words(text):
    return set(re.findall(r"[a-z0-9_]+", text.lower()))


def search_runbook_keyword(query, path=RUNBOOK, top=2):
    """Keyword search: count the query words found in each section."""
    try:
        sections = _sections(Path(path).read_text())
    except OSError as error:
        return {"error": f"could not read runbook: {error}"}
    wanted = _words(query) - STOP_WORDS
    scored = []
    for title, body in sections:
        score = len(wanted & _words(body)) + 2 * len(wanted & _words(title))
        if score:
            scored.append((score, title, body))
    scored.sort(key=lambda item: -item[0])
    return {
        "query": query,
        "sections": [{"title": t, "text": b} for _, t, b in scored[:top]],
    }


def search_runbook(query, path=RUNBOOK, top=2):
    """Read-only: return the runbook sections that best match the query.

    Uses vector search (RAG with a vector database) when the libraries in
    requirements-rag.txt are installed. Falls back to keyword search when
    they are missing or when RUNBOOK_SEARCH=keyword is set.
    """
    if os.environ.get("RUNBOOK_SEARCH", "vector").lower() != "keyword":
        try:
            from tools.runbook_vector import search_runbook_vector
        except ImportError:
            pass  # libraries not installed: use keyword search
        else:
            return search_runbook_vector(query, path=path, top=top)
    return search_runbook_keyword(query, path=path, top=top)