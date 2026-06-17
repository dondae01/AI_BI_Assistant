"""Natural language Q&A over the retail dataset using Gemini."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pandas as pd
from tabulate import tabulate

if TYPE_CHECKING:
    from src.ai.client import AIClient

_SYSTEM = (
    "You are a data analyst assistant. Answer questions about retail business data concisely and accurately. "
    "Use the data context provided. Quote specific numbers. If the data doesn't contain enough information "
    "to answer, say so clearly. Keep responses under 200 words unless the question requires more detail."
)


class DataQA:
    def __init__(self, df: pd.DataFrame, metrics: dict, client: "AIClient"):
        self._df = df
        self._metrics = metrics
        self._client = client
        self._history: list[dict] = []

    def ask(self, question: str) -> str:
        context = self._build_context(question)
        prompt = f"Data context:\n{context}\n\nQuestion: {question}"
        self._history.append({"role": "user", "content": prompt})

        response = self._client.chat(
            messages=self._history,
            system=_SYSTEM,
            max_tokens=512,
        )
        self._history.append({"role": "assistant", "content": response})
        return response

    def reset_history(self):
        self._history = []

    def _build_context(self, question: str) -> str:
        q = question.lower()
        sections: list[str] = []

        summary = self._metrics.get("summary", {})
        sections.append(
            f"Overall KPIs: Revenue ${summary.get('total_revenue', 0):,.0f} | "
            f"Profit ${summary.get('total_profit', 0):,.0f} | "
            f"Margin {summary.get('profit_margin', 0):.1%} | "
            f"Orders {summary.get('total_orders', 0):,} | "
            f"AOV ${summary.get('avg_order_value', 0):,.0f}"
        )

        if any(w in q for w in ("region", "west", "east", "central", "south", "geographic", "location")):
            rows = self._metrics.get("by_region", [])
            if rows:
                sections.append("\nRegion breakdown:\n" + _to_table(rows, ["region", "revenue", "profit", "margin", "orders"]))

        if any(w in q for w in ("category", "technology", "furniture", "office", "supplies")):
            rows = self._metrics.get("by_category", [])
            if rows:
                sections.append("\nCategory breakdown:\n" + _to_table(rows, ["category", "revenue", "profit", "margin", "orders"]))

        if any(w in q for w in ("segment", "consumer", "corporate", "home office")):
            rows = self._metrics.get("by_segment", [])
            if rows:
                sections.append("\nSegment breakdown:\n" + _to_table(rows, ["segment", "revenue", "profit", "margin", "orders"]))

        if any(w in q for w in ("product", "top", "best", "worst", "selling", "item")):
            top_rev = self._metrics.get("top_products_revenue", [])[:10]
            if top_rev:
                sections.append("\nTop 10 products by revenue:\n" + _to_table(top_rev, ["product_name", "revenue", "profit"]))

        if any(w in q for w in ("trend", "month", "year", "growth", "seasonal", "time", "quarter", "yoy")):
            trend = self._metrics.get("monthly_trend", [])[-24:]
            if trend:
                sections.append("\nMonthly trend (last 24 months):\n" + _to_table(trend, ["order_yearmonth", "revenue", "profit", "orders"]))
            yoy = self._metrics.get("yoy_growth", {})
            if yoy:
                yoy_lines = []
                for yr, data in sorted(yoy.items()):
                    rev_g = f"{data['revenue_growth']:.1%}" if data.get("revenue_growth") is not None else "first year"
                    yoy_lines.append(f"  {yr}: ${data['revenue']:,.0f} revenue (YoY: {rev_g})")
                sections.append("\nYear-over-year:\n" + "\n".join(yoy_lines))

        if any(w in q for w in ("discount", "loss", "losing", "negative", "margin")):
            bottom = self._metrics.get("bottom_products_margin", [])[:5]
            if bottom:
                sections.append("\nLowest-margin products:\n" + _to_table(bottom, ["product_name", "revenue", "profit", "margin"]))

        if any(w in q for w in ("customer", "client", "buyer", "purchaser")):
            if "customer_id" in self._df.columns:
                top_customers = (
                    self._df.groupby(["customer_id", "customer_name"])["sales"]
                    .sum()
                    .reset_index()
                    .nlargest(10, "sales")
                )
                sections.append("\nTop 10 customers by revenue:\n" + top_customers.to_string(index=False))

        return "\n".join(sections)


def _to_table(rows: list[dict], keys: list[str]) -> str:
    if not rows:
        return "(no data)"
    table_rows = []
    for row in rows:
        display = []
        for k in keys:
            v = row.get(k, "")
            if isinstance(v, float):
                if "margin" in k:
                    display.append(f"{v:.1%}")
                else:
                    display.append(f"${v:,.0f}")
            else:
                display.append(str(v))
        table_rows.append(display)
    return tabulate(table_rows, headers=keys, tablefmt="simple")
