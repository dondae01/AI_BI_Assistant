# AI Business Intelligence Assistant

A production-structured Python application that turns raw retail transaction data into executive-ready insights using Google Gemini. It ingests and cleans data through a modular ETL pipeline, computes business KPIs and statistical anomalies, and delegates interpretation to an LLM — producing both an interactive CLI and a self-contained HTML dashboard a non-technical stakeholder can open in a browser.

---

## The Business Problem

Most business analytics work stops at the numbers. A BI dashboard can tell you that Furniture has a −2.2% margin, but it can't tell you *why that matters*, *what to do about it*, or *how to ask a follow-up question*. The gap between "data on a screen" and "a decision made" is where value is lost.

This project closes that gap by sitting an LLM between computed metrics and the human reader. The AI doesn't do arithmetic — pandas does that, cheaply and perfectly. The AI does what LLMs are actually good at: interpreting numbers, spotting implications, writing recommendations, and answering follow-up questions in plain English.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         main.py (CLI)                           │
│         pipeline │ report │ insights │ ask │ chat               │
└────────────┬────────────────────────────────────────────────────┘
             │
     ┌───────▼────────┐
     │  ETL Pipeline  │  src/pipeline/
     │                │
     │  ingest.py  ───┼── Download public CSV → synthetic fallback
     │  clean.py   ───┼── Standardise, validate, deduplicate
     │  transform.py ─┼── Add margin, year/month/quarter columns
     └───────┬────────┘
             │  DataFrame (cached to data/processed/)
     ┌───────▼────────────┐
     │  Analytics Layer   │  src/analytics/
     │                    │
     │  metrics.py     ───┼── KPIs, breakdowns, YoY growth
     │  anomalies.py   ───┼── IQR outliers, z-score spikes,
     │                    │   negative margins, discount abuse
     └───────┬────────────┘
             │  Structured dicts (numbers, not prose)
     ┌───────▼────────────┐
     │    AI Layer        │  src/ai/
     │                    │
     │  client.py      ───┼── Gemini API wrapper, token tracking
     │  insights.py    ───┼── 4 targeted prompts → executive text
     │  qa.py          ───┼── Keyword context extraction → Q&A
     └───────┬────────────┘
             │  Natural language
     ┌───────▼────────────┐
     │  Dashboard Layer   │  src/dashboard/
     │                    │
     │  report.py      ───┼── 5 matplotlib charts → base64 PNG
     │  report.html    ───┼── Jinja2 + Bootstrap 5 → single file
     └────────────────────┘
             │
         output/report.html  (~400 KB, fully self-contained)
```

### Data flow in one sentence

Raw CSV → cleaned DataFrame → aggregated metrics + detected anomalies → LLM interprets and writes prose → charts + prose rendered into a single portable HTML file.

---

## Tech Stack

| Layer | Technology | Why |
|---|---|---|
| Language | Python 3.11+ | Dominant data science ecosystem |
| Data processing | pandas 2, numpy | Fast, expressive, industry standard |
| AI / LLM | Google Gemini (`gemini-2.0-flash`) | Strong reasoning, generous free tier, active SDK |
| Gemini SDK | `google-genai` | Google's current supported SDK (replaces deprecated `google-generativeai`) |
| Visualisation | matplotlib, seaborn | Scriptable charts embeddable as base64 |
| Templating | Jinja2 | Separates HTML structure from Python logic |
| CLI | rich | Professional terminal output with panels, progress bars, tables |
| Statistics | scipy | IQR and z-score anomaly detection |
| Config | python-dotenv | Standard `.env`-based secret management |

---

## Project Structure

```
AI-Portfolio-Project/
├── main.py                        # CLI entry point (5 subcommands)
├── requirements.txt
├── .env.example
├── data/
│   ├── raw/                       # Downloaded or generated source CSV
│   └── processed/                 # Cached pipeline outputs (pickle)
├── output/
│   └── report.html                # Generated dashboard (git-ignored)
└── src/
    ├── pipeline/
    │   ├── ingest.py              # Load data: download → synthetic fallback
    │   ├── clean.py               # Standardise columns, fix dtypes, validate
    │   └── transform.py           # Add derived columns (margin, period fields)
    ├── analytics/
    │   ├── metrics.py             # KPIs, breakdowns by category/region/segment
    │   └── anomalies.py           # Statistical anomaly detection
    ├── ai/
    │   ├── client.py              # Gemini API wrapper with token tracking
    │   ├── insights.py            # Batch insight generation (4 prompts)
    │   └── qa.py                  # Context-aware Q&A with conversation history
    └── dashboard/
        ├── report.py              # Chart generation + Jinja2 rendering
        └── templates/
            └── report.html        # Bootstrap 5 dashboard template
