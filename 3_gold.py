"""
NHS Supply Chain Analytics Pipeline
Script 3: Gold Layer — Aggregations & Business Intelligence
Produces curated analytical datasets for Power BI
"""

import pandas as pd
import os
import glob
from datetime import datetime

SILVER_DIR = "data/silver"
GOLD_DIR   = "data/gold"
LOG_DIR    = "logs"

os.makedirs(GOLD_DIR, exist_ok=True)

def log(message, level="INFO"):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    entry = f"[{timestamp}] [{level}] {message}"
    print(entry)
    with open(f"{LOG_DIR}/pipeline.log", "a", encoding="utf-8") as f:
        f.write(entry + "\n")

def load_all_silver():
    silver_files = glob.glob(f"{SILVER_DIR}/*.parquet")
    if not silver_files:
        log("No silver files found. Run 2_cleanse.py first.", level="ERROR")
        return None
    dfs = [pd.read_parquet(f) for f in silver_files]
    df  = pd.concat(dfs, ignore_index=True)
    log(f"Loaded {len(df):,} total rows from {len(silver_files)} silver file(s)")
    return df

def detect_columns(df):
    cols = df.columns.tolist()
    log(f"Available columns: {cols}")
    qty_col    = next((c for c in cols if any(k in c for k in ["items","quantity","qty","number_of_items"])), None)
    cost_col   = next((c for c in cols if any(k in c for k in ["nic","cost","value","actual_cost"])), None)
    drug_col   = next((c for c in cols if any(k in c for k in ["drug","bnf_name","chemical","product"])), None)
    org_col    = next((c for c in cols if any(k in c for k in ["practice_name","contractor_name","organisation"])), None)
    region_col = next((c for c in cols if any(k in c for k in ["practice_address_4","address_4","region","postcode"])), None)
    date_col   = next((c for c in cols if any(k in c for k in ["year_month","date","period","month"])), None)
    log(f"Detected -> qty:{qty_col} | cost:{cost_col} | drug:{drug_col} | org:{org_col} | region:{region_col} | date:{date_col}")
    return qty_col, cost_col, drug_col, org_col, region_col, date_col

def build_gold_tables(df):
    qty_col, cost_col, drug_col, org_col, region_col, date_col = detect_columns(df)
    audit_cols = [c for c in df.columns if c.startswith("_")]
    df_agg = df.drop(columns=audit_cols)
    gold_tables = {}

    # Table 1: Monthly summary
    if date_col and qty_col:
        agg = {"total_items": (qty_col, "sum"), "record_count": (qty_col, "count")}
        if cost_col:
            agg["total_cost_gbp"] = (cost_col, "sum")
        monthly = df_agg.groupby(date_col).agg(**agg).reset_index()
        monthly = monthly.rename(columns={date_col: "period"}).sort_values("period")
        monthly["items_pct_change"] = monthly["total_items"].pct_change().mul(100).round(2)
        gold_tables["monthly_summary"] = monthly
        log(f"Built monthly_summary: {len(monthly)} periods")

    # Table 2: Top practices by items
    if org_col and qty_col:
        agg = {"total_items": (qty_col, "sum"), "record_count": (qty_col, "count")}
        if cost_col:
            agg["total_cost_gbp"] = (cost_col, "sum")
        top_orgs = df_agg.groupby(org_col).agg(**agg).reset_index()
        top_orgs = top_orgs.rename(columns={org_col: "organisation"})
        top_orgs = top_orgs.sort_values("total_items", ascending=False).head(50)
        gold_tables["top_practices"] = top_orgs
        log(f"Built top_practices: {len(top_orgs)} organisations")

    # Table 3: Practice monthly trend
    if date_col and org_col and qty_col:
        trend = df_agg.groupby([date_col, org_col]).agg(total_items=(qty_col, "sum")).reset_index()
        trend = trend.rename(columns={date_col: "period", org_col: "organisation"})
        gold_tables["practice_monthly_trend"] = trend
        log(f"Built practice_monthly_trend: {len(trend)} rows")

    # Table 4: Regional breakdown
    if region_col and qty_col:
        agg = {"total_items": (qty_col, "sum")}
        if org_col:
            agg["practice_count"] = (org_col, "nunique")
        regional = df_agg.groupby(region_col).agg(**agg).reset_index()
        regional = regional.rename(columns={region_col: "region"})
        regional = regional.sort_values("total_items", ascending=False).head(100)
        gold_tables["regional_breakdown"] = regional
        log(f"Built regional_breakdown: {len(regional)} regions")

    # Table 5: EPS vs non-EPS
    eps_col = next((c for c in df_agg.columns if "eps" in c and c != qty_col), None)
    if eps_col and qty_col and date_col:
        monthly_eps = df_agg.groupby(date_col).agg(
            total_items=(qty_col, "sum"),
            total_eps_items=(eps_col, "sum")
        ).reset_index().rename(columns={date_col: "period"})
        monthly_eps["non_eps_items"] = monthly_eps["total_items"] - monthly_eps["total_eps_items"]
        monthly_eps["eps_pct"] = (monthly_eps["total_eps_items"] / monthly_eps["total_items"] * 100).round(2)
        gold_tables["eps_vs_non_eps"] = monthly_eps
        log(f"Built eps_vs_non_eps: {len(monthly_eps)} periods")

    # Table 6: Governance summary (all strings to avoid type issues)
    rows = [
        {"metric": "Total Records",    "value": str(len(df))},
        {"metric": "Total Items",      "value": str(int(df[qty_col].sum())) if qty_col else "N/A"},
        {"metric": "Unique Practices", "value": str(df[org_col].nunique()) if org_col else "N/A"},
        {"metric": "Date Range",       "value": f"{df[date_col].min()} to {df[date_col].max()}" if date_col else "N/A"},
        {"metric": "Months Covered",   "value": str(df[date_col].nunique()) if date_col else "N/A"},
        {"metric": "Null Rate (%)",    "value": str(round(df.isnull().sum().sum() / (len(df) * len(df.columns)) * 100, 2))},
        {"metric": "Pipeline Run At",  "value": datetime.now().isoformat()},
    ]
    gold_tables["governance_summary"] = pd.DataFrame(rows)
    log("Built governance_summary")

    return gold_tables

def save_gold_tables(gold_tables):
    for name, df in gold_tables.items():
        df.to_parquet(f"{GOLD_DIR}/{name}.parquet", index=False)
        df.to_csv(f"{GOLD_DIR}/{name}.csv", index=False)
        log(f"Saved gold table -> {GOLD_DIR}/{name} (.parquet + .csv)")

def run_gold():
    log("=" * 60)
    log("NHS SUPPLY CHAIN PIPELINE -- GOLD LAYER STARTED")
    log("=" * 60)
    df = load_all_silver()
    if df is None:
        return
    gold_tables = build_gold_tables(df)
    save_gold_tables(gold_tables)
    log("=" * 60)
    log(f"GOLD LAYER COMPLETE -- {len(gold_tables)} analytical table(s) ready")
    log(f"CSV files in {GOLD_DIR}/ are ready to load into Power BI")
    log("=" * 60)

if __name__ == "__main__":
    run_gold()
