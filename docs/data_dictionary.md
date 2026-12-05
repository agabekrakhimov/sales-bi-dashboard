# Data dictionary

The Streamlit dashboard reads one in-memory table. `build_orders()` in `orders.py` creates it: 10,000 rows, NumPy seed 42. `load_data()` in `app.py` caches that frame. A sidebar filter keeps a row only when its year, category, and region are all selected. The default is every value in the frame. Every card and chart below aggregates the filtered frame. The count in the sidebar is the number of rows kept.

The queries in `sql/` are not on this path. They expect a warehouse table, `marts.fct_orders`, and they use different formulas. Those formulas are listed later in this file so they are not mistaken for the numbers on the dashboard.

Logical types in the table below are `datetime`, `integer`, `number`, and `string`.

## Orders

Grain: one row is one order line.

| Column | Type | Description | Allowed |
| --- | --- | --- | --- |
| `order_date` | datetime | Timestamp of the order line. Drawn with replacement from a fixed grid, so the same timestamp can repeat. | 10,000 evenly spaced timestamps from 2023-01-01 through 2024-12-31 inclusive. |
| `order_id` | integer | Surrogate key for the row. One row is one order line, and each line has its own id. | Integers 1 through 10000, unique. |
| `product` | string | Display name built from the row index. The same name is reused across categories; it is not a product id. | Pattern Product {A-Z}{00-49}. 650 distinct names. |
| `category` | string | Product category, sampled independently of the product name. | Electronics (weight 0.30), Clothing (0.25), Home & Garden (0.20), Sports (0.15), Books (0.10). |
| `region` | string | Sales region on the order line. | North America (weight 0.35), Europe (0.28), Asia Pacific (0.20), Latin America (0.10), Middle East (0.07). |
| `quantity` | integer | Units sold on the line. | Integers 1 through 7 inclusive. |
| `unit_price` | number | Selling price per unit, in USD, before the line is extended. | Uniform[10, 500), then rounded to 2 decimal places. Rounding can land on 500.00. |
| `unit_cost` | number | Unit cost in USD, drawn independently of unit price, so cost can exceed price. | Uniform[5, 250), then rounded to 2 decimal places. Rounding can land on 250.00. |
| `revenue` | number | Extended selling price of the line, in USD. | round(quantity * unit_price, 2). Always positive on this generator. |
| `cogs` | number | Cost of goods sold for the line, in USD. | round(quantity * unit_cost, 2). |
| `gross_profit` | number | Revenue minus COGS for the line. Negative when unit cost exceeds unit price. | round(revenue - cogs, 2). |
| `margin_pct` | number | Line gross margin in percent. Each line is one observation; this is not weighted by revenue. Negative when gross profit is negative. | round(gross_profit / revenue * 100, 1). |
| `month` | string | Calendar month of order_date. | YYYY-MM from 2023-01 through 2024-12. |
| `year` | integer | Calendar year of order_date. | 2023 or 2024. |
| `quarter` | string | Calendar quarter of order_date, as a pandas quarterly period string. | 2023Q1 through 2024Q4. |

`build_orders()` calculates the derived columns as:

- `revenue` = `round(quantity * unit_price, 2)`
- `cogs` = `round(quantity * unit_cost, 2)`
- `gross_profit` = `round(revenue - cogs, 2)`
- `margin_pct` = `round(gross_profit / revenue * 100, 1)`
- `month` = `order_date` formatted as a monthly period, `YYYY-MM`
- `year` = the calendar year of `order_date`
- `quarter` = `order_date` formatted as a quarterly period, `YYYYQ#` (for example `2024Q2`)

`order_id` is `1` through `10000` in row order. Because unit cost does not depend on unit price, gross profit and `margin_pct` are negative on lines where cost exceeds price.

## Dashboard KPIs

`overview_kpis()` in `orders.py` supplies the five Overview cards. The formulas use the filtered frame.

| KPI | Formula |
| --- | --- |
| Total Revenue | sum(revenue) on the filtered frame |
| Gross Profit | sum(gross_profit) on the filtered frame |
| Avg Margin | mean(margin_pct) on the filtered frame |
| Total Orders | nunique(order_id) on the filtered frame |
| Avg Order Value | sum(revenue) / nunique(order_id) when nunique(order_id) > 0, else 0 |

Displayed formats: revenue and gross profit as whole dollars, average margin with one decimal and a percent sign, orders with thousands separators, average order value with two decimals.

