"""
AI Business Intelligence Assistant — CLI entry point.

Usage:
  python main.py pipeline          # Ingest, clean, and transform data
  python main.py report            # Generate HTML dashboard (runs pipeline if needed)
  python main.py insights          # Generate AI insights and print to terminal
  python main.py ask "question"    # Ask a single question about the data
  python main.py chat              # Start interactive Q&A session
"""

import argparse
import os
import pickle
import sys
from pathlib import Path

from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn, TimeElapsedColumn
from rich.table import Table
from rich.markdown import Markdown

load_dotenv()

console = Console()
PROCESSED_PATH = Path("data/processed/data.pkl")
METRICS_PATH = Path("data/processed/metrics.pkl")
ANOMALIES_PATH = Path("data/processed/anomalies.pkl")
INSIGHTS_PATH = Path("data/processed/insights.pkl")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _require_api_key() -> str:
    key = os.environ.get("GOOGLE_API_KEY", "")
    if not key or key == "your_api_key_here":
        console.print(
            Panel(
                "[bold red]GOOGLE_API_KEY not set.[/bold red]\n"
                "Copy [cyan].env.example[/cyan] to [cyan].env[/cyan] and add your key, "
                "or export it as an environment variable.",
                title="Missing API Key",
                border_style="red",
            )
        )
        sys.exit(1)
    return key


def _load_processed() -> tuple:
    """Load cached pipeline outputs or exit with a helpful message."""
    if not PROCESSED_PATH.exists():
        console.print("[yellow]No processed data found. Run [bold]python main.py pipeline[/bold] first.[/yellow]")
        sys.exit(1)
    with open(PROCESSED_PATH, "rb") as f:
        df = pickle.load(f)
    metrics = pickle.load(open(METRICS_PATH, "rb")) if METRICS_PATH.exists() else None
    anomalies = pickle.load(open(ANOMALIES_PATH, "rb")) if ANOMALIES_PATH.exists() else None
    return df, metrics, anomalies


def _save_processed(df, metrics, anomalies):
    PROCESSED_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(PROCESSED_PATH, "wb") as f:
        pickle.dump(df, f)
    with open(METRICS_PATH, "wb") as f:
        pickle.dump(metrics, f)
    with open(ANOMALIES_PATH, "wb") as f:
        pickle.dump(anomalies, f)


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------

def cmd_pipeline(args):
    """Run ETL: ingest → clean → transform → compute metrics & anomalies."""
    from src.pipeline.ingest import load_data
    from src.pipeline.clean import clean_data
    from src.pipeline.transform import transform_data
    from src.analytics.metrics import compute_metrics
    from src.analytics.anomalies import detect_anomalies

    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), TimeElapsedColumn(), console=console) as p:
        t = p.add_task("Ingesting data...", total=None)
        raw = load_data()
        p.update(t, description=f"[green]✓ Loaded {len(raw):,} rows[/green]")

        p.update(t, description="Cleaning data...")
        cleaned = clean_data(raw)
        p.update(t, description=f"[green]✓ Cleaned: {len(cleaned):,} rows[/green]")

        p.update(t, description="Transforming data...")
        df = transform_data(cleaned)
        p.update(t, description="[green]✓ Transformation complete[/green]")

        p.update(t, description="Computing metrics...")
        metrics = compute_metrics(df)
        p.update(t, description="[green]✓ Metrics computed[/green]")

        p.update(t, description="Detecting anomalies...")
        anomalies = detect_anomalies(df)
        p.update(t, description="[green]✓ Anomaly detection complete[/green]")

        _save_processed(df, metrics, anomalies)

    summary = metrics["summary"]
    table = Table(title="Pipeline Summary", show_header=True, header_style="bold blue")
    table.add_column("Metric", style="bold")
    table.add_column("Value", justify="right")
    table.add_row("Rows processed", f"{len(df):,}")
    table.add_row("Total Revenue", f"${summary['total_revenue']:,.2f}")
    table.add_row("Total Profit", f"${summary['total_profit']:,.2f}")
    table.add_row("Profit Margin", f"{summary['profit_margin']:.1%}")
    table.add_row("Total Orders", f"{summary['total_orders']:,}")
    table.add_row("Unique Customers", f"{summary['total_customers']:,}")
    table.add_row("Avg Order Value", f"${summary['avg_order_value']:,.2f}")
    console.print(table)
    console.print("\n[bold green]Pipeline complete.[/bold green] Run [cyan]python main.py report[/cyan] to generate the HTML dashboard.")


