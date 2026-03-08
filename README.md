# NHS Supply Chain Analytics Pipeline

A production-grade data engineering pipeline built to simulate NHS procurement data processing — aligned with NHS Supply Chain's real analytical infrastructure.

## Architecture

```
Raw CSVs (NHS Open Data)
        │
        ▼
┌─────────────────────────────────────────────┐
│         INGESTION LAYER (Bronze)            │
│  • Parameterised ingestion via 1_ingest.py  │
│  • Metadata catalogue (JSON schema store)   │
│  • File hashing & audit columns             │
│  • Equivalent: Azure Data Factory pipelines │
└─────────────────────────────────────────────┘
        │
        ▼
┌─────────────────────────────────────────────┐
│         CLEANSING LAYER (Silver)            │
│  • Data quality checks (80%+ completeness)  │
│  • Deduplication & standardisation          │
│  • DuckDB analytical warehouse views        │
│  • Equivalent: ADF Data Flows + Azure SQL   │
└─────────────────────────────────────────────┘
        │
        ▼
┌─────────────────────────────────────────────┐
│         GOLD LAYER (Curated)                │
│  • Monthly spend aggregations               │
│  • Top products by cost                     │
│  • Organisation-level breakdowns            │
│  • Regional analysis                        │
│  • Governance & quality summary             │
│  • CSV outputs ready for Power BI           │
└─────────────────────────────────────────────┘
        │
        ▼
┌─────────────────────────────────────────────┐
│         STREAMING LAYER                     │
│  • Real-time event simulation               │
│  • Critical stock alert detection           │
│  • Equivalent: Azure Event Hubs             │
└─────────────────────────────────────────────┘
        │
        ▼
┌─────────────────────────────────────────────┐
│         POWER BI DASHBOARD                  │
│  • Monthly spend trends                     │
│  • Top products & suppliers                 │
│  • Regional heatmaps                        │
│  • Data quality KPIs                        │
└─────────────────────────────────────────────┘
```

## Tech Stack

| Component | Tool Used | Azure Equivalent |
|---|---|---|
| Orchestration | Python (4_orchestrate.py) | Azure Data Factory |
| Data Lake | Local medallion folders (raw/bronze/silver/gold) | ADLS Gen2 |
| Transformation | Pandas + DuckDB | ADF Data Flows |
| Data Warehouse | DuckDB | Azure Synapse / SQL |
| Data Quality | Custom rules engine | Azure Purview / Great Expectations |
| Metadata Catalogue | JSON schema store | Azure Purview |
| Streaming | Event simulation (5_streaming.py) | Azure Event Hubs |
| CI/CD | Git + modular scripts | Azure DevOps |
| BI | Power BI Desktop | Power BI Service |

## Data Source

Real NHS prescribing/dispensing data from NHS Business Services Authority (NHSBSA):
- **Dataset:** English Prescribing Dataset (EPD) with SNOMED codes
- **Source:** https://opendata.nhsbsa.net
- **Months covered:** September, October, November 2025
- **Records:** 100,000+ dispensing transactions

## How to Run

```bash
# Install dependencies
pip install pandas duckdb great_expectations openpyxl

# Run full pipeline (all stages)
python 4_orchestrate.py

# Or run individual stages
python 1_ingest.py     # Bronze layer
python 2_cleanse.py    # Silver layer  
python 3_gold.py       # Gold layer
python 5_streaming.py  # Streaming simulation
```

## Project Structure

```
nhs-supply-chain-pipeline/
├── data/
│   ├── raw/           # Source NHS CSV files
│   ├── bronze/        # Ingested parquet files
│   ├── silver/        # Cleansed parquet files
│   ├── gold/          # Analytical CSVs (→ Power BI)
│   └── streaming/     # Streamed event JSON
├── metadata/          # Schema catalogue & quality reports
├── logs/              # Pipeline run logs & audit trail
├── 1_ingest.py        # Ingestion layer
├── 2_cleanse.py       # Cleansing & DuckDB warehouse
├── 3_gold.py          # Gold aggregations
├── 4_orchestrate.py   # Pipeline orchestrator
├── 5_streaming.py     # Streaming simulation
└── README.md
```

## Key Results

- Processed **3 months** of real NHS dispensing data
- Implemented **medallion architecture** (raw → bronze → silver → gold)
- Built **metadata catalogue** with schema, lineage, and quality tracking
- Achieved **100% pipeline automation** via orchestrator
- Delivered **5 analytical gold tables** ready for Power BI consumption
- Simulated **real-time streaming** with stock alert detection

## Data Governance

Each pipeline run produces:
- JSON metadata catalogue entries per file
- Data quality reports (completeness, validity, uniqueness checks)
- Full audit trail with row counts, timestamps, and file hashes
- Governance summary table in the gold layer
