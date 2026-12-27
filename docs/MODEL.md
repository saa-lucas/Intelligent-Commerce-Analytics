# Data contracts and metric dictionary

See [sources.json](../sources.json) for exact filenames, headers and SHA-256 hashes and [profile.csv](../evidence/profile.csv) for row and missing counts for all 52 raw fields. Raw values are text, monetary units BRL, weights grams, dimensions centimeters. Prefixes are strings. Timestamp values preserve the source wall clock without inferring a timezone.

| Raw relation | Grain and key | Field meaning and use |
|---|---|---|
| orders | order_id | customer_id links a purchase to a customer record. Status is final observed state. Purchase, approval, carrier handoff, customer arrival and estimated date anchor milestones. |
| customers | customer_id | customer_unique_id links observed purchases. ZIP prefix, city and state are order-time location descriptors. |
| order_items | order_id + order_item_id | Line sequence, product, seller, shipping deadline, amount and freight per line. A line identifier is not a quantity. |
| order_payments | order_id + payment_sequential | One payment component. Type describes instrument, installments describes the payment schedule. Do not multiply payment_value by installments. |
| order_reviews | order_id + review_id in this release | Score 1–5, optional title and message, creation and answer timestamps. Answer time orders feedback. Text stays raw. |
| products | product_id | Category, name and description lengths (source spelling lenght), photos, weight and package dimensions. Missing attributes remain unknown. |
| translation | Portuguese category | English category for display, original category retained on lookup failure. |
| sellers | seller_id | Registered ZIP prefix, city and state. Not necessarily the actual shipment origin. |
| geolocation | observation, no unique ZIP key | Latitude, longitude, city and state. staging.geo deduplicates pairs within ZIP and state before averaging valid coordinates. No distance metric is inferred. |

## Warehouse lineage

| Target | Inputs, key and contract |
|---|---|
| dim_date | Dense daily spine 2016–2018. day is the key, month_start first calendar day, period sortable YYYY-MM, year integer, in_scope controls the display window. |
| dim_customer | Distinct customer_unique_id renamed customer_key. No mutable address assigned to all purchases. |
| dim_geography | Customer state code as state. Geographic context remains on each order. |
| dim_product | product_id, category with fallback to Unknown, nullable weight_g. |
| dim_seller | seller_id, city, state. |
| fact_order_items | order_id + line. Product, seller, purchase day, customer_key, destination state, status, price, freight. |
| fact_payments | order_id + seq. method, installments, paid. |
| fact_reviews | order_id + review_id. score, answered, priority. Row 1 is the latest response with smallest review_id as tie break. |
| fact_orders | order_id. One row per purchase including non-delivered statuses. References day, state, customer_key. Includes purchased, approved, shipped, arrived, promised, status, delivered flag, merchandise, freight, items, distinct sellers, paid, selected score and answered. Delivery shares order grain and is stored here. |
| analytics.orders | fact_orders joined to dim_date by purchase day, reporting window only. |
| analytics.monthly | Materialized purchase-month totals and lagged growth. Recreated in the same transaction. |
| analytics.summary / states | One overall row or one row per destination state. Rates exported on a 0–100 scale. |
| analytics.bi_orders / bi_dates / bi_states | Power BI projection. Geography.state and Calendar.day filter Orders one-to-many. No raw comments or payment records exposed. |
| audit.runs / files | Run ID, start/end, status, checks or error class. Filename, hash and source row count for committed loads. |
| analytics.issues / checks | Full-source warning counts and blocking controls. Scope-specific controls also test the reporting window. |

## Metric decisions

- The full warehouse retains 99,441 purchases. The display uses purchase dates from 2017-01-01 through 2018-07-31 inclusive. Sparse 2016, the August boundary and the Sep–Oct 2018 tail are excluded conservatively. July still has no guarantee of complete follow-up. In particular, final status by purchase month is retrospective.
- Delivered means final status delivered. GMV sums item price only for those orders. AOV = GMV / delivered orders. Missing price totals for delivered orders fail the build. Buyers count distinct delivered customer keys. Payments and freight remain separate. A difference over BRL 0.01 is flagged without inventing a correction.
- Eligible means delivered with both timestamps available, arrival not before purchase and promise day on or after purchase day. days_vs_promise = arrival date minus promised date. Positive means late. delivery_days is elapsed seconds / 86400. Invalid or unmeasurable rows have null late. A same-day arrival at night is on time. Carrier anomalies are flagged separately because these endpoints do not depend on carrier time.
- Negative = 1 for scores 1–2, 0 for 3–5, null when unrated or undelivered. Coverage = rated / delivered. early_review compares answer time against actual receipt. The timing comparison restricts both groups to timed, rated orders. Respondents are self-selected. The survey may be triggered by receipt or the due date. Restricting to later answers changes the population.
- Growth = current / previous − 1 for comparable purchase months. Undefined denominators remain null. Three-month windows require three observations. Q20 decomposes the absolute change into volume at previous ticket and ticket change at current volume. Independently rounded components may differ by one cent.
- Power BI rates are fractions formatted as percentages. Monthly SQL percentages are already multiplied by 100. Compare presented values at matching precision. GMV MoM is blank outside a single month. Post Delivery Negative Rate includes answers at the exact receipt time. P90 uses continuous interpolation over measured orders.
