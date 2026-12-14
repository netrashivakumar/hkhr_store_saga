import sys

from tools.runbook import search_runbook, search_runbook_keyword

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


def test_keyword_finds_the_matching_section(tmp_path):
    result = search_runbook_keyword("order stuck waiting for payment", path=_write(tmp_path))
    assert result["sections"][0]["title"] == "Order stuck after stock reserved"


def test_keyword_no_match_returns_nothing(tmp_path):
    assert search_runbook_keyword("banana", path=_write(tmp_path))["sections"] == []


def test_missing_file_returns_an_error(tmp_path):
    assert "error" in search_runbook_keyword("anything", path=tmp_path / "missing.md")
    assert "error" in search_runbook("anything", path=tmp_path / "missing.md")


def test_env_variable_forces_keyword_search(tmp_path, monkeypatch):
    monkeypatch.setenv("RUNBOOK_SEARCH", "keyword")
    result = search_runbook("order stuck waiting for payment", path=_write(tmp_path))
    assert result["sections"][0]["title"] == "Order stuck after stock reserved"
    assert "search" not in result  # the vector search adds this key


def test_falls_back_to_keyword_when_vector_libraries_are_missing(tmp_path, monkeypatch):
    monkeypatch.delenv("RUNBOOK_SEARCH", raising=False)
    monkeypatch.setitem(sys.modules, "tools.runbook_vector", None)  # makes the import fail
    result = search_runbook("order stuck waiting for payment", path=_write(tmp_path))
    assert result["sections"][0]["title"] == "Order stuck after stock reserved"
