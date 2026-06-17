"""Clean and validate raw retail data."""

import pandas as pd


def clean_data(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df = _standardize_columns(df)
    df = _fix_dtypes(df)
    df = _handle_missing(df)
    df = _remove_duplicates(df)
    df = _validate_ranges(df)
    return df.reset_index(drop=True)


def _standardize_columns(df: pd.DataFrame) -> pd.DataFrame:
    df.columns = (
        df.columns.str.strip()
        .str.lower()
        .str.replace(r"[\s\-]+", "_", regex=True)
        .str.replace(r"[^\w]", "", regex=True)
    )
    rename_map = {
        "subcategory": "sub_category",
        "sub_category": "sub_category",
        "row_id": "row_id",
        "order_id": "order_id",
        "order_date": "order_date",
        "ship_date": "ship_date",
        "ship_mode": "ship_mode",
        "customer_id": "customer_id",
        "customer_name": "customer_name",
        "postal_code": "postal_code",
        "product_id": "product_id",
        "product_name": "product_name",
    }
    existing = {k: v for k, v in rename_map.items() if k in df.columns}
    df = df.rename(columns=existing)
    return df


def _fix_dtypes(df: pd.DataFrame) -> pd.DataFrame:
    for col in ("order_date", "ship_date"):
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce")

    for col in ("sales", "profit", "discount"):
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    if "quantity" in df.columns:
        df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce").astype("Int64")

    if "postal_code" in df.columns:
        df["postal_code"] = df["postal_code"].astype(str).str.strip()

    return df


def _handle_missing(df: pd.DataFrame) -> pd.DataFrame:
    required = ["order_id", "order_date", "sales", "profit"]
    before = len(df)
    df = df.dropna(subset=[c for c in required if c in df.columns])
    dropped = before - len(df)
    if dropped:
        print(f"  [clean] Dropped {dropped} rows with missing required fields.")

    if "discount" in df.columns:
        df["discount"] = df["discount"].fillna(0.0)
    if "quantity" in df.columns:
        df["quantity"] = df["quantity"].fillna(1)

    return df


def _remove_duplicates(df: pd.DataFrame) -> pd.DataFrame:
    subset = [c for c in ("order_id", "product_id") if c in df.columns]
    if subset:
        before = len(df)
        df = df.drop_duplicates(subset=subset, keep="first")
        removed = before - len(df)
        if removed:
            print(f"  [clean] Removed {removed} duplicate rows.")
    return df


def _validate_ranges(df: pd.DataFrame) -> pd.DataFrame:
    if "discount" in df.columns:
        df["discount"] = df["discount"].clip(0, 1)
    if "quantity" in df.columns:
        df["quantity"] = df["quantity"].clip(lower=1)
    if "sales" in df.columns:
        df = df[df["sales"] > 0]
    return df
