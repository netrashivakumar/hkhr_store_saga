"""Compare keyword search with vector search on the same questions.

Run from the agent-service folder:
    python evals/compare_search.py

Needs requirements-rag.txt for the vector column. The first vector run
downloads a small embedding model, so it needs internet once.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools.runbook import search_runbook_keyword  # noqa: E402

CASES = json.loads(Path(__file__).with_name("retrieval_cases.json").read_text())


def titles(result):
    return [s["title"] for s in result.get("sections", [])]


def score(search):
    top1 = top2 = rejected = 0
    answerable = sum(1 for c in CASES if c["expected"])
    unrelated = len(CASES) - answerable
    rows = []
    for case in CASES:
        result = search(case["question"])
        found = titles(result)
        expected = case["expected"]
        if expected is None:
            ok = not found
            rejected += ok
        else:
            top1 += bool(found) and found[0] == expected
            top2 += expected in found
        distances = [s.get("distance") for s in result.get("sections", [])]
        rows.append((case["question"], expected, found, distances))
    return {"top1": top1, "top2": top2, "answerable": answerable,
            "rejected": rejected, "unrelated": unrelated, "rows": rows}


def show(name, s):
    print(f"\n{name}")
    print(f"  right section first : {s['top1']}/{s['answerable']}")
    print(f"  right in top 2      : {s['top2']}/{s['answerable']}")
    print(f"  unrelated rejected  : {s['rejected']}/{s['unrelated']}")


if __name__ == "__main__":
    keyword = score(search_runbook_keyword)
    show("KEYWORD search", keyword)
    try:
        from tools.runbook_vector import search_runbook_vector
    except ImportError:
        print("\nVector search not installed: pip install -r requirements-rag.txt")
        sys.exit(0)
    vector = score(search_runbook_vector)
    show("VECTOR search", vector)
    print("\nMisses and distances (vector):")
    for question, expected, found, distances in vector["rows"]:
        right = expected is None and not found or (found and found[0] == expected)
        if not right:
            print(f"  Q: {question}\n     expected: {expected}\n     got: {found} {distances}")
