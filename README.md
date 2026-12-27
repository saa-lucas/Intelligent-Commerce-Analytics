# Intelligent Commerce Analytics

**Lucas Sá** · Brazilian e-commerce · January 2017 to July 2018

![Python](https://img.shields.io/badge/Python-3.12-006B5C) ![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16%20%7C%2019-112F2C) ![Power BI](https://img.shields.io/badge/Power%20BI-Desktop-006B5C)

**Where should a delivery team investigate delays first?** São Paulo had 79 more late orders than Rio de Janeiro. But for every 100 deliveries with a recorded arrival time, about 13 were late in Rio and only 4 in São Paulo.

I used Olist's order and review data to explore two decisions. Where should a team investigate missed delivery promises? And which reviews describe the experience after the order arrived?

[Executive memo](docs/EXECUTIVE.md) · [SQL queries](sql/questions.sql) · [Metric definitions](docs/MODEL.md) · [Run locally](#run-locally)

## Delivery reliability

![Power BI report showing monthly late deliveries, low ratings and the ten states with the most late orders](docs/images/delivery-reviews.png)

| Destination | Late orders | Deliveries with arrival times | Late rate |
|---|---:|---:|---:|
| São Paulo | 1,532 | 37,235 | 4.11% |
| Rio de Janeiro | 1,453 | 11,587 | 12.54% |

The [state breakdown](evidence/states.csv) points to two priorities. São Paulo had the larger support workload if each late order required follow-up. Between these two states, I would investigate Rio's shipping routes and promised delivery times first. The data shows where promises were missed, but it cannot explain why.

### When did customers leave a review?

Of the 5,993 rated orders that arrived late, **4,291 had a review submitted before delivery**. That matters when interpreting low ratings.

| Reviews of late orders | One or two stars | Total ratings | Share |
|---|---:|---:|---:|
| Before arrival | 3,475 | 4,291 | 80.98% |
| At or after arrival | 342 | 1,702 | 20.09% |
| All responses | 3,817 | 5,993 | 63.69% |

I would track early reviews as a signal of frustration while customers wait. For feedback on completed deliveries, I would use the second row. These [groups](evidence/Q17.csv) contain different orders, so the gap does not measure a change in opinion.

## Sales overview

![Power BI sales overview with monthly merchandise value, order totals and state rankings](docs/images/sales-overview.png)

Across [92,580 orders](evidence/summary.csv), the 89,860 delivered orders accounted for **BRL 12.34 million** in merchandise, excluding freight. Eight lacked an arrival timestamp, leaving 89,852 for the delivery analysis. Of those, 6,138 arrived late (6.83%).

<details>
<summary>Order detail · inspect individual delivery outcomes and ratings</summary>

![Order detail showing days relative to the promised date, star ratings and early reviews](docs/images/order-detail.png)

Positive values in “Days vs promise” indicate a late arrival. Negative values indicate an early arrival.
</details>

<details>
<summary>State snapshot · Power BI tooltip</summary>

The export shows the national totals with no single state selected.

<img src="docs/images/state-snapshot.png" width="480" alt="Brazil totals for eligible deliveries, late orders, late rate and low ratings">
</details>

## From nine CSV files to one row per order

An order can have several items and several payments. Joining both tables directly would repeat amounts. The [SQL model](sql/02_star.sql) aggregates each separately before joining to orders. It keeps the review history and selects the latest response for reporting.

The [Python pipeline](src/ica/pipeline.py) verifies file hashes and loads PostgreSQL. [Reconciliation checks](sql/04_controls.sql) run before the transaction commits.

```mermaid
flowchart LR
    A[Olist CSVs] --> B[Python loader]
    B --> C[PostgreSQL]
    C --> D{Checks pass?}
    D -->|Yes| E[Commit]
    D -->|No| F[Rollback]
    E --> G[Power BI]
    E --> H[SQL exports]
```

## Run locally

Download and extract the repository before opening a report. The Power BI projects depend on their adjacent folders.

| Experience | How to open it |
|---|---|
| Interactive brief in Portuguese | Open [Commerce-Brief.html](Commerce-Brief.html) locally in a browser. |
| Power BI without a database | Open [demo/ICA.pbip](demo/ICA.pbip) in Power BI Desktop and select **Refresh**. |
| Power BI with PostgreSQL | Build the warehouse, then refresh [powerbi/ICA.pbip](powerbi/ICA.pbip) as `ica_bi`. |

The HTML brief and embedded demo use fixed snapshots. Only the connected report reads the local warehouse.

[Windows setup guide](docs/WINDOWS.md) · [Preview the HTML brief](evidence/overview.png)

## Validation

The original [Linux run](evidence/pytest.txt) recorded 31 tests. A subsequent report structure check brought the suite to 32 tests, which passed on Linux. The Windows setup also passed 32 tests with PostgreSQL 19 before the layout update. The updated Power BI report refreshed against the local Windows database. See the [audit notes](docs/AUDITORIA.md) and [rebuild comparison](evidence/rebuild.txt).

## Reproduce from a checkout

Use Python 3.12 and a dedicated PostgreSQL database. Linux testing used PostgreSQL 16. Windows testing used PostgreSQL 19. As a local administrator, run `psql -U postgres -d postgres -f scripts/create_database.sql` once. It prompts for two new passwords. Set up local libpq authentication through pgpass or a process environment. No cloud account or container required.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[test]'
cp .env.example .env
python -m ica.pipeline --rebuild
python -m pytest -v
python scripts/audit.py
```

Run from this directory. Environment variables override .env. **Rebuild replaces raw, staging, dw and analytics with CASCADE.** Never share the database with other workloads. The archive at data/olist.zip is used if available, otherwise Python downloads the public source. A changed CSV hash stops processing. New outputs go to out/. The committed evidence is a fixed release snapshot. scripts/brief.py regenerates the viewer from that snapshot, including editorial notes specific to this release.

Optional diagnostics in the dedicated database include `python scripts/compare.py --rebuild-twice`, `python scripts/rollback.py --test-rollback` and `python scripts/validate_report.py` (requires Microsoft schema access). The editable installation keeps SQL and source metadata relative to the checkout.

## AI-assisted development

ChatGPT and Codex generated substantial portions of the pipeline, SQL, tests, report definitions and documentation. I defined the project goals, reviewed design alternatives, configured PostgreSQL on Windows, ran the pipeline and tests, and checked the connected report in Power BI Desktop.

## Data and attribution

Source: Olist and collaborators, [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). Download the archive from the source or let the pipeline fetch it. Git ignores data/. Derived data and visual summaries retain that license. Changes include type conversion, joins, ranking, filtering and aggregation. No affiliation or endorsement. Original code has no separate open-source license assigned pending the author's choice.
