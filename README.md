# Intelligent Commerce Analytics

**Lucas Sá** · Python · PostgreSQL · SQL · Power BI

São Paulo recorded more late deliveries than Rio de Janeiro. **Rio’s late delivery rate was three times as high.** Which state should the operations team investigate first?

[Executive memo](docs/EXECUTIVE.md) · [SQL analysis](sql/questions.sql) · [Metric definitions](docs/MODEL.md) · [Windows setup](docs/WINDOWS.md)

## Explore the project

Download and extract the repository before opening a report. The Power BI projects depend on their adjacent folders.

| Experience | How to open it |
|---|---|
| Interactive brief in Portuguese | Open [Commerce-Brief.html](Commerce-Brief.html) locally in a browser. |
| Power BI without a database | Open [demo/ICA.pbip](demo/ICA.pbip) in Power BI Desktop and select **Refresh**. |
| Power BI with PostgreSQL | Build the warehouse, then refresh [powerbi/ICA.pbip](powerbi/ICA.pbip) as `ica_bi`. |

The HTML brief and embedded demo use fixed snapshots. Only the connected report reads the local warehouse.

![Executive view of the offline HTML brief](evidence/overview.png)

## Case study

### Situation

The Olist dataset separates orders, products, payments and reviews across nine CSV files. Joining individual items directly to payments can count a sale multiple times.

### Task

Compare delivery reliability across destinations and investigate how review timing affects estimates of customer dissatisfaction. The analysis covers purchases from January 2017 through July 2018.

### Action

The [Python pipeline](src/ica/pipeline.py) checks source hashes and loads PostgreSQL. The [dimensional model](sql/02_star.sql) aggregates items and payments separately before joining them to orders. It preserves review history and selects the latest response for reporting. [Quality checks](sql/04_controls.sql) run before the transaction commits.

### Results

| Destination | Late orders | Eligible deliveries | Late rate |
|---|---:|---:|---:|
| São Paulo | 1,532 | 37,235 | 4.11% |
| Rio de Janeiro | 1,453 | 11,587 | 12.54% |

Start by examining promised lead times and shipping routes in Rio. Use São Paulo’s higher volume to estimate the workload for customer support. These [historical rates](evidence/states.csv) cannot identify the cause of delays.

**Review timing matters.** Among late orders, 63.69% of all ratings were one or two stars. That share was 20.09% among responses submitted at or after delivery. The groups differ in composition, so the comparison cannot establish a causal effect. [Inspect the denominators](evidence/Q17.csv).

The [summary](evidence/summary.csv) includes 92,580 orders and 89,860 deliveries, representing BRL 12,342,450.49 in merchandise excluding freight. Eight deliveries lacked arrival timestamps. The resulting late rate was 6.83% across 89,852 eligible deliveries.

## Validation

The original [Linux run](evidence/pytest.txt) recorded 31 tests. A subsequent report structure check brought the suite to 32 tests, which passed on Linux. The Windows setup also passed 32 tests with PostgreSQL 19 before the layout update. The updated Power BI report refreshed against the local Windows database. See the [audit notes](docs/AUDITORIA.md) and [rebuild comparison](evidence/rebuild.txt).

## Architecture

```mermaid
flowchart TD
    A["Olist archive"] --> B["Python SHA-256 and COPY"]
    B --> C["raw · text"]
    C --> D["staging · types and ranking"]
    D --> E["dw · dimensions and facts"]
    E --> F["analytics · orders and aggregates"]
    C --> G["Reconciliation"]
    F --> G
    G --> H["Commit or rollback"]
    H --> I["Power BI import"]
    H --> J["SQL evidence exports"]
    B --> K["audit · runs and files"]
```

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
