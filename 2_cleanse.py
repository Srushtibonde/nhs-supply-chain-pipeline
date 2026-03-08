"""
NHS Supply Chain Analytics Pipeline
Script 2: Cleansing & Transformation Layer (Silver)
Simulates ADF Data Flows + Data Quality rules
"""

import pandas as pd
import duckdb
import os
import json
import glob
from datetime import datetime

# ── Configuration ──────────────────────────────────────────────
BRONZE_DIR   = "data/bronze"
SILVER_DIR   = "data/silver"
METADATA_DIR = "metadata"
LOG_DIR      = "logs"

os.makedirs(SILVER_DIR, exist_ok=True)

def log(message, level="INFO"):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    entry = f"[{timestamp}] [{level}] {message}"
    print(entry)
    with open(f"{LOG_DIR}/pipeline.log", "a", encoding="utf-8") as f:
        f.write(entry + "\n")

# ── Data Quality checks (simulates Great Expectations / ADF validation) ──
def run_quality_checks(df, filename):
    log(f"Running data quality checks on {filename}...")
    report = {
        "file": filename,
        "checked_at": datetime.now().isoformat(),
        "total_rows": len(df),
        "checks": []
    }

    # Check 1: No fully empty rows
    empty_rows = df.isnull().all(axis=1).sum()
    report["checks"].append({
        "check": "no_fully_empty_rows",
        "passed": empty_rows == 0,
        "detail": f"{empty_rows} fully empty rows found"
    })

    # Check 2: Key numeric columns are non-negative
    numeric_cols = df.select_dtypes(include="number").columns.tolist()
    for col in numeric_cols[:5]:  # Check first 5 numeric cols
        neg_count = (df[col] < 0).sum()
        report["checks"].append({
            "check": f"non_negative_{col}",
            "passed": neg_count == 0,
            "detail": f"{neg_count} negative values in {col}"
        })

    # Check 3: Completeness > 80% for all columns
    for col in df.columns:
        if col.startswith("_"):
            continue
        completeness = 1 - (df[col].isnull().sum() / len(df))
        report["checks"].append({
            "check": f"completeness_{col}",
            "passed": completeness >= 0.80,
            "detail": f"{completeness:.1%} complete"
        })

    passed = sum(1 for c in report["checks"] if c["passed"])
    total  = len(report["checks"])
    report["summary"] = f"{passed}/{total} checks passed"
    log(f"Quality checks: {passed}/{total} passed")

    # Save quality report (convert numpy types to native Python for JSON)
    import numpy as np
    class NumpyEncoder(json.JSONEncoder):
        def default(self, obj):
            if isinstance(obj, (np.bool_, np.integer)):
                return int(obj)
            if isinstance(obj, np.floating):
                return float(obj)
            return super().default(obj)

    qr_path = f"{METADATA_DIR}/{filename.replace('.parquet','')}_quality_report.json"
    with open(qr_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, cls=NumpyEncoder)

    return report

# ── Cleansing transformations ──────────────────────────────────
def cleanse(df, filename):
    log(f"Cleansing {filename}...")
    original_rows = len(df)

    # 1. Drop pipeline audit cols before cleansing
    audit_cols = [c for c in df.columns if c.startswith("_")]
    df_clean = df.drop(columns=audit_cols)

    # 2. Drop fully duplicate rows
    df_clean = df_clean.drop_duplicates()
    dupes_removed = original_rows - len(df_clean)
    if dupes_removed:
        log(f"  Removed {dupes_removed:,} duplicate rows")

    # 3. Strip whitespace from string columns
    str_cols = df_clean.select_dtypes(include="object").columns
    for col in str_cols:
        df_clean[col] = df_clean[col].astype(str).str.strip()

    # 4. Standardise text columns to title case where appropriate
    for col in str_cols:
        if any(kw in col for kw in ["name", "practice", "drug", "supplier", "region"]):
            df_clean[col] = df_clean[col].str.title()

    # 5. Fill numeric nulls with 0 (quantity/cost fields)
    numeric_cols = df_clean.select_dtypes(include="number").columns
    df_clean[numeric_cols] = df_clean[numeric_cols].fillna(0)

    # 6. Re-add audit columns
    df_clean["_cleansed_at"]    = datetime.now().isoformat()
    df_clean["_source_file"]    = filename
    df_clean["_pipeline_stage"] = "silver"
    df_clean["_rows_removed"]   = dupes_removed

    log(f"  Cleansing complete: {original_rows:,} → {len(df_clean):,} rows")
    return df_clean

# ── DuckDB analytical view (simulates data warehouse layer) ───
def create_duckdb_views(silver_files):
    log("Creating DuckDB analytical views (Silver warehouse)...")
    con = duckdb.connect("data/nhs_warehouse.duckdb")

    for f in silver_files:
        tbl_name = os.path.basename(f).replace(".parquet", "").replace("-", "_").replace(" ", "_")
        con.execute(f"CREATE OR REPLACE VIEW {tbl_name} AS SELECT * FROM read_parquet('{f}')")
        log(f"  Created view: {tbl_name}")

    # Create unified view across all months
    if silver_files:
        union_query = " UNION ALL ".join([f"SELECT * FROM read_parquet('{f}')" for f in silver_files])
        con.execute(f"CREATE OR REPLACE VIEW nhs_dispensing_all AS {union_query}")
        log("  Created unified view: nhs_dispensing_all")

        # Quick row count
        count = con.execute("SELECT COUNT(*) FROM nhs_dispensing_all").fetchone()[0]
        log(f"  Total records in warehouse: {count:,}")

    con.close()

# ── Main ───────────────────────────────────────────────────────
def run_cleansing():
    log("=" * 60)
    log("NHS SUPPLY CHAIN PIPELINE — CLEANSING STAGE STARTED")
    log("=" * 60)

    bronze_files = glob.glob(f"{BRONZE_DIR}/*.parquet")
    if not bronze_files:
        log("No bronze files found. Run 1_ingest.py first.", level="ERROR")
        return []

    silver_files = []
    for filepath in sorted(bronze_files):
        filename = os.path.basename(filepath)
        df = pd.read_parquet(filepath)
        log(f"Loaded bronze file: {filename} ({len(df):,} rows)")

        # Quality checks
        run_quality_checks(df, filename)

        # Cleanse
        df_clean = cleanse(df, filename)

        # Save to silver layer
        out_path = f"{SILVER_DIR}/{filename}"
        df_clean.to_parquet(out_path, index=False)
        silver_files.append(out_path)
        log(f"Saved silver layer → {out_path}")

    # Create DuckDB warehouse views
    create_duckdb_views(silver_files)

    log("=" * 60)
    log(f"CLEANSING COMPLETE — {len(silver_files)} file(s) processed")
    log("=" * 60)
    return silver_files

if __name__ == "__main__":
    run_cleansing()
