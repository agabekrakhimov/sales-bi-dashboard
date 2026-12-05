"""Sample orders and the Overview KPI math.

The dashboard does not read a database or a CSV. ``load_data()`` in
``app.py`` caches ``build_orders()`` and the tabs aggregate that frame.
"""

import numpy as np
import pandas as pd


def build_orders() -> pd.DataFrame:
    """Build the 10,000-line sample the dashboard aggregates.

    NumPy's global seed is set to 42 so the frame is deterministic.
    Unit cost is drawn independently of unit price, so gross profit
    and margin_pct can be negative.
    """
    np.random.seed(42)
    n = 10_000

    dates = pd.date_range("2023-01-01", "2024-12-31", periods=n)
    categories = ["Electronics", "Clothing", "Home & Garden", "Sports", "Books"]
    regions = ["North America", "Europe", "Asia Pacific", "Latin America", "Middle East"]

    df = pd.DataFrame(
        {
            "order_date": np.random.choice(dates, n),
            "order_id": range(1, n + 1),
            "product": [f"Product {chr(65 + i % 26)}{i % 50:02d}" for i in range(n)],
            "category": np.random.choice(categories, n, p=[0.30, 0.25, 0.20, 0.15, 0.10]),
            "region": np.random.choice(regions, n, p=[0.35, 0.28, 0.20, 0.10, 0.07]),
            "quantity": np.random.randint(1, 8, n),
            "unit_price": np.random.uniform(10, 500, n).round(2),
            "unit_cost": np.random.uniform(5, 250, n).round(2),
        }
    )

    df["revenue"] = (df["quantity"] * df["unit_price"]).round(2)
    df["cogs"] = (df["quantity"] * df["unit_cost"]).round(2)
    df["gross_profit"] = (df["revenue"] - df["cogs"]).round(2)
    df["margin_pct"] = (df["gross_profit"] / df["revenue"] * 100).round(1)
    df["month"] = pd.to_datetime(df["order_date"]).dt.to_period("M").astype(str)
    df["year"] = pd.to_datetime(df["order_date"]).dt.year
    df["quarter"] = pd.to_datetime(df["order_date"]).dt.to_period("Q").astype(str)
    return df


def overview_kpis(df: pd.DataFrame) -> dict:
    """Return the Overview-card KPIs for a filtered orders frame.

    Margin is the unweighted mean of line-level margin_pct. Average
    order value is 0 when there are no orders.
    """
    revenue = df["revenue"].sum()
    profit = df["gross_profit"].sum()
    orders = df["order_id"].nunique()
    return {
        "revenue": revenue,
        "gross_profit": profit,
        "margin_pct": df["margin_pct"].mean(),
        "orders": orders,
        "aov": revenue / orders if orders > 0 else 0,
    }
