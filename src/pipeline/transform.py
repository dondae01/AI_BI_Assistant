"""Add derived columns used by analytics and the dashboard."""

import pandas as pd


def transform_data(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    if "profit" in df.columns and "sales" in df.columns:
        df["profit_margin"] = df.apply(
            lambda r: r["profit"] / r["sales"] if r["sales"] != 0 else 0.0, axis=1
        )

    if "order_date" in df.columns:
        df["order_year"] = df["order_date"].dt.year
        df["order_month"] = df["order_date"].dt.month
        df["order_quarter"] = df["order_date"].dt.quarter
        df["order_yearmonth"] = df["order_date"].dt.to_period("M").astype(str)

    return df
