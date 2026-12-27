# Intelligent Commerce Analytics

**Lucas Sá** · Python · PostgreSQL · Power BI

I used Olist's Brazilian e-commerce data to study delivery delays and customer ratings. Of the 5,993 late orders with a review, **4,291 had already been rated before the package arrived**. That timing changes how I interpret the customer satisfaction figures.

[SQL analysis](sql/questions.sql) · [Metric definitions](docs/MODEL.md) · [Run the project](#reproducibility)

## Dashboard preview

### Sales overview

![Power BI sales overview with monthly merchandise value, order totals and state rankings](docs/images/sales-overview.png)

### Delivery and reviews

![Power BI report showing monthly late deliveries, low ratings and the ten states with the most late orders](docs/images/delivery-reviews.png)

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

## Business context

The report covers 92,580 purchases made from January 2017 through July 2018. For a team monitoring delivery performance, a low rating can refer to a shipment still in transit. I separated reviews by submission time to see how often customers had received their orders when they answered.

## Key findings

### Reviews of late orders

| Reviews of late orders | One or two stars | Total ratings | Share |
|---|---:|---:|---:|
| Before arrival | 3,475 | 4,291 | 80.98% |
| At or after arrival | 342 | 1,702 | 20.09% |
| All responses | 3,817 | 5,993 | 63.69% |

The headline figure of 63.69% combines two groups. For feedback submitted once the package had arrived, the relevant figure is **342 out of 1,702**, or **20.09%**. I would report both groups separately. The [review data](evidence/Q17.csv) cannot tell us how the same customer would have rated the order at a different time.

### Delivery performance by destination

| Destination | Late orders | Deliveries with arrival times | Late rate |
|---|---:|---:|---:|
| São Paulo | 1,532 | 37,235 | 4.11% |
| Rio de Janeiro | 1,453 | 11,587 | 12.54% |

São Paulo had 79 more late orders than Rio de Janeiro, yet Rio's [late rate](evidence/states.csv) was about three times as high. I would use counts to estimate follow-up volume and rates to compare delivery reliability.

## Data architecture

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

## Methodology

- **Sales.** The [sales total](evidence/summary.csv) of BRL 12,342,450.49 sums item prices for 89,860 delivered orders and excludes freight.
- **Delays.** A delivery counts as late when its arrival date falls after the promised date. Eight deliveries lacked an arrival timestamp. Of the 89,852 measurable deliveries, 6,138 were late (6.83%).
- **Reviews.** Each rated order contributes its latest response. I compared the answer timestamp with the recorded arrival time. A response at the exact time of arrival belongs to the second group.
- **Limitations.** Customers choose whether and when to respond. The records do not identify what prompted a low score. Orders near the end of the reporting window may have incomplete follow-up.

## Reproducibility

Download and extract the repository before opening a report. The Power BI projects depend on their adjacent folders.

| Experience | How to open it |
|---|---|
| Interactive brief in Portuguese | Open [Commerce-Brief.html](Commerce-Brief.html) locally in a browser. |
| Power BI without a database | Open [demo/ICA.pbip](demo/ICA.pbip) in Power BI Desktop and select **Refresh**. |
| Power BI with PostgreSQL | Build the warehouse, then refresh [powerbi/ICA.pbip](powerbi/ICA.pbip) as `ica_bi`. |

The HTML brief and embedded demo use fixed snapshots. Only the connected report reads the local warehouse.

[Windows setup guide](docs/WINDOWS.md) · [Preview the HTML brief](evidence/overview.png)

### Validation

The original [Linux run](evidence/pytest.txt) recorded 31 tests. A subsequent report structure check brought the suite to 32 tests, which passed on Linux. The Windows setup also passed 32 tests with PostgreSQL 19 before the layout update. The updated Power BI report refreshed against the local Windows database. See the [audit notes](docs/AUDITORIA.md) and [rebuild comparison](evidence/rebuild.txt).

### Local build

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

## Development notes

I defined the project goals, reviewed design options, configured PostgreSQL on Windows and ran the pipeline and test suite. I also checked the report against the local database in Power BI Desktop and corrected an overlapping visual in the state tooltip.

I used ChatGPT and Codex to generate substantial parts of the Python pipeline, SQL, tests, Power BI definitions and documentation.

## Data source and license

Olist and collaborators, [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). Download the archive from the source or let the pipeline fetch it. Git ignores data/. Derived data and visual summaries retain that license. Changes include type conversion, joins, ranking, filtering and aggregation. No affiliation or endorsement. Original code has no separate open-source license assigned pending the author's choice.
