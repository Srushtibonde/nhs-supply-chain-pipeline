"""
NHS Supply Chain Analytics Pipeline
Script 4: Pipeline Orchestrator
Simulates Azure Data Factory pipeline trigger & monitoring
"""

import time
import json
import os
from datetime import datetime

LOG_DIR = "logs"
os.makedirs(LOG_DIR, exist_ok=True)

def log(message, level="INFO"):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    entry = f"[{timestamp}] [{level}] {message}"
    print(entry)
    with open(f"{LOG_DIR}/pipeline.log", "a", encoding="utf-8") as f:
        f.write(entry + "\n")

def run_stage(stage_name, module_path):
    """Run a pipeline stage and track timing + status"""
    log(f">>> Starting stage: {stage_name}")
    start = time.time()
    status = "SUCCESS"
    error  = None

    try:
        import importlib.util
        spec   = importlib.util.spec_from_file_location(stage_name, module_path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        # Call the run_ function for each stage
        run_fn = getattr(module, f"run_{stage_name}", None)
        if run_fn:
            run_fn()
        else:
            log(f"No run_{stage_name}() function found in {module_path}", level="WARNING")

    except Exception as e:
        status = "FAILED"
        error  = str(e)
        log(f"[FAIL] Stage {stage_name} failed: {e}", level="ERROR")

    elapsed = round(time.time() - start, 2)
    log(f"{'[OK]' if status == 'SUCCESS' else '[FAIL]'} Stage {stage_name}: {status} in {elapsed}s")

    return {
        "stage":      stage_name,
        "status":     status,
        "elapsed_s":  elapsed,
        "error":      error,
        "ran_at":     datetime.now().isoformat()
    }

def run_pipeline():
    print("\n" + "=" * 60)
    print("  NHS SUPPLY CHAIN ANALYTICS PIPELINE")
    print("  Orchestrator — simulating Azure Data Factory trigger")
    print("=" * 60 + "\n")

    pipeline_start = time.time()

    stages = [
        ("ingestion",  "1_ingest.py"),
        ("cleansing",  "2_cleanse.py"),
        ("gold",       "3_gold.py"),
    ]

    run_log = []
    for stage_name, module_path in stages:
        result = run_stage(stage_name, module_path)
        run_log.append(result)
        if result["status"] == "FAILED":
            log(f"Pipeline halted at stage: {stage_name}", level="ERROR")
            break
        print()

    # ── Pipeline run report ────────────────────────────────────
    total_elapsed = round(time.time() - pipeline_start, 2)
    passed = sum(1 for r in run_log if r["status"] == "SUCCESS")

    report = {
        "pipeline":        "NHS Supply Chain Analytics",
        "run_at":          datetime.now().isoformat(),
        "total_elapsed_s": total_elapsed,
        "stages_passed":   passed,
        "stages_total":    len(stages),
        "overall_status":  "SUCCESS" if passed == len(stages) else "PARTIAL_FAILURE",
        "stage_results":   run_log
    }

    report_path = f"{LOG_DIR}/pipeline_run_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(report_path, "w") as f:
        json.dump(report, f, indent=2)

    print("\n" + "=" * 60)
    print(f"  PIPELINE {'[OK] COMPLETE' if report['overall_status'] == 'SUCCESS' else '[FAIL] FAILED'}")
    print(f"  {passed}/{len(stages)} stages passed | Total time: {total_elapsed}s")
    print(f"  Run report saved → {report_path}")
    print("=" * 60 + "\n")

    return report

if __name__ == "__main__":
    run_pipeline()
