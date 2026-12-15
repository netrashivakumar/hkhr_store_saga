"""Vector search tests. The whole file is skipped when chromadb is not installed."""
import pytest

chromadb = pytest.importorskip("chromadb", reason="needs requirements-rag.txt")

SAMPLE = """# Runbook

## Payment failed over the limit
Orders above the limit fail on purpose.

## Order stuck after stock reserved
Check that payment-service is running, then retry.
"""


def _write(tmp_path):
    path = tmp_path / "runbook.md"
    path.write_text(SAMPLE)
    return path




class FakeEmbedding(chromadb.EmbeddingFunction):
    """Tiny offline embedder: counts a few topic words. No model download."""

    TOPICS = [("pay", "payment", "limit"), ("stuck", "waiting", "reserved"), ("stock",)]

    def __init__(self):
        pass

    def __call__(self, input):
        vectors = []
        for text in input:
            words = text.lower().split()
            vector = [sum(w.startswith(t) for w in words for t in topic) + 0.01
                      for topic in self.TOPICS]
            vectors.append(vector)
        return vectors

    @staticmethod
    def name():
        return "fake-topic-embedding"

    
    def get_config(self):
        return {}

    @staticmethod
    def build_from_config(config):
        return FakeEmbedding()


def test_vector_returns_the_closest_section(tmp_path):
    from tools.runbook_vector import search_runbook_vector
    result = search_runbook_vector("payment over the limit", path=_write(tmp_path),
                                   embedding_function=FakeEmbedding(), max_distance=1.0)
    assert result["search"] == "vector"
    assert result["sections"][0]["title"] == "Payment failed over the limit"
    assert "distance" in result["sections"][0]


def test_vector_cutoff_removes_far_sections(tmp_path):
    from tools.runbook_vector import search_runbook_vector
    # "stock" is about a different topic than both sections, so both are farther than 0.1
    result = search_runbook_vector("stock", path=_write(tmp_path),
                                   embedding_function=FakeEmbedding(), max_distance=0.1)
    assert result["sections"] == []
