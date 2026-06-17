"""Compute business KPIs and breakdowns from the processed DataFrame."""

import pandas as pd


def compute_metrics(df: pd.DataFrame) -> dict:
    total_revenue = float(df["sales"].sum())
    total_profit = float(df["profit"].sum())
    total_orders = int(df["order_id"].nunique()) if "order_id" in df.columns else len(df)
    total_customers = int(df["customer_id"].nunique()) if "customer_id" in df.columns else 0
    avg_order_value = total_revenue / total_orders if total_orders else 0.0
    profit_margin = total_profit / total_revenue if total_revenue else 0.0

    return {
        "summary": {
            "total_revenue": total_revenue,
            "total_profit": total_profit,
            "profit_margin": profit_margin,
            "total_orders": total_orders,
            "total_customers": total_customers,
            "avg_order_value": avg_order_value,
        },
        "by_category": _group(df, "category"),
        "by_region": _group(df, "region") if "region" in df.columns else {},
        "by_segment": _group(df, "segment") if "segment" in df.columns else {},
        "monthly_trend": _monthly_trend(df),
        "top_products_revenue": _top_products(df, by="sales"),
        "top_products_profit": _top_products(df, by="profit"),
        "bottom_products_margin": _bottom_margin_products(df),
        "yoy_growth": _yoy_growth(df),
    }


def _group(df: pd.DataFrame, col: str) -> dict:
    if col not in df.columns:
        return {}
    g = (
        df.groupby(col)
        .agg(revenue=("sales", "sum"), profit=("profit", "sum"), orders=("order_id", "nunique"))
        .reset_index()
    )
    g["margin"] = g["profit"] / g["revenue"]
    return g.to_dict(orient="records")


def _monthly_trend(df: pd.DataFrame) -> list[dict]:
    if "order_yearmonth" not in df.columns:
        return []
    g = (
        df.groupby("order_yearmonth")
        .agg(revenue=("sales", "sum"), profit=("profit", "sum"), orders=("order_id", "nunique"))
        .reset_index()
        .sort_values("order_yearmonth")
    )
    g["margin"] = g["profit"] / g["revenue"]
    return g.to_dict(orient="records")


def _top_products(df: pd.DataFrame, by: str, n: int = 10) -> list[dict]:
    if "product_name" not in df.columns:
        return []
    g = (
        df.groupby("product_name")
        .agg(revenue=("sales", "sum"), profit=("profit", "sum"), quantity=("quantity", "sum"))
        .reset_index()
        .nlargest(n, by if by == "revenue" else "profit")
    )
    return g.to_dict(orient="records")


def _bottom_margin_products(df: pd.DataFrame, n: int = 10) -> list[dict]:
    if "product_name" not in df.columns:
        return []
    g = (
        df.groupby("product_name")
        .agg(revenue=("sales", "sum"), profit=("profit", "sum"))
        .reset_index()
    )
    g = g[g["revenue"] > 100]  # ignore tiny revenue products
    g["margin"] = g["profit"] / g["revenue"]
    return g.nsmallest(n, "margin").to_dict(orient="records")


def _yoy_growth(df: pd.DataFrame) -> dict:
    if "order_year" not in df.columns:
        return {}
    g = (
        df.groupby("order_year")
        .agg(revenue=("sales", "sum"), profit=("profit", "sum"))
        .reset_index()
        .sort_values("order_year")
    )
    results = {}
    rows = g.to_dict(orient="records")
    for i, row in enumerate(rows):
        yr = int(row["order_year"])
        if i == 0:
            results[yr] = {"revenue": row["revenue"], "profit": row["profit"], "revenue_growth": None, "profit_growth": None}
        else:
            prev = rows[i - 1]
            rev_growth = (row["revenue"] - prev["revenue"]) / prev["revenue"] if prev["revenue"] else None
            pft_growth = (row["profit"] - prev["profit"]) / abs(prev["profit"]) if prev["profit"] else None
            results[yr] = {
                "revenue": row["revenue"],
                "profit": row["profit"],
                "revenue_growth": rev_growth,
                "profit_growth": pft_growth,
            }
    return results
