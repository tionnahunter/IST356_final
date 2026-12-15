"""Run the whole pipeline: python code/main.py"""
from extract import extract_all
from transform import transform, top_unmatched
from load import save_outputs


def main():
    raw = extract_all()
    if not raw:
        raise SystemExit("No products downloaded - check your internet connection / site URLs.")
    products, long_df = transform(raw)
    with_ing = (products["n_ingredients"] > 0).sum()
    print(f"{with_ing} of {len(products)} products have a parsable ingredient list")
    print(products.groupby("brand")["n_ingredients"].apply(lambda x: (x > 0).sum()).to_string())
    print("\nMost common ingredients still labeled 'other' (add to the CSV):")
    print(top_unmatched(long_df))
    save_outputs(products, long_df)


if __name__ == "__main__":
    main()