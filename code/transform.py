"""TRANSFORM: clean descriptions, pull out ingredients, categorize, build one row per product."""
import html
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CATEGORY_CSV = ROOT / "data" / "ingredient_categories.csv"

ITEM = r"[A-Za-z0-9][A-Za-z0-9 \-\(\)/\.%'\*&]{1,50}"
LIST_RUN = re.compile(rf"(?:{ITEM}, ){{7,}}{ITEM}")


def clean_html(raw):
    """Turn messy body_html into plain text with newlines kept between blocks."""
    if not isinstance(raw, str):
        return ""
    text = re.sub(r"<\s*(br|/p|/li|/div|/h\d|/ul|/ol|/nav|/section|/header|/footer|/tr|/td|/button|/a)[^>]*>", "\n", raw, flags=re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    text = html.unescape(text).replace("\xa0", " ")
    text = re.sub(r"[ \t]+", " ", text)
    return text.strip()


def extract_ingredients(raw_html):
    """Find the full ingredient list in a product page (or description).
    A real list is a run of 8-120 short, comma-separated items. Lists that come right
    after the word 'Ingredients' are preferred. Returns '' if none found."""
    if not isinstance(raw_html, str) or not raw_html:
        return ""
    text = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", raw_html, flags=re.S | re.I)
    text = clean_html(text)
    text = re.sub(r",[ \t]*\n[ \t]*", ", ", text)  # a list wrapped onto a new line stays one list
    text = re.sub(r"[ \t]+", " ", text)  # newlines stay: they mark block boundaries
    best, best_key = "", (-1, -1)
    for m in LIST_RUN.finditer(text):
        items = [i.strip() for i in m.group(0).split(",")]
        n = len(items)
        words = sum(len(i.split()) for i in items) / n
        wordy = sum(1 for i in items if len(re.findall(r"[A-Za-z]", i)) >= 3) / n
        if not (8 <= n <= 120 and words <= 4 and wordy >= 0.9):
            continue
        near_label = "ingredient" in text[max(0, m.start() - 120): m.end() - len(m.group(0)) + len(items[0]) + 1].lower()
        key = (1 if near_label else 0, n)
        if key > best_key:
            candidate = m.group(0)
            # the first item may have picked up text before the list, e.g. 'Ingredients Aqua'
            first = items[0]
            low = first.lower()
            if "ingredients" in low:
                cut = low.rindex("ingredients") + len("ingredients")
                candidate = candidate[candidate.index(first) + cut:]
            elif len(first.split()) > 3:
                candidate = candidate.replace(first, " ".join(first.split()[-2:]), 1)
            best, best_key = candidate.strip(" :-"), key
    return best


def split_ingredients(text):
    """'Water (Aqua), Shea Butter*, ...' -> ['water', 'shea butter', ...]"""
    if not text:
        return []
    text = text.lower()
    text = re.split(r"may contain|\+/-", text)[0]
    text = re.sub(r"\([^)]*\)", "", text)
    text = re.sub(r"\[[^\]]*\]", "", text)
    cleaned = []
    for part in re.split(r"[,;•]", text):
        part = re.sub(r"\b(organic|certified)\b", "", part)
        part = re.sub(r"[*†]", "", part)
        part = re.sub(r"^\s*and\s+", "", part)
        part = re.sub(r"\s+", " ", part).strip(" .-:")
        if part and len(part) < 60:
            cleaned.append(part)
    return cleaned


def rule_category(ingredient):
    """Fallback for ingredients not in the CSV: guess a category from word patterns."""
    i = ingredient
    if re.search(r"(cone|siloxane|methicone)\b", i):
        return "silicone"
    if "protein" in i or "amino acid" in i or "keratin" in i:
        return "protein"
    if "butter" in i:
        return "butter"
    if re.search(r"\boil\b", i):
        return "oil"
    if re.search(r"extract|juice|leaf|flower|root|seed|powder", i):
        return "botanical"
    if "fragrance" in i or "parfum" in i:
        return "fragrance"
    if re.search(r"sulfate|betaine|glucoside", i):
        return "surfactant"
    if re.search(r"paraben|benzoate|sorbate", i):
        return "preservative"
    return "other"


def build_products(raw_products):
    """One row per product with simple cleaned columns."""
    df = pd.DataFrame(raw_products)
    df["price"] = df["variants"].apply(
        lambda v: min(float(x["price"]) for x in v if x.get("price")) if v else None
    )
    df["tags"] = df["tags"].apply(lambda t: ", ".join(t) if isinstance(t, list) else str(t))
    source = df["page_html"] if "page_html" in df.columns else df["body_html"]
    df["ingredients_raw"] = source.apply(extract_ingredients)
    df["ingredient_list"] = df["ingredients_raw"].apply(split_ingredients)
    df["n_ingredients"] = df["ingredient_list"].apply(len)
    df["ingredients_clean"] = df["ingredient_list"].apply(lambda xs: ", ".join(xs))
    df = df.rename(columns={"id": "product_id"})
    keep = [
        "product_id", "brand", "title", "product_type", "tags", "price",
        "n_ingredients", "ingredients_clean", "ingredient_list",
    ]
    return df[keep]


def build_ingredient_table(products):
    """Long format: one row per (product, ingredient) with its category."""
    long_df = products[["product_id", "ingredient_list"]].explode("ingredient_list")
    long_df = long_df.dropna(subset=["ingredient_list"]).rename(
        columns={"ingredient_list": "ingredient"}
    )
    categories = pd.read_csv(CATEGORY_CSV)
    long_df = long_df.merge(categories, on="ingredient", how="left")
    missing = long_df["category"].isna()
    long_df.loc[missing, "category"] = long_df.loc[missing, "ingredient"].apply(rule_category)
    return long_df


def add_category_columns(products, long_df):
    """Pivot category counts back onto the product table and add share columns."""
    counts = long_df.pivot_table(
        index="product_id", columns="category", values="ingredient",
        aggfunc="count", fill_value=0,
    ).add_prefix("n_")
    out = products.merge(counts, on="product_id", how="left")
    n_cols = [c for c in out.columns if c.startswith("n_") and c != "n_ingredients"]
    out[n_cols] = out[n_cols].fillna(0).astype(int)
    for col in n_cols:
        out["pct_" + col[2:]] = (out[col] / out["n_ingredients"]).where(out["n_ingredients"] > 0)
    for col in ["humectant", "oil", "butter", "protein"]:
        if "pct_" + col not in out.columns:
            out["pct_" + col] = None
    out["moisture_share"] = out[["pct_humectant", "pct_oil", "pct_butter"]].fillna(0).sum(axis=1)
    out["protein_share"] = out["pct_protein"].fillna(0)
    return out


def top_unmatched(long_df, n=25):
    """Most common ingredients that fell into 'other' - add these to the CSV to improve it."""
    return long_df[long_df["category"] == "other"]["ingredient"].value_counts().head(n)


def transform(raw_products):
    products = build_products(raw_products)
    long_df = build_ingredient_table(products)
    final = add_category_columns(products, long_df)
    return final.drop(columns=["ingredient_list"]), long_df