Avg Margin is the unweighted mean of the line-level `margin_pct` values. A low-priced line counts the same as a high-priced line. It is not `sum(gross_profit) / sum(revenue)`.

The Total Revenue card shows the delta text `vs last period`. That text is constant. The dashboard does not calculate a percent change.

The other tabs use these aggregations of the same filtered frame:

| Aggregation | Formula |
| --- | --- |
| Monthly revenue | sum(revenue) grouped by month |
| Monthly gross profit | sum(gross_profit) grouped by month |
| Monthly order volume | count(order_id) grouped by month |
| Quarterly revenue | sum(revenue) grouped by quarter and category |
| Category revenue | sum(revenue) grouped by category |
| Top products | sum(revenue) grouped by product and category, highest 15 |
| Product gross profit | sum(gross_profit) grouped by product and category |
| Product orders | count(order_id) grouped by product and category |
| Category margin | mean(margin_pct) grouped by category |
| Category order volume | count(order_id) grouped by category |
| Regional revenue | sum(revenue) grouped by region |
| Regional gross profit | sum(gross_profit) grouped by region |
| Regional orders | count(order_id) grouped by region |
| Regional margin | mean(margin_pct) grouped by region |
| Regional average order value | round(sum(revenue) / count(order_id), 2) by region |

The same product name in two categories is two groups. The category bubble chart plots category revenue against category margin, and the bubble size is category order volume. The regional treemap sums `revenue` by region, then category.

Overview average order value divides by `nunique(order_id)`. The regional figure divides by `count(order_id)`. On this frame the two denominators match, because `order_id` is unique per row. Monthly order volume also uses `count(order_id)`.

## Growth

The dashboard does not compute growth.

`sql/sales_summary.sql` defines month-over-month growth against `marts.fct_orders`. The current window is the current calendar month up to, and not including, today (`order_date >= date_trunc('month', current_date)` and `order_date < current_date`). The previous window is the prior calendar month. Both rates are rounded to 2 decimal places. A zero denominator yields null.

- Revenue month-over-month (`revenue_mom_pct`): `(c.revenue - p.revenue) / NULLIF(p.revenue, 0) * 100`
- Orders month-over-month (`orders_mom_pct`): `(c.orders - p.orders)::NUMERIC / NULLIF(p.orders, 0) * 100`

`sql/monthly_trends.sql` defines year-over-year revenue growth inside each `product_category`. `revenue_same_month_ly` is revenue lagged 12 months in that category. `revenue_yoy_pct` is the percent change versus that lag, rounded to 2 decimal places:

```
(m.revenue - LAG(m.revenue, 12) OVER (PARTITION BY m.product_category ORDER BY m.month)) / NULLIF(LAG(m.revenue, 12) OVER (PARTITION BY m.product_category ORDER BY m.month), 0) * 100
```

The trend query keeps rows with `order_date >= current_date - interval '24 months'`.

## Warehouse formulas

These are the measures inside `sql/`. `app.py` does not run the files. `SUM(line_total)` is the SQL revenue amount. The sample frame has no `line_total` column; its revenue is `quantity * unit_price`.

| Measure | Defined in | Formula |
| --- | --- | --- |
| Revenue (SQL) | `sql/sales_summary.sql` | SUM(line_total) |
| Gross margin (SQL) | `sql/monthly_trends.sql` | SUM(gross_profit) / NULLIF(SUM(line_total), 0) * 100 |
| Average order value (SQL) | `sql/sales_summary.sql` | SUM(line_total) / NULLIF(COUNT(DISTINCT order_id), 0) |
| Revenue month-over-month growth | `sql/sales_summary.sql` | (c.revenue - p.revenue) / NULLIF(p.revenue, 0) * 100 |
| Orders month-over-month growth | `sql/sales_summary.sql` | (c.orders - p.orders)::NUMERIC / NULLIF(p.orders, 0) * 100 |
| Revenue year-over-year growth | `sql/monthly_trends.sql` | (m.revenue - LAG(m.revenue, 12) OVER (PARTITION BY m.product_category ORDER BY m.month)) / NULLIF(LAG(m.revenue, 12) OVER (PARTITION BY m.product_category ORDER BY m.month), 0) * 100 |
| Share of revenue | `sql/top_products.sql` | revenue / SUM(revenue) OVER () * 100 |

