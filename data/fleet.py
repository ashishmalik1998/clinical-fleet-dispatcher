import copy
from datetime import datetime
import streamlit as st

BASE_FLEET = {
    "RAD-MRI-01": {
        "asset_id": "RAD-MRI-01",
        "vendor": "Siemens",
        "asset_type": "MRI Scanner",
        "department": "North Wing Radiology",
        "location": "Building A Floor 2",
        "hourly_revenue_usd": 8662,
        "patients_per_hour": 4,   # MRI: 4 patients/hr
        "health_score": 87,
        "core_temp_celsius": 68,
        "duty_cycle_pct": 71,
        "status": "Healthy",
        "is_failed": False,
        "failed_at": None,
    },
    "RAD-MRI-02": {
        "asset_id": "RAD-MRI-02",
        "vendor": "GE Healthcare",
        "asset_type": "MRI Scanner",
        "department": "South Campus Imaging",
        "location": "Building C Floor 1",
        "hourly_revenue_usd": 8662,
        "patients_per_hour": 4,   # MRI: 4 patients/hr
        "health_score": 92,
        "core_temp_celsius": 65,
        "duty_cycle_pct": 68,
        "status": "Healthy",
        "is_failed": False,
        "failed_at": None,
    },
    "LAB-ANA-01": {
        "asset_id": "LAB-ANA-01",
        "vendor": "Roche",
        "asset_type": "Blood Analyzer",
        "department": "Central Lab",
        "location": "Building B Floor 1",
        "hourly_revenue_usd": 2400,
        "patients_per_hour": 15,  # Lab Analyzer: 15 patients/hr
        "health_score": 78,
        "core_temp_celsius": 42,
        "duty_cycle_pct": 83,
        "status": "Healthy",
        "is_failed": False,
        "failed_at": None,
    },
    "IMG-CT-01": {
        "asset_id": "IMG-CT-01",
        "vendor": "Philips",
        "asset_type": "CT Scanner",
        "department": "Emergency Department",
        "location": "Building A Floor 1",
        "hourly_revenue_usd": 6200,
        "patients_per_hour": 7,   # CT Scanner: 7 patients/hr
        "health_score": 85,
        "core_temp_celsius": 71,
        "duty_cycle_pct": 75,
        "status": "Healthy",
        "is_failed": False,
        "failed_at": None,
    },
    "IMG-US-01": {
        "asset_id": "IMG-US-01",
        "vendor": "GE Healthcare",
        "asset_type": "Ultrasound",
        "department": "Obstetrics",
        "location": "Building D Floor 3",
        "hourly_revenue_usd": 1800,
        "patients_per_hour": 9,   # Ultrasound: 9 patients/hr
        "health_score": 95,
        "core_temp_celsius": 38,
        "duty_cycle_pct": 45,
        "status": "Healthy",
        "is_failed": False,
        "failed_at": None,
    },
}


def initialize_fleet():
    if "fleet" not in st.session_state:
        st.session_state.fleet = copy.deepcopy(BASE_FLEET)


def simulate_failure(asset_id: str):
    if asset_id in st.session_state.fleet:
        st.session_state.fleet[asset_id]["is_failed"] = True
        st.session_state.fleet[asset_id]["status"] = "Down"
        st.session_state.fleet[asset_id]["failed_at"] = datetime.now()


def restore_asset(asset_id: str):
    if asset_id in st.session_state.fleet:
        st.session_state.fleet[asset_id]["is_failed"] = False
        st.session_state.fleet[asset_id]["status"] = "Healthy"
        st.session_state.fleet[asset_id]["failed_at"] = None
