import math
from datetime import datetime


REIMBURSEMENT_NOTES = {
    "MRI Scanner": "Based on CMS Medicare average reimbursement: $8,662/hr for MRI (6-8 scans/hr at $1,000–$1,500 per scan)",
    "CT Scanner": "Based on CMS Medicare average reimbursement: $6,200/hr for CT (8-10 scans/hr at $600–$800 per scan)",
    "Blood Analyzer": "Based on CMS Medicare average reimbursement: $2,400/hr for Blood Analyzer (high-throughput panel billing)",
    "Ultrasound": "Based on CMS Medicare average reimbursement: $1,800/hr for Ultrasound (3-4 studies/hr at $450–$600 per study)",
}

CRITICAL_KEYWORDS = ["emergency", "oncology"]


def calculate_impact(asset: dict) -> dict:
    failed_at = asset.get("failed_at")
    if failed_at is not None:
        delta = datetime.now() - failed_at
        hours_down_raw = delta.total_seconds() / 3600   # full precision for calculations
    else:
        hours_down_raw = 0.0

    hourly_revenue = asset.get("hourly_revenue_usd", 0)
    patients_per_hour = asset.get("patients_per_hour", 0)

    revenue_at_risk_usd = round(hours_down_raw * hourly_revenue, 2)
    patients_affected = math.ceil(hours_down_raw * patients_per_hour) if hours_down_raw > 0 else 0
    hours_down = round(hours_down_raw, 2)               # display: 2 decimal places

    department = asset.get("department", "").lower()
    if any(kw in department for kw in CRITICAL_KEYWORDS):
        clinical_priority = "CRITICAL"
    else:
        clinical_priority = "ROUTINE"

    asset_type = asset.get("asset_type", "")
    reimbursement_note = REIMBURSEMENT_NOTES.get(
        asset_type,
        f"Based on CMS Medicare average reimbursement rates for {asset_type}",
    )

    return {
        "hours_down": hours_down,
        "revenue_at_risk_usd": revenue_at_risk_usd,
        "patients_affected": patients_affected,
        "clinical_priority": clinical_priority,
        "reimbursement_note": reimbursement_note,
    }
