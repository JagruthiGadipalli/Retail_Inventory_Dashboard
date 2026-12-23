"""Recompute the dashboard KPIs from the raw CSV and generate charts."""
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
CSV = ROOT / "data" / "retail_store_inventory.csv"
IMG = ROOT / "images"
COLOR = "#1F77B4"

def load() -> pd.DataFrame:
    df = pd.read_csv(CSV, parse_dates=["Date"])
    df["Revenue"] = df["Units Sold"] * df["Price"] * (1 - df["Discount"] / 100)
    df["Sell-Through"] = df["Units Sold"] / df["Inventory Level"]
    df["Abs Forecast Error"] = (df["Units Sold"] - df["Demand Forecast"]).abs()
    df["Month"] = df["Date"].dt.to_period("M").dt.to_timestamp()
    # Same thresholds as the Excel 'Stock Status' column
    df["Stock Status"] = pd.cut(
        df["Sell-Through"], [-1, 0.25, 0.75, 0.9999999, 10],
        labels=["Overstock", "Healthy", "Low Stock", "Sold Out"], right=False)
    return df

def kpis(df):
    sold = df["Units Sold"].sum()
    return {
        "Total Revenue": df["Revenue"].sum(),
        "Units Sold": sold,
        "Sell-Through %": sold / df["Inventory Level"].sum(),
        "Order Coverage %": df["Units Ordered"].sum() / sold,
        "Forecast Error": df["Abs Forecast Error"].sum() / sold,
        "Forecast Bias": (df["Demand Forecast"].sum() - sold) / sold,
    }

def save(fig, name):
    fig.tight_layout(); fig.savefig(IMG / name, dpi=130); plt.close(fig)

def main():
    df = load()
    for k, v in kpis(df).items():
        print(f"{k}: {v:,.4f}" if "%" in k or "Error" in k or "Bias" in k else f"{k}: {v:,.0f}")

    m = df.groupby("Month")[["Units Sold", "Units Ordered"]].sum()
    fig, ax = plt.subplots(figsize=(8, 4))
    m.plot(ax=ax); ax.set_title("Units Sold vs Units Ordered by Month"); ax.set_xlabel("")
    save(fig, "monthly_sold_vs_ordered.png")

    fig, ax = plt.subplots(figsize=(7, 4))
    (df.groupby("Category")["Revenue"].sum().sort_values() / 1e6).plot.barh(ax=ax, color=COLOR)
    ax.set_title("Revenue by Category (millions)"); ax.set_ylabel("")
    save(fig, "revenue_by_category.png")

    fig, ax = plt.subplots(figsize=(7, 4))
    df["Stock Status"].value_counts().reindex(["Overstock", "Healthy", "Low Stock", "Sold Out"]).plot.bar(ax=ax, color=COLOR)
    ax.set_title("Stock Status (store-product-days)"); ax.set_xlabel("")
    save(fig, "stock_status.png")

    fig, ax = plt.subplots(figsize=(7, 4))
    (df.groupby("Region")["Revenue"].sum() / 1e6).plot.bar(ax=ax, color=COLOR)
    ax.set_title("Revenue by Region (millions)"); ax.set_xlabel("")
    save(fig, "revenue_by_region.png")

if __name__ == "__main__":
    main()
