"""Generate a self-contained HTML business intelligence report."""

from __future__ import annotations

import base64
import io
import os
from pathlib import Path
from typing import TYPE_CHECKING

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd
import seaborn as sns
from jinja2 import Environment, FileSystemLoader

if TYPE_CHECKING:
    pass

OUTPUT_DIR = Path(__file__).parent.parent.parent / "output"
TEMPLATE_DIR = Path(__file__).parent / "templates"

sns.set_theme(style="whitegrid", palette="muted")
_COLORS = ["#2563EB", "#10B981", "#F59E0B", "#EF4444", "#8B5CF6", "#06B6D4"]


def generate_report(df: pd.DataFrame, metrics: dict, anomalies: dict, insights: dict) -> Path:
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    charts = {
        "revenue_profit_trend": _chart_revenue_profit_trend(metrics),
        "sales_by_category": _chart_by_dimension(metrics.get("by_category", []), "category", "Sales by Category"),
        "profit_by_region": _chart_by_dimension(metrics.get("by_region", []), "region", "Profit by Region", col="profit"),
        "discount_vs_profit": _chart_discount_scatter(df),
        "top_products": _chart_top_products(metrics),
    }

    env = Environment(loader=FileSystemLoader(str(TEMPLATE_DIR)), autoescape=True)
    template = env.get_template("report.html")

    html = template.render(
        metrics=metrics,
        anomalies=anomalies,
        insights=insights,
        charts=charts,
        summary=metrics.get("summary", {}),
        top_products=metrics.get("top_products_revenue", [])[:10],
    )

    out_path = OUTPUT_DIR / "report.html"
    out_path.write_text(html, encoding="utf-8")
    return out_path


def _fig_to_b64(fig: plt.Figure) -> str:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=150, bbox_inches="tight")
    plt.close(fig)
    buf.seek(0)
    return base64.b64encode(buf.read()).decode("utf-8")


def _chart_revenue_profit_trend(metrics: dict) -> str:
    trend = metrics.get("monthly_trend", [])
    if not trend:
        return ""
    df = pd.DataFrame(trend).tail(24)
    fig, ax1 = plt.subplots(figsize=(10, 4))
    ax2 = ax1.twinx()
    ax1.fill_between(df["order_yearmonth"], df["revenue"], alpha=0.3, color=_COLORS[0])
    ax1.plot(df["order_yearmonth"], df["revenue"], color=_COLORS[0], linewidth=2, label="Revenue")
    ax2.plot(df["order_yearmonth"], df["profit"], color=_COLORS[1], linewidth=2, linestyle="--", label="Profit")
    ax1.set_xlabel("Month")
    ax1.set_ylabel("Revenue ($)", color=_COLORS[0])
    ax2.set_ylabel("Profit ($)", color=_COLORS[1])
    ax1.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"${x:,.0f}"))
    ax2.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"${x:,.0f}"))
    step = max(1, len(df) // 8)
    ax1.set_xticks(df["order_yearmonth"].iloc[::step].tolist())
    ax1.set_xticklabels(df["order_yearmonth"].iloc[::step].tolist(), rotation=45, ha="right")
    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper left")
    ax1.set_title("Monthly Revenue & Profit Trend", fontsize=13, fontweight="bold")
    fig.tight_layout()
    return _fig_to_b64(fig)


def _chart_by_dimension(rows: list[dict], label_col: str, title: str, col: str = "revenue") -> str:
    if not rows:
        return ""
    df = pd.DataFrame(rows).sort_values(col, ascending=False)
    fig, ax = plt.subplots(figsize=(7, 4))
    colors = _COLORS[:len(df)]
    ax.bar(df[label_col], df[col], color=colors, edgecolor="white", linewidth=0.5)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"${x:,.0f}"))
    ax.set_title(title, fontsize=13, fontweight="bold")
    ax.set_xlabel("")
    ax.set_ylabel("$ Value")
    for bar in ax.patches:
        ax.annotate(
            f"${bar.get_height():,.0f}",
            (bar.get_x() + bar.get_width() / 2, bar.get_height()),
            ha="center", va="bottom", fontsize=8,
        )
    fig.tight_layout()
    return _fig_to_b64(fig)


def _chart_discount_scatter(df: pd.DataFrame) -> str:
    if "discount" not in df.columns or "profit" not in df.columns:
        return ""
    sample = df[["discount", "profit", "sales"]].dropna().sample(min(1500, len(df)), random_state=42)
    fig, ax = plt.subplots(figsize=(7, 4))
    scatter = ax.scatter(
        sample["discount"],
        sample["profit"],
        c=sample["sales"],
        cmap="viridis",
        alpha=0.5,
        s=15,
        edgecolors="none",
    )
    plt.colorbar(scatter, ax=ax, label="Order Sales ($)")
    ax.axhline(0, color="red", linewidth=1, linestyle="--", alpha=0.7)
    ax.set_xlabel("Discount Rate")
    ax.set_ylabel("Profit ($)")
    ax.set_title("Discount Rate vs Profit", fontsize=13, fontweight="bold")
    ax.xaxis.set_major_formatter(mticker.PercentFormatter(1.0))
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"${x:,.0f}"))
    fig.tight_layout()
    return _fig_to_b64(fig)


def _chart_top_products(metrics: dict) -> str:
    rows = metrics.get("top_products_revenue", [])[:10]
    if not rows:
        return ""
    df = pd.DataFrame(rows).sort_values("revenue")
    labels = [str(n)[:30] + "…" if len(str(n)) > 30 else str(n) for n in df["product_name"]]
    fig, ax = plt.subplots(figsize=(8, 5))
    bars = ax.barh(labels, df["revenue"], color=_COLORS[0], alpha=0.85)
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"${x:,.0f}"))
    ax.set_title("Top 10 Products by Revenue", fontsize=13, fontweight="bold")
    ax.set_xlabel("Revenue ($)")
    for bar in bars:
        ax.text(
            bar.get_width() + df["revenue"].max() * 0.01,
            bar.get_y() + bar.get_height() / 2,
            f"${bar.get_width():,.0f}",
            va="center", fontsize=8,
        )
    fig.tight_layout()
    return _fig_to_b64(fig)
