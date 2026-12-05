# 📊 Sales Performance BI Dashboard

An interactive **Business Intelligence dashboard** built with Python and Streamlit, visualizing key sales KPIs, product performance, and regional trends — plus SQL queries you can run on a warehouse.

> **Live Demo:** Run locally with pip. The app builds its own sample and does not need a database.

---

## Architecture

`app.py` never reads a warehouse. One function builds a sample, derives the measures, and the dashboard aggregates that frame in memory.

```mermaid
flowchart LR
    source["Source<br/>orders.py build_orders<br/>10,000 synthetic order lines<br/>NumPy seed 42"]
    transform["Transform<br/>revenue, cogs, gross profit,<br/>margin percent, month, year, quarter"]
    model["Model<br/>in-memory orders frame<br/>one row per order line"]
    dashboard["Dashboard<br/>app.py<br/>sidebar filters, four tabs, Plotly"]
    source --> transform --> model --> dashboard
```

The files in `sql/` query a table named `marts.fct_orders`. They are not called by the app.

## Data model

Column definitions, allowed values, and the KPI formulas are in the [data dictionary](docs/data_dictionary.md). The machine-readable contract is [docs/schema.json](docs/schema.json).

Overview margin is the unweighted mean of line-level `margin_pct`. The SQL files use a revenue-weighted margin, and they are the only place month-over-month and year-over-year growth are defined. The dictionary spells out both.

Check the dictionary against the frame the app builds:

```bash
pip install -r requirements-dev.txt
pytest
```

The check fails if a column is added or removed without updating `docs/schema.json` and the dictionary.

---

## 🖥️ Dashboard Preview

The dashboard has four tabs:

| Page | Content |
|------|---------|
| **Executive Overview** | Revenue, gross profit, average margin, orders, and average order value |
| **Sales Trends** | Monthly revenue and profit, quarterly revenue, monthly order volume |
| **Product Performance** | Top products, category margin, revenue versus margin |
| **Regional Analysis** | Revenue, profit, orders, margin, and average order value by region |

---

## 📦 Tech Stack

| Tool | Purpose |
|------|---------|
| **Streamlit** | Interactive web dashboard |
| **Plotly** | Interactive charts and graphs |
| **pandas** | Data manipulation |
| **SQLAlchemy** | Declared dependency. The Streamlit app does not open a connection |
| **PostgreSQL** | Dialect targeted by the SQL files. The app does not connect |

---

## 📂 Project Structure

```
sales-bi-dashboard/
├── app.py                  # Streamlit dashboard
├── orders.py               # Sample orders and overview KPI math
├── docs/
│   ├── data_dictionary.md  # Columns, allowed values, KPI formulas
│   └── schema.json         # Contract checked by the test suite
├── sql/
│   ├── sales_summary.sql   # Warehouse KPI query, not run by the app
│   ├── monthly_trends.sql  # Warehouse trend query with year-over-year
│   └── top_products.sql    # Warehouse product ranking
├── tests/
│   └── test_schema.py      # Fails when the frame drifts from the schema
├── requirements.txt
├── requirements-dev.txt
└── pytest.ini
```

---

## 🚀 Getting Started

### Option A: pip install

```bash
# 1. Clone the repo
git clone https://github.com/agabekrakhimov/sales-bi-dashboard.git
cd sales-bi-dashboard

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the dashboard
streamlit run app.py
```

Open [http://localhost:8501](http://localhost:8501) in your browser. The sample is built on startup. There is no separate data-generation step and no database setting in `app.py`.

### Warehouse SQL

The files in `sql/` are custom SQL for a table named `marts.fct_orders`. Run them in your own warehouse. The dashboard does not execute them. Output columns and formulas are in the [data dictionary](docs/data_dictionary.md).

---

## 🔍 SQL Queries

`sql/sales_summary.sql`, `sql/monthly_trends.sql`, and `sql/top_products.sql` are the warehouse queries. They are written for PostgreSQL-style syntax (`DATE_TRUNC`, `INTERVAL`) and can be pasted into Power BI, Tableau, or Looker as custom SQL. See the [data dictionary](docs/data_dictionary.md) before treating their margin or growth figures as the numbers on the dashboard.

---

## 📈 KPIs Tracked

On the Overview tab, for the filtered orders:

- **Total Revenue** — `sum(revenue)`. The card delta is the fixed text "vs last period".
- **Gross Profit** — `sum(gross_profit)`
- **Avg Margin** — `mean(margin_pct)`, each line weighted equally
- **Total Orders** — `nunique(order_id)`
- **Avg Order Value** — revenue divided by orders, or 0 when no orders remain

The app does not compute retention or a growth rate. Month-over-month and year-over-year formulas live in `sql/` and use a revenue-weighted margin. Exact formulas are in the [data dictionary](docs/data_dictionary.md).

---

## 🔗 Connecting to Power BI / Tableau

The SQL files in `/sql` are dialect-compatible with:
- PostgreSQL / Redshift
- Snowflake (minor syntax adjustments noted in comments)
- BigQuery (partition syntax noted)
- Databricks SQL

To use with **Power BI**: Import the SQL queries via `Get Data → PostgreSQL`.
To use with **Tableau**: Connect via native PostgreSQL connector and use Custom SQL.

---

## 🤝 Connect

**Ogabek Rakhimov** — [LinkedIn](https://www.linkedin.com/in/ogabekrakhimov/) | [GitHub](https://github.com/agabekrakhimov)
