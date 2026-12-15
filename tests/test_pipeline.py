import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "code"))

import extract
import transform


def test_extract_ingredients_finds_list():
    html_text = "<p>Great curls.</p><p><strong>Ingredients:</strong> Water, Shea Butter, Glycerin.</p><p>Directions: apply.</p>"
    assert transform.extract_ingredients(html_text) == "Water, Shea Butter, Glycerin."


def test_extract_ingredients_returns_empty_when_missing():
    assert transform.extract_ingredients("<p>No list here</p>") == ""


def test_split_ingredients_cleans_text():
    result = transform.split_ingredients("Water (Aqua), Organic Shea Butter*, Glycerin.")
    assert result == ["water", "shea butter", "glycerin"]


def test_rule_category_fallback():
    assert transform.rule_category("hydrolyzed baobab protein") == "protein"
    assert transform.rule_category("babassu seed oil") == "oil"


def test_cached_get_json_only_hits_network_once(tmp_path, monkeypatch):
    calls = {"n": 0}

    class FakeResponse:
        def raise_for_status(self): pass
        def json(self): return {"products": []}

    def fake_get(*args, **kwargs):
        calls["n"] += 1
        return FakeResponse()

    monkeypatch.setattr(extract, "CACHE_DIR", tmp_path)
    monkeypatch.setattr(extract.requests, "get", fake_get)
    monkeypatch.setattr(extract.time, "sleep", lambda s: None)
    extract.cached_get_json("https://example.com/products.json", params={"page": 1})
    extract.cached_get_json("https://example.com/products.json", params={"page": 1})
    assert calls["n"] == 1