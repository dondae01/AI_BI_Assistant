"""Data ingestion: download public Superstore dataset or generate synthetic fallback."""

import io
import os
import random

import numpy as np
import pandas as pd
import requests

RAW_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "data", "raw")

_PUBLIC_URLS = [
    "https://raw.githubusercontent.com/nickmcguire/superstore-analysis/main/Superstore.csv",
    "https://raw.githubusercontent.com/dsalamancaMS/Superstore/main/Sample%20-%20Superstore.csv",
]

_LOCAL_FILENAME = "superstore_raw.csv"


def load_data() -> pd.DataFrame:
    """Return a DataFrame from disk cache, public download, or synthetic generator."""
    local_path = os.path.join(RAW_DIR, _LOCAL_FILENAME)
    os.makedirs(RAW_DIR, exist_ok=True)

    if os.path.exists(local_path):
        return pd.read_csv(local_path, encoding="latin-1")

    for url in _PUBLIC_URLS:
        df = _try_download(url)
        if df is not None:
            df.to_csv(local_path, index=False)
            return df

    df = generate_synthetic_data()
    df.to_csv(local_path, index=False)
    return df


def _try_download(url: str) -> pd.DataFrame | None:
    try:
        resp = requests.get(url, timeout=15)
        resp.raise_for_status()
        for enc in ("utf-8", "latin-1"):
            try:
                return pd.read_csv(io.StringIO(resp.content.decode(enc)))
            except UnicodeDecodeError:
                continue
    except Exception:
        return None
    return None


def generate_synthetic_data(n_orders: int = 9000, seed: int = 42) -> pd.DataFrame:
    """Generate realistic Superstore-style retail data."""
    rng = random.Random(seed)
    np_rng = np.random.default_rng(seed)

    categories = {
        "Technology": {
            "subcategories": ["Phones", "Accessories", "Machines", "Copiers"],
            "base_margin": 0.18,
            "avg_price": 350,
        },
        "Furniture": {
            "subcategories": ["Chairs", "Tables", "Bookcases", "Furnishings"],
            "base_margin": 0.08,
            "avg_price": 280,
        },
        "Office Supplies": {
            "subcategories": ["Storage", "Binders", "Paper", "Labels", "Fasteners", "Supplies", "Envelopes", "Art"],
            "base_margin": 0.22,
            "avg_price": 45,
        },
    }

    regions = ["West", "East", "Central", "South"]
    segments = ["Consumer", "Corporate", "Home Office"]
    states_by_region = {
        "West": ["California", "Washington", "Oregon", "Nevada", "Arizona"],
        "East": ["New York", "Pennsylvania", "Virginia", "Florida", "Massachusetts"],
        "Central": ["Texas", "Illinois", "Ohio", "Michigan", "Wisconsin"],
        "South": ["Georgia", "North Carolina", "Tennessee", "Alabama", "Louisiana"],
    }
    segment_weights = [0.52, 0.31, 0.17]

    # Build product catalog
    products = []
    pid = 1
    for cat, meta in categories.items():
        for sub in meta["subcategories"]:
            n = rng.randint(8, 18)
            for i in range(n):
                products.append(
                    {
                        "product_id": f"PROD-{pid:04d}",
                        "product_name": f"{sub} {_product_adj(rng)} {i + 1}",
                        "category": cat,
                        "sub_category": sub,
                        "base_price": meta["avg_price"] * np_rng.lognormal(0, 0.6),
                        "base_margin": meta["base_margin"] + np_rng.normal(0, 0.04),
                    }
                )
                pid += 1

    rows = []
    order_counter = 1
    customer_ids = [f"CUST-{i:05d}" for i in range(1, 801)]
    customer_names = [f"Customer {_random_name(rng)}" for _ in customer_ids]
    customer_map = dict(zip(customer_ids, customer_names))

    for _ in range(n_orders):
        # Weighted date toward Q4 (seasonality)
        year = rng.choices([2021, 2022, 2023, 2024], weights=[0.20, 0.25, 0.28, 0.27])[0]
        month = rng.choices(range(1, 13), weights=[6, 5, 8, 6, 7, 8, 7, 8, 9, 10, 12, 14])[0]
        day = rng.randint(1, 28)
        order_date = f"{year}-{month:02d}-{day:02d}"
        ship_date_delta = rng.randint(2, 7)

        region = rng.choice(regions)
        state = rng.choice(states_by_region[region])
        city = f"{state} City {rng.randint(1, 5)}"
        segment = rng.choices(segments, weights=segment_weights)[0]
        customer_id = rng.choice(customer_ids)

        product = rng.choice(products)
        quantity = rng.randint(1, 8)
        discount = rng.choices([0, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5], weights=[40, 20, 15, 12, 7, 4, 2])[0]

        base_price = float(product["base_price"])
        sales = base_price * quantity * (1 - discount)
        # Discount degrades margin; high discounts can make profit negative
        margin = float(product["base_margin"]) - discount * 1.2
        profit = sales * margin

        rows.append(
            {
                "Row ID": order_counter,
                "Order ID": f"CA-{year}-{order_counter:06d}",
                "Order Date": order_date,
                "Ship Date": _add_days(order_date, ship_date_delta),
                "Ship Mode": rng.choices(
                    ["Standard Class", "Second Class", "First Class", "Same Day"],
                    weights=[60, 20, 15, 5],
                )[0],
                "Customer ID": customer_id,
                "Customer Name": customer_map[customer_id],
                "Segment": segment,
                "Country": "United States",
                "City": city,
                "State": state,
                "Postal Code": str(rng.randint(10000, 99999)),
                "Region": region,
                "Product ID": product["product_id"],
                "Category": product["category"],
                "Sub-Category": product["sub_category"],
                "Product Name": product["product_name"],
                "Sales": round(sales, 2),
                "Quantity": quantity,
                "Discount": discount,
                "Profit": round(profit, 2),
            }
        )
        order_counter += 1

    return pd.DataFrame(rows)


def _product_adj(rng: random.Random) -> str:
    adjs = ["Pro", "Plus", "Elite", "Standard", "Premium", "Basic", "Advanced", "Compact"]
    return rng.choice(adjs)


def _random_name(rng: random.Random) -> str:
    first = ["James", "Mary", "John", "Patricia", "Robert", "Jennifer", "Michael", "Linda",
             "William", "Barbara", "David", "Susan", "Richard", "Jessica", "Thomas", "Sarah"]
    last = ["Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis",
            "Wilson", "Taylor", "Anderson", "Moore", "Jackson", "Martin", "Lee", "White"]
    return f"{rng.choice(first)} {rng.choice(last)}"


def _add_days(date_str: str, days: int) -> str:
    from datetime import datetime, timedelta
    dt = datetime.strptime(date_str, "%Y-%m-%d") + timedelta(days=days)
    return dt.strftime("%Y-%m-%d")