```

---

## Quickstart

### 1. Clone and install

```bash
git clone <your-repo-url>
cd AI-Portfolio-Project
pip install -r requirements.txt
```

### 2. Configure your API key

```bash
cp .env.example .env
# Open .env and set GOOGLE_API_KEY
```

Get a free API key at [aistudio.google.com](https://aistudio.google.com).

> **Note:** The pipeline, charts, and report structure all work without an API key. Only the AI-generated text sections (executive summary, trend analysis, anomaly explanations, recommendations, and Q&A) require a key.

### 3. Run the pipeline

```bash
python main.py pipeline
```

Downloads the Superstore retail dataset (or generates 9,000 synthetic orders as a fallback), cleans the data, computes all metrics and anomalies, and caches the results locally.

```
┌──────────────────────────────┐
│       Pipeline Summary        │
├───────────────────┬──────────┤
│ Rows processed    │    9,000 │
│ Total Revenue     │  $7.75M  │
│ Profit Margin     │    3.6%  │
│ Total Orders      │    9,000 │
│ Unique Customers  │      800 │
│ Avg Order Value   │  $861.44 │
└───────────────────┴──────────┘
```

### 4. Generate the HTML dashboard

```bash
python main.py report
```

Calls Gemini to generate all insight text (~30 seconds on first run), renders 5 charts, and writes a single self-contained HTML file to `output/report.html`. Insights are cached — subsequent runs are instant unless you pass `--refresh`.

```bash
python main.py report --refresh   # Force regeneration of AI insights
```

### 5. Ask questions in plain English

```bash
# Single question
python main.py ask "Which region has the best profit margin?"

