"""LOAD: save the cleaned tables for the dashboard."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"


def save_outputs(products, long_df):
    DATA_DIR.mkdir(exist_ok=True)
    products.to_csv(DATA_DIR / "products_clean.csv", index=False)
    long_df.to_csv(DATA_DIR / "ingredients_long.csv", index=False)
    try:
        products.to_parquet(DATA_DIR / "products_clean.parquet", index=False)
    except ImportError:
        print("pyarrow not installed - skipped parquet, CSV was saved")
    print(f"Saved {len(products)} products and {len(long_df)} ingredient rows to {DATA_DIR}")