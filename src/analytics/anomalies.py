"""Statistical anomaly detection on order and product data."""

import numpy as np
import pandas as pd


def detect_anomalies(df: pd.DataFrame) -> dict:
    return {
        "order_value_outliers": _order_value_outliers(df),
        "monthly_revenue_spikes": _monthly_anomalies(df),
        "negative_margin_products": _negative_margin_products(df),
        "discount_abuse": _discount_abuse(df),
    }


def _order_value_outliers(df: pd.DataFrame, n: int = 20) -> list[dict]:
    """IQR method on per-order total sales."""
    if "order_id" not in df.columns:
        return []
    order_sales = df.groupby("order_id")["sales"].sum()
    q1, q3 = order_sales.quantile(0.25), order_sales.quantile(0.75)
    iqr = q3 - q1
    upper = q3 + 1.5 * iqr
    lower = q1 - 1.5 * iqr
    outliers = order_sales[(order_sales > upper) | (order_sales < lower)]
    result = []
    for oid, val in outliers.nlargest(n).items():
        rows = df[df["order_id"] == oid]
        result.append(
            {
                "order_id": oid,
                "total_sales": round(float(val), 2),
                "order_date": str(rows["order_date"].iloc[0].date()) if "order_date" in rows.columns else "",
                "customer": rows["customer_name"].iloc[0] if "customer_name" in rows.columns else "",
                "items": int(len(rows)),
                "direction": "high" if val > upper else "low",
            }
        )
    return result


def _monthly_anomalies(df: pd.DataFrame) -> list[dict]:
    """Flag months where revenue deviates >2σ from rolling 3-month mean."""
    if "order_yearmonth" not in df.columns:
        return []
    monthly = (
        df.groupby("order_yearmonth")["sales"]
        .sum()
        .reset_index()
        .sort_values("order_yearmonth")
        .rename(columns={"sales": "revenue"})
    )
    monthly["rolling_mean"] = monthly["revenue"].rolling(3, min_periods=1).mean()
    monthly["rolling_std"] = monthly["revenue"].rolling(3, min_periods=2).std().fillna(0)
    monthly["z_score"] = monthly.apply(
        lambda r: (r["revenue"] - r["rolling_mean"]) / r["rolling_std"] if r["rolling_std"] > 0 else 0,
        axis=1,
    )
    flagged = monthly[monthly["z_score"].abs() > 2].copy()
    flagged["direction"] = flagged["z_score"].apply(lambda z: "spike" if z > 0 else "dip")
    return flagged.to_dict(orient="records")


def _negative_margin_products(df: pd.DataFrame, threshold: float = -0.05) -> list[dict]:
    """Products with aggregate profit margin below threshold."""
    if "product_name" not in df.columns:
        return []
    g = (
        df.groupby(["product_name", "category"])
        .agg(revenue=("sales", "sum"), profit=("profit", "sum"))
        .reset_index()
    )
    g = g[g["revenue"] > 50]
    g["margin"] = g["profit"] / g["revenue"]
    bad = g[g["margin"] < threshold].sort_values("margin")
    return bad.to_dict(orient="records")


def _discount_abuse(df: pd.DataFrame, discount_threshold: float = 0.3) -> list[dict]:
    """Orders with deep discounts that produced negative profit."""
    if "discount" not in df.columns:
        return []
    mask = (df["discount"] >= discount_threshold) & (df["profit"] < 0)
    subset = df[mask].copy()
    if subset.empty:
        return []
    agg = (
        subset.groupby("order_id")
        .agg(
            total_discount_sales=("sales", "sum"),
            total_loss=("profit", "sum"),
            avg_discount=("discount", "mean"),
            items=("order_id", "count"),
        )
        .reset_index()
        .sort_values("total_loss")
        .head(20)
    )
    return agg.to_dict(orient="records")
