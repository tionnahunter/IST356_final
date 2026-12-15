# Haircare Ingredient Explorer

## Description
A data pipeline that downloads product data from two haircare brands (Cécred and Design Essentials),
pulls the ingredient list out of each product description, categorizes every ingredient
(humectant, oil, butter, protein, silicone, ...), and shows the results in a Streamlit dashboard.
You can compare brands and filter products by ingredients you want or want to avoid.

## Install and run
```
pip install -r requirements.txt     # pandas, requests, streamlit, plotly, pytest
python code/main.py                 # extract -> transform -> load (writes data/products_clean.csv)
streamlit run code/dashboard.py     # open the dashboard
pytest tests                        # run tests
```

## Data sources
- `https://cecred.com/products.json` (Shopify product feed, fetched with `requests`, cached in `cache/`)
- `https://designessentials.com/products.json` (same)
- `data/ingredient_categories.csv` (my own ingredient -> category mapping)

## Technique choices (explain these in the demo video)
- **requests, not Playwright:** both sites expose clean JSON, which is faster and more stable than scraping HTML.
- **Caching:** each URL is saved to `cache/` so re-runs are fast and don't hit the sites repeatedly.
- **pandas:** `apply` + regex to clean HTML, `explode` to one row per ingredient, `merge` with my category CSV, `pivot_table` for category counts.
- **Streamlit + Plotly:** filters plus two charts.
- **pytest:** tests for parsing, cleaning, and the cache.

## AI use statement
I used Claude to plan the project, to review my source-check script
(I wrote it), and to guide me on the pipeline code in extract.py, transform.py, load.py, main.py,
dashboard.py and the tests. I reviewed it and ran it. Some things I need to change was the color gerenation in the first fig, Cecred products not parsing an ingredient list, and the amount of "other" listed in average ingredients. AI helped me fix these issues.