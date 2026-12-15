"""Dashboard: streamlit run code/dashboard.py"""
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

DATA = Path(__file__).resolve().parent.parent / "data" / "products_clean.csv"

st.set_page_config(page_title="Haircare Ingredient Explorer", layout="wide")
st.title("Haircare Ingredient Explorer")
st.caption("Compare products from Cécred and Design Essentials by what's in them.")


@st.cache_data
def load_data():
    return pd.read_csv(DATA)


df = load_data()
df = df[df["n_ingredients"] > 0].copy()  # only products where we found ingredients
df["ingredients_clean"] = df["ingredients_clean"].fillna("")
df["product_type"] = df["product_type"].fillna("unknown").replace("", "unknown")

st.sidebar.header("Filters")
group = st.sidebar.radio("Compare by", ["brand", "product_type"])
brands = st.sidebar.multiselect("Brand", sorted(df["brand"].unique()), default=sorted(df["brand"].unique()))
types = st.sidebar.multiselect("Product type", sorted(df["product_type"].unique()))
want = st.sidebar.text_input("Must contain ingredient", placeholder="e.g. shea butter")
avoid = st.sidebar.text_input("Must NOT contain ingredient", placeholder="e.g. sulfate")

view = df[df["brand"].isin(brands)]
if types:
    view = view[view["product_type"].isin(types)]
if want:
    view = view[view["ingredients_clean"].str.contains(want.lower(), regex=False)]
if avoid:
    view = view[~view["ingredients_clean"].str.contains(avoid.lower(), regex=False)]

st.write(f"**{len(view)}** products match")

if view.empty:
    st.info("No products match these filters.")
else:
    pct_cols = [c for c in view.columns if c.startswith("pct_")]
    avg = view.groupby(group)[pct_cols].mean().reset_index()
    long = avg.melt(id_vars=group, var_name="category", value_name="share")
    long["category"] = long["category"].str.replace("pct_", "", regex=False)
    col1, col2 = st.columns(2)
    with col1:
        fig1 = px.bar(long, x=group, y="share", color="category",
              color_discrete_sequence=px.colors.qualitative.Dark24,
              title=f"Average ingredient mix by {group}", labels={"share": "share of ingredients"})
        st.plotly_chart(fig1, use_container_width=True)
    with col2:
        fig2 = px.scatter(view, x="moisture_share", y="protein_share", color="brand",
                          hover_name="title", title="Moisture vs protein balance")
        st.plotly_chart(fig2, use_container_width=True)
    st.dataframe(view[["brand", "title", "product_type", "price", "n_ingredients", "ingredients_clean"]],
                 use_container_width=True)