def cmd_report(args):
    """Generate the HTML business intelligence report."""
    _require_api_key()

    if not PROCESSED_PATH.exists():
        console.print("[yellow]Running pipeline first...[/yellow]")
        cmd_pipeline(args)

    df, metrics, anomalies = _load_processed()

    insights = None
    if INSIGHTS_PATH.exists() and not getattr(args, "refresh", False):
        console.print("[dim]Loading cached AI insights (use --refresh to regenerate).[/dim]")
        with open(INSIGHTS_PATH, "rb") as f:
            insights = pickle.load(f)

    if insights is None:
        from src.ai.client import AIClient
        from src.ai.insights import generate_insights
        client = AIClient()
        with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), TimeElapsedColumn(), console=console) as p:
            t = p.add_task("Generating AI insights (this may take ~30s)...", total=None)
            insights = generate_insights(metrics, anomalies, client)
            with open(INSIGHTS_PATH, "wb") as f:
                pickle.dump(insights, f)
            p.update(t, description=f"[green]✓ AI insights generated[/green] ({client.usage_summary()})")

    from src.dashboard.report import generate_report
    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), TimeElapsedColumn(), console=console) as p:
        t = p.add_task("Rendering report...", total=None)
        out_path = generate_report(df, metrics, anomalies, insights)
        p.update(t, description="[green]✓ Report rendered[/green]")

    console.print(Panel(f"[bold green]Report saved:[/bold green] [cyan]{out_path.resolve()}[/cyan]", border_style="green"))
    console.print("Open the file in your browser to view the dashboard.")


def cmd_insights(args):
    """Print AI-generated insights to the terminal."""
    _require_api_key()
    df, metrics, anomalies = _load_processed()

    refresh = getattr(args, "refresh", False)
    insights = None
    if INSIGHTS_PATH.exists() and not refresh:
        console.print("[dim]Loading cached insights (pass --refresh to regenerate).[/dim]")
        with open(INSIGHTS_PATH, "rb") as f:
            insights = pickle.load(f)

    if insights is None:
        from src.ai.client import AIClient
        from src.ai.insights import generate_insights
        client = AIClient()
        with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), TimeElapsedColumn(), console=console) as p:
            t = p.add_task("Generating AI insights...", total=None)
            insights = generate_insights(metrics, anomalies, client)
            with open(INSIGHTS_PATH, "wb") as f:
                pickle.dump(insights, f)
            p.update(t, description="[green]✓ Done[/green]")

    for title, key in [
        ("Executive Summary", "executive_summary"),
        ("Trend Analysis", "trend_analysis"),
        ("Anomaly Explanations", "anomaly_explanations"),
        ("Recommendations", "recommendations"),
    ]:
        console.print(Panel(insights.get(key, ""), title=f"[bold blue]{title}[/bold blue]", border_style="blue"))


def cmd_ask(args):
    """Answer a single question about the data."""
    _require_api_key()
    df, metrics, anomalies = _load_processed()

    from src.ai.client import AIClient
    from src.ai.qa import DataQA
    client = AIClient()
    qa = DataQA(df, metrics, client)

    question = " ".join(args.question)
    console.print(f"\n[bold]Q:[/bold] {question}\n")
    with Progress(SpinnerColumn(), TextColumn("Thinking..."), console=console) as p:
        p.add_task("", total=None)
        answer = qa.ask(question)

    console.print(Panel(Markdown(answer), title="[bold green]Answer[/bold green]", border_style="green"))
    console.print(f"[dim]{client.usage_summary()}[/dim]")


def cmd_chat(args):
    """Interactive multi-turn Q&A session."""
    _require_api_key()
    df, metrics, anomalies = _load_processed()

    from src.ai.client import AIClient
    from src.ai.qa import DataQA
    client = AIClient()
    qa = DataQA(df, metrics, client)

    console.print(Panel(
        "[bold]AI Business Intelligence Chat[/bold]\n"
        "Ask questions about your retail data in plain English.\n"
        "Type [cyan]quit[/cyan] or [cyan]exit[/cyan] to end. Type [cyan]reset[/cyan] to clear history.",
        border_style="blue",
    ))

    while True:
        try:
            question = console.input("\n[bold cyan]You:[/bold cyan] ").strip()
        except (EOFError, KeyboardInterrupt):
            break

        if not question:
            continue
        if question.lower() in ("quit", "exit", "q"):
            break
        if question.lower() == "reset":
            qa.reset_history()
            console.print("[dim]Conversation history cleared.[/dim]")
            continue

        with Progress(SpinnerColumn(), TextColumn("Thinking..."), console=console, transient=True) as p:
            p.add_task("", total=None)
            answer = qa.ask(question)

        console.print(f"\n[bold green]Assistant:[/bold green] {answer}")

    console.print(f"\n[dim]Session ended. {client.usage_summary()}[/dim]")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        prog="main.py",
        description="AI-Powered Business Intelligence Assistant",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("pipeline", help="Run the ETL pipeline")

    report_p = sub.add_parser("report", help="Generate HTML dashboard")
    report_p.add_argument("--refresh", action="store_true", help="Regenerate AI insights even if cached")

    insights_p = sub.add_parser("insights", help="Print AI insights to terminal")
    insights_p.add_argument("--refresh", action="store_true", help="Regenerate AI insights even if cached")

    ask_p = sub.add_parser("ask", help="Ask a single question")
    ask_p.add_argument("question", nargs="+", help="Question in plain English")

    sub.add_parser("chat", help="Start interactive Q&A session")

    args = parser.parse_args()

    dispatch = {
        "pipeline": cmd_pipeline,
        "report": cmd_report,
        "insights": cmd_insights,
        "ask": cmd_ask,
        "chat": cmd_chat,
    }
    dispatch[args.command](args)


if __name__ == "__main__":
    main()
