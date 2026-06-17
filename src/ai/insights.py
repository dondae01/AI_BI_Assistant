"""Generate AI-powered business insights from computed metrics and anomalies using Gemini."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.ai.client import AIClient

_SYSTEM = (
    "You are a senior business intelligence analyst. Respond in clear, concise prose "
    "that a non-technical executive can read and act on immediately. "
    "Use specific numbers from the data. Avoid jargon. Be direct and confident."
)


def generate_insights(metrics: dict, anomalies: dict, client: "AIClient") -> dict:
    summary = metrics.get("summary", {})
    kpi_text = _format_kpis(summary)
    yoy = _format_yoy(metrics.get("yoy_growth", {}))
    cat_text = _format_table(metrics.get("by_category", []), ["category", "revenue", "profit", "margin"])
    region_text = _format_table(metrics.get("by_region", []), ["region", "revenue", "profit", "margin"])
    top_prods = _format_table(metrics.get("top_products_revenue", [])[:5], ["product_name", "revenue", "profit"])

    executive_summary = client.complete(
        system=_SYSTEM,
        user=(
            f"Write a 3-paragraph executive summary of this retail business performance.\n\n"
            f"KPIs:\n{kpi_text}\n\nYear-over-Year Growth:\n{yoy}\n\n"
            f"Sales by Category:\n{cat_text}\n\nSales by Region:\n{region_text}"
        ),
        max_tokens=600,
    )

    trend_analysis = client.complete(
        system=_SYSTEM,
        user=(
            f"Analyze these monthly revenue trends and identify 2-3 key patterns or inflection points. "
            f"Comment on seasonality, growth trajectory, and any concerning drops.\n\n"
            f"Monthly Trend (recent 18 months shown):\n"
            f"{_format_trend(metrics.get('monthly_trend', [])[-18:])}\n\n"
            f"Year-over-Year:\n{yoy}"
        ),
        max_tokens=500,
    )

    anomaly_text = _format_anomalies(anomalies)
    anomaly_explanations = client.complete(
        system=_SYSTEM,
        user=(
            f"Explain these business anomalies in plain English. For each one, state what it means "
            f"and what action a manager should take.\n\n{anomaly_text}"
        ),
        max_tokens=600,
    )

    recommendations = client.complete(
        system=_SYSTEM,
        user=(
            f"Based on the following data, provide exactly 5 specific, actionable recommendations "
            f"for improving business performance. Number them 1-5. Each recommendation must include "
            f"the expected business impact.\n\n"
            f"KPIs:\n{kpi_text}\n\n"
            f"Category Performance:\n{cat_text}\n\n"
            f"Region Performance:\n{region_text}\n\n"
            f"Top Products:\n{top_prods}\n\n"
            f"Anomalies:\n{anomaly_text}"
        ),
        max_tokens=700,
    )

    return {
        "executive_summary": executive_summary,
        "trend_analysis": trend_analysis,
        "anomaly_explanations": anomaly_explanations,
        "recommendations": recommendations,
    }


def _format_kpis(summary: dict) -> str:
    lines = [
        f"  Total Revenue: ${summary.get('total_revenue', 0):,.2f}",
        f"  Total Profit: ${summary.get('total_profit', 0):,.2f}",
        f"  Profit Margin: {summary.get('profit_margin', 0):.1%}",
        f"  Total Orders: {summary.get('total_orders', 0):,}",
        f"  Total Customers: {summary.get('total_customers', 0):,}",
        f"  Avg Order Value: ${summary.get('avg_order_value', 0):,.2f}",
    ]
    return "\n".join(lines)


def _format_yoy(yoy: dict) -> str:
    if not yoy:
        return "  No year-over-year data available."
    lines = []
    for yr, data in sorted(yoy.items()):
        rev_g = f"{data['revenue_growth']:.1%}" if data.get("revenue_growth") is not None else "—"
        pft_g = f"{data['profit_growth']:.1%}" if data.get("profit_growth") is not None else "—"
        lines.append(f"  {yr}: Revenue ${data['revenue']:,.0f} (growth: {rev_g}), Profit ${data['profit']:,.0f} (growth: {pft_g})")
    return "\n".join(lines)


def _format_table(rows: list[dict], keys: list[str]) -> str:
    if not rows:
        return "  No data."
    lines = []
    for row in rows:
        parts = []
        for k in keys:
            v = row.get(k, "")
            if isinstance(v, float):
                if "margin" in k or "growth" in k:
                    parts.append(f"{k}: {v:.1%}")
                else:
                    parts.append(f"{k}: ${v:,.0f}")
            else:
                parts.append(f"{k}: {v}")
        lines.append("  " + " | ".join(parts))
    return "\n".join(lines)


def _format_trend(trend: list[dict]) -> str:
    lines = []
    for row in trend:
        lines.append(
            f"  {row.get('order_yearmonth', '')}: Revenue ${row.get('revenue', 0):,.0f}, "
            f"Profit ${row.get('profit', 0):,.0f}"
        )
    return "\n".join(lines) if lines else "  No trend data."


def _format_anomalies(anomalies: dict) -> str:
    parts = []

    outliers = anomalies.get("order_value_outliers", [])
    if outliers:
        parts.append(f"High-Value Order Outliers ({len(outliers)} found):")
        for o in outliers[:5]:
            parts.append(f"  Order {o.get('order_id')} — ${o.get('total_sales', 0):,.2f} ({o.get('direction', '')})")

    spikes = anomalies.get("monthly_revenue_spikes", [])
    if spikes:
        parts.append(f"\nMonthly Revenue Anomalies ({len(spikes)} found):")
        for s in spikes:
            parts.append(f"  {s.get('order_yearmonth')}: ${s.get('revenue', 0):,.0f} — {s.get('direction', '')} (z={s.get('z_score', 0):.1f})")

    neg_margin = anomalies.get("negative_margin_products", [])
    if neg_margin:
        parts.append(f"\nNegative-Margin Products ({len(neg_margin)} found):")
        for p in neg_margin[:5]:
            parts.append(f"  {p.get('product_name')}: {p.get('margin', 0):.1%} margin")

    discount = anomalies.get("discount_abuse", [])
    if discount:
        parts.append(f"\nDiscount Abuse Cases ({len(discount)} orders with deep discounts causing losses):")
        for d in discount[:5]:
            parts.append(f"  Order {d.get('order_id')}: loss ${abs(d.get('total_loss', 0)):,.2f} at {d.get('avg_discount', 0):.0%} avg discount")

    return "\n".join(parts) if parts else "No significant anomalies detected."
