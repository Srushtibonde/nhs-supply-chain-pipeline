"""
NHS Supply Chain Analytics Pipeline
Script 5: Streaming Layer (Event-driven ingestion simulation)
Simulates Azure Event Hubs / real-time supply chain alerts
"""

import json
import time
import random
import os
import threading
from datetime import datetime
from collections import deque

LOG_DIR      = "logs"
STREAM_DIR   = "data/streaming"
os.makedirs(STREAM_DIR, exist_ok=True)
os.makedirs(LOG_DIR, exist_ok=True)

# ── Simulated NHS supply chain event types ─────────────────────
DRUG_NAMES = [
    "Amoxicillin 500mg", "Metformin 500mg", "Atorvastatin 20mg",
    "Omeprazole 20mg", "Amlodipine 5mg", "Lisinopril 10mg",
    "Levothyroxine 50mcg", "Salbutamol 100mcg inhaler",
    "Sertraline 50mg", "Paracetamol 500mg"
]
SUPPLIERS   = ["Supplier_A", "Supplier_B", "Supplier_C", "PharmaCo_UK", "MedSupply_Ltd"]
NHS_TRUSTS  = ["NHS_Birmingham", "NHS_Leeds", "NHS_Manchester", "NHS_London_NW", "NHS_Sheffield"]
EVENT_TYPES = ["order_placed", "order_fulfilled", "stock_alert", "delivery_confirmed", "quality_flag"]

def log(message, level="INFO"):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    entry = f"[{timestamp}] [{level}] {message}"
    print(entry)
    with open(f"{LOG_DIR}/streaming.log", "a", encoding="utf-8") as f:
        f.write(entry + "\n")

# ── Event generator (simulates Event Hub producer) ─────────────
def generate_event():
    event_type = random.choice(EVENT_TYPES)
    qty        = random.randint(10, 500)
    unit_cost  = round(random.uniform(0.5, 25.0), 2)

    event = {
        "event_id":    f"EVT_{datetime.now().strftime('%Y%m%d%H%M%S%f')}",
        "event_type":  event_type,
        "timestamp":   datetime.now().isoformat(),
        "drug_name":   random.choice(DRUG_NAMES),
        "supplier":    random.choice(SUPPLIERS),
        "nhs_trust":   random.choice(NHS_TRUSTS),
        "quantity":    qty,
        "unit_cost":   unit_cost,
        "total_value": round(qty * unit_cost, 2),
        "priority":    random.choice(["LOW", "MEDIUM", "HIGH"]),
    }

    # Add anomaly flag for stock alerts
    if event_type == "stock_alert":
        event["alert_level"] = random.choice(["WARNING", "CRITICAL"])
        event["stock_days_remaining"] = random.randint(1, 14)

    return event

# ── Stream processor (simulates Event Hub consumer) ────────────
class StreamProcessor:
    def __init__(self, window_size=20):
        self.buffer      = deque(maxlen=window_size)
        self.total_value = 0
        self.event_count = 0
        self.alerts      = []

    def process(self, event):
        self.buffer.append(event)
        self.event_count += 1
        self.total_value += event.get("total_value", 0)

        # Real-time anomaly detection
        if event.get("alert_level") == "CRITICAL":
            self.alerts.append(event)
            log(f"[ALERT] CRITICAL STOCK ALERT: {event['drug_name']} at {event['nhs_trust']} "
                f"— {event.get('stock_days_remaining')} days remaining", level="ALERT")

        if event.get("priority") == "HIGH" and event["total_value"] > 3000:
            log(f"[WARN] HIGH VALUE ORDER: {event['drug_name']} | £{event['total_value']:,.2f} "
                f"from {event['supplier']}", level="ALERT")

    def get_window_stats(self):
        if not self.buffer:
            return {}
        values = [e["total_value"] for e in self.buffer]
        return {
            "window_events":    len(self.buffer),
            "window_avg_value": round(sum(values) / len(values), 2),
            "window_max_value": max(values),
            "total_processed":  self.event_count,
            "total_value_gbp":  round(self.total_value, 2),
            "active_alerts":    len(self.alerts),
        }

# ── Main streaming simulation ──────────────────────────────────
def run_stream(duration_seconds=30, events_per_second=2):
    log("=" * 60)
    log("NHS SUPPLY CHAIN — STREAMING LAYER STARTED")
    log(f"Simulating {events_per_second} events/sec for {duration_seconds}s")
    log("=" * 60)

    processor  = StreamProcessor()
    all_events = []
    end_time   = time.time() + duration_seconds

    try:
        while time.time() < end_time:
            # Generate and process event
            event = generate_event()
            processor.process(event)
            all_events.append(event)

            # Print every 5th event
            if processor.event_count % 5 == 0:
                stats = processor.get_window_stats()
                log(f"  Stream window | events:{stats['window_events']} | "
                    f"avg_value:£{stats['window_avg_value']} | "
                    f"total_processed:{stats['total_processed']}")

            time.sleep(1 / events_per_second)

    except KeyboardInterrupt:
        log("Stream stopped by user")

    # Save streamed events to file (simulates Event Hub checkpoint)
    out_path = f"{STREAM_DIR}/stream_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(out_path, "w") as f:
        json.dump(all_events, f, indent=2)

    final_stats = processor.get_window_stats()
    log("=" * 60)
    log(f"STREAMING COMPLETE")
    log(f"  Total events processed: {final_stats['total_processed']}")
    log(f"  Total value streamed:   £{final_stats['total_value_gbp']:,.2f}")
    log(f"  Critical alerts fired:  {final_stats['active_alerts']}")
    log(f"  Events saved →          {out_path}")
    log("=" * 60)

    return all_events

if __name__ == "__main__":
    run_stream(duration_seconds=30, events_per_second=2)
