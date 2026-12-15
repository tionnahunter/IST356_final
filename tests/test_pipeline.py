import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "code"))

import extract
import transform

FULL = ("Aqua, Cetearyl Alcohol, Glycerin, Shea Butter, Hydrolyzed Keratin, Behentrimonium Chloride, "
        "Panthenol, Fragrance/Parfum, Phenoxyethanol, Citric Acid")


def test_extract_ingredients_finds_full_list_on_page():
    page = f"<script>var a = 1, 2, 3, 4, 5, 6, 7, 8, 9;</script><h3>Ingredients</h3><div>{FULL}.</div><p>Free shipping, returns, gifts.</p>"
    result = transform.extract_ingredients(page)
    assert result.startswith("Aqua, Cetearyl Alcohol")
    assert "Citric Acid" in result


def test_extract_ingredients_ignores_marketing_text():
    text = "<p>Formulated with natural ingredients that work together to reduce dryness, flaking, and irritation.</p>"
    assert transform.extract_ingredients(text) == ""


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