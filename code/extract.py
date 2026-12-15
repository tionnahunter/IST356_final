"""EXTRACT: pull product data from Shopify-style /products.json feeds, with caching."""
import hashlib
import json
import re
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
CACHE_DIR = ROOT / "cache"
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; IST356-class-project)"}
SITES = {
    "cecred": "https://cecred.com",
    "design_essentials": "https://designessentials.com",
}


def cached_get_json(url, params=None):
    """Return JSON for a URL. If we already fetched it, read it from cache/ instead."""
    CACHE_DIR.mkdir(exist_ok=True)
    # Build the final URL (with query params) so different searches/pages get different files
    full_url = requests.Request("GET", url, params=params).prepare().url
    key = hashlib.md5(full_url.encode("utf-8")).hexdigest()
    cache_file = CACHE_DIR / f"{key}.json"

    if cache_file.exists():
        print(f"cache hit: {full_url}")
        return json.loads(cache_file.read_text(encoding="utf-8"))

    print(f"fetching:  {full_url}")
    response = requests.get(url, params=params, headers=HEADERS, timeout=15)
    response.raise_for_status()  # raise BEFORE saving so errors never get cached
    data = response.json()
    cache_file.write_text(json.dumps(data), encoding="utf-8")
    time.sleep(1)  # be polite to the site
    return data


SKIP_HANDLES = re.compile(r"bundle|kit|set|clone|candle|gift|duo|trio|collection|pack|bag", re.I)


def cached_get_text(url):
    """Same idea as cached_get_json, but for HTML pages (stored inside a .json wrapper)."""
    CACHE_DIR.mkdir(exist_ok=True)
    key = hashlib.md5(url.encode("utf-8")).hexdigest()
    cache_file = CACHE_DIR / f"{key}.json"
    if cache_file.exists():
        return json.loads(cache_file.read_text(encoding="utf-8"))["text"]
    print(f"fetching page: {url}")
    response = requests.get(url, headers=HEADERS, timeout=15)
    response.raise_for_status()
    cache_file.write_text(json.dumps({"text": response.text}), encoding="utf-8")
    time.sleep(1)
    return response.text


def add_product_pages(products, sites=None):
    """The feed has no full ingredient lists, so fetch each single product's page.
    Bundles/kits are skipped (they don't have one list). Failures are skipped, not fatal."""
    sites = sites or SITES
    for p in products:
        p["page_html"] = ""
        if SKIP_HANDLES.search(p.get("handle", "")):
            continue
        url = f"{sites[p['brand']]}/products/{p['handle']}"
        try:
            p["page_html"] = cached_get_text(url)
        except requests.RequestException as e:
            print(f"skipped {url}: {e}")
    return products


def fetch_brand_products(brand, base_url, max_pages=20):
    """Page through /products.json until a page comes back empty."""
    products = []
    for page in range(1, max_pages + 1):
        try:
            data = cached_get_json(
                f"{base_url}/products.json", params={"limit": 250, "page": page}
            )
        except (requests.RequestException, ValueError) as e:
            print(f"Stopping {brand} at page {page}: {e}")
            break
        page_products = data.get("products", [])
        if not page_products:
            break
        for p in page_products:
            p["brand"] = brand
        products.extend(page_products)
    return products


def extract_all(sites=None):
    """Return one list of raw product dicts from every site."""
    sites = sites or SITES
    all_products = []
    for brand, base_url in sites.items():
        brand_products = fetch_brand_products(brand, base_url)
        print(f"{brand}: {len(brand_products)} products")
        all_products.extend(brand_products)
    return add_product_pages(all_products, sites)