"""
NHS Supply Chain Analytics Pipeline
Script 1: Ingestion Layer (Bronze/Raw)
Simulates Azure Data Factory ingestion into a Data Lake raw zone
"""

import pandas as pd
import os
import json
import hashlib
from datetime import datetime
import glob

# ── Configuration ──────────────────────────────────────────────
RAW_DIR      = "data/raw"
BRONZE_DIR   = "data/bronze"
METADATA_DIR = "metadata"
LOG_DIR      = "logs"

os.makedirs(BRONZE_DIR, exist_ok=True)
os.makedirs(METADATA_DIR, exist_ok=True)
os.makedirs(LOG_DIR, exist_ok=True)

# ── Logging utility ────────────────────────────────────────────
def log(message, level="INFO"):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    entry = f"[{timestamp}] [{level}] {message}"
    print(entry)
    with open(f"{LOG_DIR}/pipeline.log", "a", encoding="utf-8") as f:
        f.write(entry + "\n")

# ── Metadata catalogue (simulates Azure Purview / Data Catalog) ─
def write_metadata(filename, df, source_path):
    meta = {
        "source_file":     filename,
        "source_path":     source_path,
        "ingested_at":     datetime.now().isoformat(),
        "row_count":       len(df),
        "column_count":    len(df.columns),
        "columns":         list(df.columns),
        "dtypes":          {col: str(dtype) for col, dtype in df.dtypes.items()},
        "null_counts":     df.isnull().sum().to_dict(),
        "file_hash":       hashlib.md5(open(source_path, "rb").read()).hexdigest(),
        "size_bytes":      os.path.getsize(source_path),
        "pipeline_stage":  "bronze",
    }
    meta_path = f"{METADATA_DIR}/{filename.replace('.csv','')}_meta.json"
    with open(meta_path, "w") as f:
        json.dump(meta, f, indent=2)
    log(f"Metadata written → {meta_path}")
    return meta

# ── Ingestion function ─────────────────────────────────────────
def ingest_file(filepath):
    filename = os.path.basename(filepath)
    log(f"Starting ingestion: {filename}")

    try:
        # Read with low_memory=False for large NHS files
        df = pd.read_csv(filepath, low_memory=False)
        log(f"Loaded {len(df):,} rows × {len(df.columns)} columns from {filename}")

        # Standardise column names (lowercase, underscores)
        df.columns = [c.strip().lower().replace(" ", "_").replace("-", "_") for c in df.columns]

        # Add pipeline audit columns (standard in ADF pipelines)
        df["_ingested_at"]    = datetime.now().isoformat()
        df["_source_file"]    = filename
        df["_pipeline_stage"] = "bronze"

        # Save to bronze layer as parquet (columnar = faster for analytics)
        out_name = filename.replace(".csv", ".parquet")
        out_path = f"{BRONZE_DIR}/{out_name}"
        df.to_parquet(out_path, index=False)
        log(f"Saved bronze layer → {out_path}")

        # Write metadata catalogue entry
        meta = write_metadata(filename, df, filepath)

        log(f"[OK] Ingestion complete: {filename} | {len(df):,} rows | {meta['size_bytes']/1e6:.1f} MB")
        return df, meta

    except Exception as e:
        log(f"[FAIL] Ingestion failed for {filename}: {e}", level="ERROR")
        raise

# ── Main pipeline run ──────────────────────────────────────────
def run_ingestion():
    log("=" * 60)
    log("NHS SUPPLY CHAIN PIPELINE — INGESTION STAGE STARTED")
    log("=" * 60)

    csv_files = glob.glob(f"{RAW_DIR}/*.csv")

    if not csv_files:
        log(f"No CSV files found in {RAW_DIR}/. Please add your NHS data files.", level="WARNING")
        log("Expected files like: dispensing_nov_2025.csv, dispensing_oct_2025.csv")
        return []

    results = []
    for filepath in sorted(csv_files):
        df, meta = ingest_file(filepath)
        results.append({"file": filepath, "rows": len(df), "meta": meta})

    log("=" * 60)
    log(f"INGESTION COMPLETE — {len(results)} file(s) processed")
    for r in results:
        log(f"  • {os.path.basename(r['file'])}: {r['rows']:,} rows")
    log("=" * 60)

    return results

if __name__ == "__main__":
    run_ingestion()
