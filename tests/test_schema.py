"""The orders frame and the documented formulas stay aligned with the schema."""

import json
import re
from pathlib import Path

import pandas as pd

from orders import build_orders, overview_kpis

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = ROOT / "docs" / "schema.json"
DICTIONARY_PATH = ROOT / "docs" / "data_dictionary.md"


def _schema():
    return json.loads(SCHEMA_PATH.read_text())


def _logical_type(dtype) -> str:
    if pd.api.types.is_datetime64_any_dtype(dtype):
        return "datetime"
    if pd.api.types.is_bool_dtype(dtype):
        return "boolean"
    if pd.api.types.is_integer_dtype(dtype):
        return "integer"
    if pd.api.types.is_float_dtype(dtype):
        return "number"
    if pd.api.types.is_string_dtype(dtype) or pd.api.types.is_object_dtype(dtype):
        return "string"
    raise AssertionError(f"unexpected dtype {dtype}")


def _markdown_table(headers, rows) -> str:
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join(str(cell) for cell in row) + " |")
    return "\n".join(lines)


def orders_table(schema) -> str:
    rows = [
        [f"`{column['name']}`", column["type"], column["description"], column["allowed"]]
        for column in schema["columns"]
    ]
    return _markdown_table(["Column", "Type", "Description", "Allowed"], rows)


def kpi_table(schema) -> str:
    rows = [[kpi["name"], kpi["formula"]] for kpi in schema["kpis"]]
    return _markdown_table(["KPI", "Formula"], rows)


def aggregation_table(schema) -> str:
    rows = [[item["name"], item["formula"]] for item in schema["aggregations"]]
    return _markdown_table(["Aggregation", "Formula"], rows)


def warehouse_table(schema) -> str:
    rows = [[item["name"], f"`{item['file']}`", item["formula"]] for item in schema["warehouse_kpis"]]
    return _markdown_table(["Measure", "Defined in", "Formula"], rows)


def _squash(text: str) -> str:
    return re.sub(r"\s+", "", text)


def test_orders_columns_match_schema():
    schema = _schema()
    frame = build_orders()
    columns = schema["columns"]

    assert [column["name"] for column in columns] == list(frame.columns)
    assert len({column["name"] for column in columns}) == len(columns)
    assert len(frame) == schema["rows"]
    for column in columns:
        actual = _logical_type(frame[column["name"]].dtype)
        assert actual == column["type"], column["name"]


def test_value_sets_bounds_and_patterns_match_schema():
    schema = _schema()
    frame = build_orders()

    for column in schema["columns"]:
        name = column["name"]
        series = frame[name]
        if "allowed_values" in column:
            assert set(series.tolist()) == set(column["allowed_values"]), name
        if column.get("unique"):
            assert series.is_unique, name
        if "exact_range" in column:
            assert series.min() == column["exact_range"]["min"], name
            assert series.max() == column["exact_range"]["max"], name
        if "distinct" in column:
            assert series.nunique() == column["distinct"], name
        if "pattern" in column:
            assert series.astype(str).str.match(column["pattern"]).all(), name
        if "bounds" in column:
            low = column["bounds"]["min"]
            high = column["bounds"]["max"]
            if column["type"] == "datetime":
                stamps = pd.to_datetime(series)
                assert stamps.min() >= pd.Timestamp(low), name
                assert stamps.max() <= pd.Timestamp(high), name
            else:
                assert series.min() >= low, name
                assert series.max() <= high, name


def test_derived_columns_follow_their_formulas():
    frame = build_orders()
    revenue = (frame["quantity"] * frame["unit_price"]).round(2)
    cogs = (frame["quantity"] * frame["unit_cost"]).round(2)
    profit = (revenue - cogs).round(2)
    margin = (profit / revenue * 100).round(1)

    pd.testing.assert_series_equal(frame["revenue"], revenue, check_names=False)
    pd.testing.assert_series_equal(frame["cogs"], cogs, check_names=False)
    pd.testing.assert_series_equal(frame["gross_profit"], profit, check_names=False)
    pd.testing.assert_series_equal(frame["margin_pct"], margin, check_names=False)

    order_date = pd.to_datetime(frame["order_date"])
    assert frame["month"].tolist() == order_date.dt.to_period("M").astype(str).tolist()
    assert frame["year"].tolist() == order_date.dt.year.tolist()
    assert frame["quarter"].tolist() == order_date.dt.to_period("Q").astype(str).tolist()
    assert frame["order_id"].tolist() == list(range(1, len(frame) + 1))


def test_build_orders_is_deterministic():
    pd.testing.assert_frame_equal(build_orders(), build_orders())


def test_overview_kpis_follow_their_formulas():
    frame = build_orders()
    year_slice = frame[frame["year"] == 2024]
    for sample in (frame, year_slice):
        got = overview_kpis(sample)
        orders = sample["order_id"].nunique()
        assert got["revenue"] == sample["revenue"].sum()
        assert got["gross_profit"] == sample["gross_profit"].sum()
        assert got["margin_pct"] == sample["margin_pct"].mean()
        assert got["orders"] == orders
        assert got["aov"] == sample["revenue"].sum() / orders


def test_overview_kpis_on_an_empty_frame():
    empty = build_orders().iloc[0:0]
    got = overview_kpis(empty)
    assert got["revenue"] == 0
    assert got["gross_profit"] == 0
    assert got["orders"] == 0
    assert got["aov"] == 0
    assert pd.isna(got["margin_pct"])


def test_dictionary_embeds_the_schema_tables():
    schema = _schema()
    dictionary = DICTIONARY_PATH.read_text()
    assert orders_table(schema) in dictionary
    assert kpi_table(schema) in dictionary
    assert aggregation_table(schema) in dictionary
    assert warehouse_table(schema) in dictionary


def test_warehouse_formulas_match_the_sql_files():
    schema = _schema()
    dictionary = _squash(DICTIONARY_PATH.read_text())
    for item in schema["warehouse_kpis"]:
        formula = _squash(item["formula"])
        sql = _squash((ROOT / item["file"]).read_text())
        assert formula in sql, item["name"]
        assert formula in dictionary, item["name"]


def test_app_uses_the_shared_model():
    source = (ROOT / "app.py").read_text()
    assert "build_orders()" in source
    assert "overview_kpis(" in source


def test_readme_links_the_dictionary_and_the_check():
    readme = (ROOT / "README.md").read_text()
    assert "```mermaid" in readme
    for label in ("Source", "Transform", "Model", "Dashboard"):
        assert label in readme
    assert "docs/data_dictionary.md" in readme
    assert "docs/schema.json" in readme
    assert "pytest" in readme