SQL gross margin and average order value are rounded to 2 decimal places. The margin is weighted by `line_total`. That is the important difference from the dashboard, which averages line-level `margin_pct`.

`sql/top_products.sql` covers the last 12 months (`order_date >= current_date - interval '12 months'`). Share of revenue is calculated over every product in that window, then the query keeps rows with `overall_rank <= 50`. `overall_rank` and `category_rank` are `RANK()`, so ties share a rank and the top-50 filter can return more than 50 rows.

### Columns the SQL expects

Referenced on `marts.fct_orders`. None of these names are columns of the sample frame, except `order_date`, `gross_profit`, `order_id`, and `quantity`, which exist on both but are not fed from the sample into the SQL.

| Column | Role in the SQL |
| --- | --- |
| `order_date` | Date, truncated to month and filtered by the window above |
| `line_total` | Numeric amount summed as revenue |
| `gross_profit` | Numeric amount summed as profit |
| `order_id` | Distinct count of orders |
| `customer_id` | Distinct count of customers |
| `product_id` | Product grain on the ranking query |
| `product_name` | Product grain on the ranking query |
| `product_category` | Category grain. The sample column is `category` |
| `quantity` | Summed as units sold on the ranking query |

The sample has no customer, no product id, and no `line_total`.

### sales_summary.sql output

One row comparing the current month-to-date with the previous calendar month.

| Column | Meaning |
| --- | --- |
| `revenue_current` | `SUM(line_total)` for the current window |
| `revenue_previous` | `SUM(line_total)` for the previous calendar month |
| `revenue_mom_pct` | Revenue month-over-month growth, 2 decimals |
| `profit_current` | `SUM(gross_profit)` for the current window |
| `margin_current` | Weighted gross margin for the current window, in percent, 2 decimals |
| `orders_current` | `COUNT(DISTINCT order_id)` for the current window |
| `orders_mom_pct` | Order-count month-over-month growth, 2 decimals |
| `aov_current` | Average order value for the current window, 2 decimals |
| `customers_current` | `COUNT(DISTINCT customer_id)` for the current window |

### monthly_trends.sql output

Grain: month by `product_category`, newest month first.

| Column | Meaning |
| --- | --- |
| `month` | `date_trunc('month', order_date)` |
| `product_category` | Category |
| `revenue` | `SUM(line_total)` |
| `gross_profit` | `SUM(gross_profit)` |
| `orders` | `COUNT(DISTINCT order_id)` |
| `unique_customers` | `COUNT(DISTINCT customer_id)` |
| `margin_pct` | Weighted gross margin, in percent, 2 decimals |
| `avg_order_value` | Revenue divided by distinct orders, 2 decimals |
| `revenue_same_month_ly` | Revenue lagged 12 months within the category |
| `revenue_yoy_pct` | Year-over-year revenue growth, in percent, 2 decimals |

### top_products.sql output

Grain: `product_id`, `product_name`, `product_category` over the last 12 months. Rows with `overall_rank` greater than 50 are dropped.

| Column | Meaning |
| --- | --- |
| `product_id` | Product key from the warehouse table |
| `product_name` | Product name |
| `product_category` | Category |
| `revenue` | `SUM(line_total)` |
| `gross_profit` | `SUM(gross_profit)` |
| `orders` | `COUNT(DISTINCT order_id)` |
| `unique_customers` | `COUNT(DISTINCT customer_id)` |
| `margin_pct` | Weighted gross margin, in percent, 2 decimals |
| `units_sold` | `SUM(quantity)` |
| `first_sale_date` | `MIN(order_date)` in the window |
| `last_sale_date` | `MAX(order_date)` in the window |
| `overall_rank` | `RANK()` by revenue, descending |
| `category_rank` | `RANK()` by revenue within `product_category` |
| `pct_of_total_revenue` | Share of revenue across all products in the window, 2 decimals |

## Checking this dictionary

`docs/schema.json` is the machine-readable copy of the orders columns, the dashboard formulas, and the warehouse formulas. From the repository root:

```bash
pip install -r requirements-dev.txt
pytest
```

`tests/test_schema.py` builds the real frame with `build_orders()` and fails if a column was added, removed, or reordered without an update to the schema and to the orders table in this file. It also fails if an overview formula no longer matches `overview_kpis()`, or if a warehouse formula in the schema is no longer the expression in `sql/`.