# Interactive session with conversation history
python main.py chat
```

```
You: Which product category is losing us the most money?
Assistant: Furniture is the only category operating at a loss. Despite generating
$3.0M in revenue (39% of total), it produced -$67,098 in profit � a -2.2% margin.
The main driver is aggressive discounting on Chairs and Bookcases lines pulling
margins below zero. Technology and Office Supplies are both profitable.
```

---

## Dashboard Output

The generated `output/report.html` is a single self-contained file with no external dependencies beyond the Bootstrap CDN. It contains:

- **KPI summary row** � Revenue, Profit, Total Orders, Average Order Value
- **AI executive summary** � 3-paragraph narrative of overall business performance
- **Revenue & profit trend chart** � Dual-axis line chart, last 24 months
- **Sales by category bar chart** � Revenue comparison across Technology, Furniture, Office Supplies
- **Profit by region bar chart** � Regional profit performance
- **Discount vs. profit scatter plot** � Colour-coded by order size; shows the discount erosion cliff
- **Top 10 products by revenue** � Horizontal bar chart
- **AI trend analysis** � Key patterns and inflection points from the monthly data
- **Anomaly alerts** � Counts + AI explanations + negative-margin product table
- **AI recommendations** � 5 numbered, actionable items with expected business impact
- **Top products table** � Revenue, profit, and margin for the 10 highest-revenue SKUs

---

## AI / LLM Integration

### Where it sits in the pipeline

The AI layer is the *last* step before rendering, and it receives pre-aggregated structured data � not raw rows. By the time Gemini sees anything, pandas has already computed every number. Gemini is only asked to do what language models are good at: reading a table of numbers and writing intelligent prose about what they mean.

### What Gemini is asked to do

Four targeted prompts are issued per report run, each scoped to a specific deliverable:

| Prompt | Input | Output |
|---|---|---|
| Executive summary | KPIs, YoY growth, category and region tables | 3-paragraph business narrative |
| Trend analysis | 18-month revenue trend, YoY growth | 2-3 patterns with commentary |
| Anomaly explanations | Flagged outliers, negative-margin products, discount abuse cases | Plain-English explanation + action per anomaly |
| Recommendations | All of the above combined | 5 numbered recommendations with expected impact |

### Q&A context extraction

For the `ask` and `chat` commands, raw data is never sent to the model. Instead, `qa.py` performs keyword matching on the question to select which pre-computed aggregations to include as context � region breakdowns for geographic questions, product tables for SKU questions, monthly trend for seasonal questions. This keeps every prompt under ~2 KB regardless of dataset size.

### Token tracking

Every API call accumulates token counts via `response.usage_metadata`. The CLI prints a usage summary after any AI-enabled command so you always know what a session cost.

### API key requirement

Live AI insights require a **Google Gemini API key** set as `GOOGLE_API_KEY` in your `.env` file. A free tier is available at [aistudio.google.com](https://aistudio.google.com) with generous rate limits. The pipeline, anomaly detection, chart generation, and report rendering all run fully offline without a key.

---

## Design Decisions

These are the architectural choices that shaped the project, and the reasoning behind each one.

### 1. Pipeline over monolithic script

The first design choice was to split the work into four discrete stages (ingest, clean, transform, analyse) rather than one script that reads a CSV and produces an output. The reasons:

- **Cacheability.** The pipeline saves its outputs to disk after each stage. Re-running `report` or `insights` does not re-read and re-clean the dataset � it loads the cached DataFrame. For larger datasets this matters enormously.
- **Testability.** Each stage is a pure function that takes a DataFrame and returns a DataFrame. They can be unit-tested in isolation.
- **Replaceability.** Swapping the data source (CSV to PostgreSQL, Superstore to Salesforce) means touching only `ingest.py`. Nothing downstream needs to change.
- **Production mapping.** A four-stage pipeline maps directly to an Airflow or Prefect DAG. The architecture mirrors how this would be deployed as a scheduled job.

The alternative � a monolithic script � would have been faster to write by about 20 minutes, and unmaintainable within a week.

### 2. Statistical anomaly detection separated from AI insight generation

Anomaly detection (`anomalies.py`) is deterministic and runs in milliseconds. It uses IQR for order-level outliers, rolling z-scores for monthly revenue spikes, and margin thresholds for product-level issues. These are well-understood statistical techniques that produce structured output: a list of flagged entities with numeric evidence.

This output is then passed to Gemini as *input context*, not left for Gemini to discover on its own. The reasoning:

- **LLMs are unreliable statisticians.** Asking a language model to "find anomalies in this data" produces inconsistent results. Asking it to "explain why this IQR outlier is significant and what a manager should do about it" produces excellent results.
- **Cost and latency.** Running statistical detection in Python costs zero API tokens and takes milliseconds. Sending 9,000 rows to an LLM for anomaly discovery would cost significantly in tokens and time, and be less accurate.
- **Determinism.** The same data always produces the same anomaly flags. The AI explanation of those flags may vary, but the flags themselves are ground truth.

### 3. The AI layer sits after analytics, not at ingestion

A common mistake with LLM-based analytics tools is using the model too early � sending raw data and hoping the model does the analysis. This project deliberately inverts that.

Every number the AI receives has already been computed by pandas. The model sees a summary like "Technology: revenue $3.76M, margin 6.5%, 2,488 orders" � not 2,488 rows of raw transactions. This design choice was driven by three constraints:

- **Context window economics.** 9,000 rows � 21 columns would exceed any practical context budget and cost a meaningful amount per run. Two kilobytes of aggregated metrics costs a fraction of a cent.
- **Accuracy.** Language models hallucinate arithmetic. Pandas does not. Any number in the AI output was computed deterministically before the prompt was written.
- **Separation of concerns.** Analytics code is auditable and testable. LLM output is not. Keeping numbers in Python and prose in the LLM means each layer is doing what it does best.

### 4. Gemini as the AI provider

`gemini-2.0-flash` was chosen for this project for three reasons: it offers strong instruction-following for structured business writing tasks, Google provides a generous free tier through AI Studio that makes portfolio projects economical to run, and the `google-genai` SDK is well-documented and actively maintained.

The client wrapper (`src/ai/client.py`) is intentionally thin � a `complete()` method for single-turn calls and a `chat()` method for multi-turn history. Swapping Gemini for any other provider means editing one file, because `insights.py` and `qa.py` only depend on that interface, not the SDK directly.

**What was considered and rejected:**

- *Sending raw data to the model* � rejected due to token cost and arithmetic reliability.
- *One large "analyse everything" prompt* � rejected because it produces unfocused output and makes it impossible to cache individual insight types independently.
- *A vector database for Q&A retrieval* � rejected as over-engineered for a single structured dataset. Keyword-based context extraction is simpler, faster, free, and fully adequate when the data is already aggregated into a small number of tables.
- *Streaming to the terminal in real time* � deferred to production roadmap. The current implementation uses `get_final_message()` after streaming completes, which is simpler and adequate for batch report generation.

### 5. Self-contained HTML report

The report is a single `.html` file with charts embedded as base64-encoded PNGs. The decision drivers:

- **Zero-friction sharing.** A hiring manager, client, or executive can receive one file, double-click it, and see the full dashboard � no server, no dependencies, no login.
- **Jinja2 for templating.** Separating the HTML structure from Python logic makes the template readable and editable by someone who knows HTML but not Python.
- **Bootstrap 5 via CDN.** A professional-looking dashboard in zero custom CSS. The CDN call is the only external dependency at render time.

The alternative � a live web app with Flask or FastAPI � would require a running server and add significant complexity for no benefit in this use case.

### 6. Synthetic data fallback

Public datasets disappear, move, or change schema. Rather than having the project fail silently when a URL is unavailable, `ingest.py` generates 9,000 synthetic retail orders using a seeded random generator. The synthetic data reproduces key real-world properties: Q4 seasonality, category-level margin differences, discount-driven profit erosion, and realistic customer/product distributions.

This means the project is fully demonstrable offline, in CI/CD, and in environments without outbound HTTP access.

---

## What Would Be Built Next

This project is production-structured in its architecture but lightweight in its infrastructure. Taking it to production would mean:

**Data layer**
- Replace the local CSV/pickle cache with a PostgreSQL database and a proper ORM layer
- Add Airflow or Prefect for scheduled pipeline runs (daily ingestion, weekly reports)
- Support multiple data sources: Shopify, Salesforce, BigQuery, S3

**AI layer**
- Stream Gemini responses to the terminal in real time using the streaming API
- Add structured output validation (JSON schema enforcement on LLM responses) for more reliable report generation
- Experiment with multi-turn reasoning: ask Gemini to critique its own recommendations before surfacing them
- Evaluate model routing: use a cheaper model (Flash) for simple Q&A and a more capable model for complex insight generation

**Interface**
- Replace the CLI with a FastAPI backend + React frontend for a live web dashboard
- Add authentication and multi-tenancy so multiple clients can log in and see their own data
- Push scheduled reports to email or Slack

**Reliability**
- Unit tests for every pipeline stage using pytest
- Integration tests against a test dataset with known expected outputs
- Docker containerisation for reproducible deployment
- Secrets management through a proper vault (AWS Secrets Manager, GCP Secret Manager) rather than `.env` files

**Observability**
- Token usage logging per report run stored to the database
- Alerting when anomaly counts exceed a threshold
- A/B testing framework for comparing insight quality across prompt versions

---

## Requirements

- Python 3.11+
- `pip install -r requirements.txt`
- Google Gemini API key (free at [aistudio.google.com](https://aistudio.google.com)) � required only for AI features

---

## License

MIT

