from datetime import datetime, timedelta
import pandas as pd
import streamlit as st


def find_alternatives(failed_asset: dict, fleet: dict) -> list[dict]:
    failed_type = failed_asset.get("asset_type")
    failed_id = failed_asset.get("asset_id")
    alternatives = []

    for asset_id, asset in fleet.items():
        if asset_id == failed_id:
            continue
        if asset.get("asset_type") == failed_type and not asset.get("is_failed", False):
            duty_cycle = asset.get("duty_cycle_pct", 100)
            availability_status = "Available" if duty_cycle < 70 else "Limited"
            alternatives.append(
                {
                    "asset_id": asset_id,
                    "vendor": asset.get("vendor", ""),
                    "department": asset.get("department", ""),
                    "location": asset.get("location", ""),
                    "duty_cycle_pct": duty_cycle,
                    "availability_status": availability_status,
                }
            )

    return alternatives


def generate_rescheduling_plan(
    failed_asset_id: str,
    alternative_asset_id: str,
    patients_per_hour: int,
) -> pd.DataFrame:
    now = datetime.now()
    rows = []

    for i in range(1, 6):
        slot_time = (now + timedelta(hours=i)).strftime("%H:%M")
        rows.append(
            {
                "Slot Time": slot_time,
                "Original Machine": failed_asset_id,
                "Reassigned To": alternative_asset_id,
                "Patient Count": patients_per_hour,
                "Status": "✅ Rescheduled",
            }
        )

    return pd.DataFrame(rows)
