import os
import random
from datetime import datetime

import streamlit as st
from streamlit_autorefresh import st_autorefresh
import pandas as pd

from data.fleet import initialize_fleet, simulate_failure, restore_asset
from logic.impact import calculate_impact
from logic.router import find_alternatives, generate_rescheduling_plan
from logic.assistant import get_assistant_response

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Clinical Fleet Dispatcher",
    page_icon="🏥",
    layout="wide",
)

# ── Auto-refresh every 30 seconds ─────────────────────────────────────────────
# Returns an integer that increments only on genuine timer ticks, not button reruns
_refresh_count = st_autorefresh(interval=30000, key="autorefresh")

# ── Initialize fleet & persistent state ───────────────────────────────────────
initialize_fleet()

if "incident_log" not in st.session_state:
    st.session_state.incident_log = []

# Default ai_mode_enabled based on whether a Groq key is present
def _groq_key_present() -> bool:
    if os.environ.get("GROQ_API_KEY"):
        return True
    try:
        return bool(st.secrets.get("GROQ_API_KEY"))
    except Exception:
        return False

if "ai_mode_enabled" not in st.session_state:
    st.session_state.ai_mode_enabled = _groq_key_present()


# ── Incident logging helper (call BEFORE restore_asset) ───────────────────────
def _log_incident(asset_id: str):
    asset = st.session_state.fleet.get(asset_id, {})
    failed_at = asset.get("failed_at")
    now = datetime.now()
    duration_min = round((now - failed_at).total_seconds() / 60, 1) if failed_at else 0.0
    revenue = calculate_impact(asset)["revenue_at_risk_usd"] if failed_at else 0.0

    st.session_state.incident_log.append({
        "Asset ID":       asset_id,
        "Vendor":         asset.get("vendor", ""),
        "Type":           asset.get("asset_type", ""),
        "Failed At":      failed_at.strftime("%H:%M:%S") if failed_at else "—",
        "Restored At":    now.strftime("%H:%M:%S"),
        "Duration (min)": duration_min,
        "Revenue Impact": f"${revenue:,.2f}",
    })
    st.session_state.last_restore_alert = {
        "asset_id":     asset_id,
        "time":         now.strftime("%H:%M:%S"),
        "duration_min": duration_min,
        "revenue_usd":  revenue,
        "alert_set_at": now,
    }


# ── Background random auto-cycle ──────────────────────────────────────────────
# Only fires on genuine 30-second timer ticks, never on manual button reruns.
# skip_auto_cycle is set by the Reset button so the first post-reset rerun is clean.
_is_auto_tick = (_refresh_count != st.session_state.get("_last_refresh_count", -1))
st.session_state["_last_refresh_count"] = _refresh_count

if _is_auto_tick and not st.session_state.pop("skip_auto_cycle", False):
    for _aid, _asset in list(st.session_state.fleet.items()):
        if not _asset["is_failed"]:
            if random.random() < 0.20:
                simulate_failure(_aid)
        else:
            _failed_at = _asset.get("failed_at")
            if _failed_at:
                _elapsed = (datetime.now() - _failed_at).total_seconds()
                if _elapsed >= 120 and random.random() < 0.40:
                    _log_incident(_aid)
                    restore_asset(_aid)


# ── Zone 1: Header Strip ──────────────────────────────────────────────────────
st.markdown(
    """
    <div style="background-color:#0d1b2a; padding:14px 20px; border-radius:8px; margin-bottom:12px;">
        <span style="color:#ffffff; font-size:24px; font-weight:bold;">🏥 Clinical Fleet Dispatcher</span>
        <span style="color:#6b7a8d; font-size:13px; margin-left:12px;">| &nbsp; Operational Impact Intelligence</span>
    </div>
    """,
    unsafe_allow_html=True,
)

# Header metric row
m1, m2, m3, m4, m5 = st.columns([1, 1, 1, 1, 0.55])

m1.metric("🏨 Total Assets", len(st.session_state.fleet))
m2.metric(
    "⚠️ Assets at Risk",
    sum(1 for a in st.session_state.fleet.values() if a["is_failed"]),
)
m3.metric(
    "💚 Fleet Health Score",
    f"{int(sum(a['health_score'] for a in st.session_state.fleet.values()) / len(st.session_state.fleet))}/100",
)
_total_rev = sum(
    calculate_impact(a)["revenue_at_risk_usd"]
    for a in st.session_state.fleet.values()
    if a["is_failed"]
)
m4.metric("💰 Revenue at Risk", f"${_total_rev:,.0f}")

with m5:
    st.markdown("<div style='padding-top:22px;'>", unsafe_allow_html=True)
    if st.button("🔄 Reset Dashboard", use_container_width=True, type="secondary"):
        for k in list(st.session_state.keys()):
            del st.session_state[k]
        st.session_state["skip_auto_cycle"] = True
        st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)

# ── Restore notification banner ───────────────────────────────────────────────
restore_alert = st.session_state.get("last_restore_alert")
if restore_alert:
    age = (datetime.now() - restore_alert["alert_set_at"]).total_seconds()
    if age < 60:
        st.success(
            f"✅ **{restore_alert['asset_id']}** restored at **{restore_alert['time']}**. "
            f"Total incident duration: **{restore_alert['duration_min']} min**. "
            f"Revenue impact: **${restore_alert['revenue_usd']:,.2f}**. "
            f"Incident closed."
        )
    else:
        st.session_state.pop("last_restore_alert", None)

st.markdown("<hr style='margin:8px 0 16px 0; border-color:#e0e0e0;'>", unsafe_allow_html=True)

# ── Zone 2: Four-Tab Interface ────────────────────────────────────────────────
_log_count = len(st.session_state.incident_log)
_log_label = f"📂 Incident Log ({_log_count})" if _log_count else "📂 Incident Log"

tab_fleet, tab_impact, tab_log, tab_assistant = st.tabs(
    ["🗂️ Assets Fleet", "📊 Business Impact", _log_label, "🤖 Operations Assistant"]
)

# ═══════════════════════════════════════════════════════════════════════════════
# TAB 1 — Assets Fleet
# ═══════════════════════════════════════════════════════════════════════════════
with tab_fleet:

    st.markdown(
        """
        <style>
        div[data-testid="stButton"] > button {
            font-size: 11px !important;
            padding: 2px 10px !important;
            height: auto !important;
            min-height: 0 !important;
            line-height: 1.4 !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    COL_W = [1.6, 1.2, 1.4, 1.8, 0.7, 0.7, 0.7, 0.9, 1.0]

    STATUS_ROW_BG = {
        "Healthy":  "rgba(45, 160, 100, 0.12)",
        "Degraded": "rgba(231, 111, 51, 0.15)",
        "Down":     "rgba(214, 40, 40, 0.15)",
    }
    STATUS_BADGE_COLOR = {
        "Healthy":  "#1a7a4a",
        "Degraded": "#c05c00",
        "Down":     "#b00020",
    }

    # Header row
    hcols = st.columns(COL_W)
    headers = ["Asset ID", "Vendor", "Type", "Department", "Health", "Temp °C", "Duty %", "Status", "Action"]
    for col, label in zip(hcols, headers):
        col.markdown(
            f"<div style='font-size:11px; font-weight:700; opacity:0.55; "
            f"border-bottom:1px solid rgba(128,128,128,0.3); padding-bottom:5px; "
            f"letter-spacing:0.04em; text-transform:uppercase;'>{label}</div>",
            unsafe_allow_html=True,
        )

    st.markdown("<div style='margin-bottom:2px;'></div>", unsafe_allow_html=True)

    for asset in st.session_state.fleet.values():
        aid = asset["asset_id"]
        status = asset["status"]
        row_bg = STATUS_ROW_BG.get(status, "transparent")
        badge_color = STATUS_BADGE_COLOR.get(status, "#888")

        rcols = st.columns(COL_W)

        def _cell(col, value, bold=False, _bg=row_bg):
            weight = "600" if bold else "400"
            col.markdown(
                f"<div style='font-size:13px; font-weight:{weight}; color:inherit; "
                f"padding:7px 4px; background:{_bg}; border-radius:4px;'>{value}</div>",
                unsafe_allow_html=True,
            )

        _cell(rcols[0], aid, bold=True)
        _cell(rcols[1], asset["vendor"])
        _cell(rcols[2], asset["asset_type"])
        _cell(rcols[3], asset["department"])
        _cell(rcols[4], str(asset["health_score"]))
        _cell(rcols[5], f"{asset['core_temp_celsius']}°")
        _cell(rcols[6], f"{asset['duty_cycle_pct']}%")

        rcols[7].markdown(
            f"<div style='padding:7px 4px; background:{row_bg}; border-radius:4px;'>"
            f"<span style='background:{badge_color}; color:#fff; font-size:11px; "
            f"font-weight:700; padding:3px 9px; border-radius:10px; "
            f"white-space:nowrap;'>{status}</span>"
            f"</div>",
            unsafe_allow_html=True,
        )

        with rcols[8]:
            if not asset["is_failed"]:
                if st.button("⚡ Fail", key=f"fail_{aid}", type="primary"):
                    simulate_failure(aid)
                    st.rerun()
            else:
                if st.button("✅ Restore", key=f"restore_{aid}"):
                    _log_incident(aid)
                    restore_asset(aid)
                    st.rerun()

        st.markdown("<div style='margin-bottom:1px;'></div>", unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    st.caption(
        "Showing 5 representative assets across 4 vendors. "
        "Production deployment connects to full hospital CMMS inventory of 50–200+ devices."
    )

# ═══════════════════════════════════════════════════════════════════════════════
# TAB 2 — Business Impact
# ═══════════════════════════════════════════════════════════════════════════════
with tab_impact:

    failed_assets = {
        aid: a for aid, a in st.session_state.fleet.items() if a["is_failed"]
    }

    if not failed_assets:
        st.info(
            "ℹ️ No active failures. Go to the **Assets Fleet** tab and simulate a failure to see business impact."
        )
    else:
        impact_col, summary_col = st.columns([3, 2])

        with impact_col:
            for asset_id, asset in failed_assets.items():
                with st.expander(
                    f"❌ {asset['asset_id']} — {asset['vendor']} ({asset['asset_type']})",
                    expanded=False,
                ):
                    impact = calculate_impact(asset)

                    ic1, ic2, ic3 = st.columns(3)
                    ic1.metric("⏱️ Hours Down", f"{impact['hours_down']} hrs")
                    ic2.metric("💸 Revenue at Risk", f"${impact['revenue_at_risk_usd']:,.2f}")
                    ic3.metric("🧑‍⚕️ Patients Affected", impact["patients_affected"])

                    priority = impact["clinical_priority"]
                    if priority == "CRITICAL":
                        st.error("🔴 Clinical Priority: **CRITICAL** — Emergency/Oncology department. Escalate immediately.")
                    else:
                        st.warning("🟡 Clinical Priority: **ROUTINE** — Standard escalation protocol applies.")

                    st.caption(f"*{impact['reimbursement_note']}*")

                    st.markdown("**🔀 Rerouting Options**")
                    alternatives = find_alternatives(asset, st.session_state.fleet)

                    if alternatives:
                        for alt in alternatives:
                            avail_color = "#2d6a4f" if alt["availability_status"] == "Available" else "#e76f51"
                            with st.container(border=True):
                                ac1, ac2 = st.columns([3, 1])
                                with ac1:
                                    st.markdown(f"**{alt['asset_id']}** — {alt['vendor']}")
                                    st.markdown(
                                        f"📍 {alt['department']} &nbsp;·&nbsp; {alt['location']}<br>"
                                        f"Utilization: **{alt['duty_cycle_pct']}%** &nbsp;"
                                        f"<span style='background-color:{avail_color}; color:white; "
                                        f"padding:2px 8px; border-radius:10px; font-size:12px;'>"
                                        f"{alt['availability_status']}</span>",
                                        unsafe_allow_html=True,
                                    )
                                with ac2:
                                    plan_key = f"plan_{asset_id}_{alt['asset_id']}"
                                    show_key = f"show_plan_{asset_id}_{alt['asset_id']}"
                                    if st.button("📋 Generate Plan", key=plan_key, use_container_width=True):
                                        st.session_state[show_key] = True

                                if st.session_state.get(show_key):
                                    plan_df = generate_rescheduling_plan(
                                        asset_id,
                                        alt["asset_id"],
                                        asset["patients_per_hour"],
                                    )
                                    st.dataframe(
                                        plan_df.style.map(
                                            lambda v: "color:#2d6a4f; font-weight:bold;",
                                            subset=["Status"],
                                        ),
                                        use_container_width=True,
                                        hide_index=True,
                                    )
                    else:
                        st.error(
                            "⛔ No alternative assets available for this equipment type. "
                            "Escalate to regional network or external vendor."
                        )

        with summary_col:
            with st.container(border=True):
                st.markdown("### 📋 Active Failure Summary")

                total_rev = sum(calculate_impact(a)["revenue_at_risk_usd"] for a in failed_assets.values())
                total_patients = sum(calculate_impact(a)["patients_affected"] for a in failed_assets.values())

                st.metric("💰 Total Revenue at Risk", f"${total_rev:,.2f}")
                st.metric("🧑‍⚕️ Total Patients Affected", total_patients)

                st.markdown("---")
                st.markdown("**Failed Assets:**")
                for aid, asset in failed_assets.items():
                    imp = calculate_impact(asset)
                    st.markdown(f"- **{aid}** — {imp['hours_down']} hrs down")

                st.markdown("---")
                st.markdown("**⚡ Immediate Action Checklist**")
                st.markdown(
                    "- [ ] Notify biomedical engineering team\n"
                    "- [ ] Activate rerouting plan\n"
                    "- [ ] Contact scheduling coordinator\n"
                    "- [ ] Update CFO revenue impact report"
                )

# ═══════════════════════════════════════════════════════════════════════════════
# TAB 3 — Operations Assistant
# ═══════════════════════════════════════════════════════════════════════════════
with tab_assistant:

    fleet_context: dict = {
        aid: calculate_impact(a)
        for aid, a in st.session_state.fleet.items()
        if a["is_failed"]
    }

    # ── AI Mode toggle ─────────────────────────────────────────────────────────
    _has_key = _groq_key_present()
    ai_enabled = st.toggle(
        "🤖 AI Mode",
        value=st.session_state.ai_mode_enabled,
        key="ai_mode_toggle",
        disabled=not _has_key,
    )
    st.session_state.ai_mode_enabled = ai_enabled

    if not _has_key:
        st.caption("Add your `GROQ_API_KEY` to `.streamlit/secrets.toml` to enable AI mode.")
    elif not ai_enabled:
        st.caption("Using keyword matching mode. Toggle AI Mode on for AI-generated responses.")

    st.markdown("<div style='margin-bottom:6px;'></div>", unsafe_allow_html=True)

    user_input = st.text_input(
        "Ask the assistant",
        value=st.session_state.get("assistant_query", ""),
        placeholder="Ask about revenue impact, patients, rerouting, or next steps...",
        label_visibility="collapsed",
        key="assistant_input",
    )

    qb1, qb2, qb3 = st.columns(3)
    with qb1:
        if st.button("💰 What is the revenue impact?", use_container_width=True):
            st.session_state["assistant_query"] = "What is the revenue impact?"
            st.rerun()
    with qb2:
        if st.button("🧑‍⚕️ How many patients are affected?", use_container_width=True):
            st.session_state["assistant_query"] = "How many patients are affected?"
            st.rerun()
    with qb3:
        if st.button("📋 What should I do next?", use_container_width=True):
            st.session_state["assistant_query"] = "What should I do next?"
            st.rerun()

    active_query = user_input.strip() if user_input.strip() else st.session_state.get("assistant_query", "")

    if active_query:
        response, used_ai, ai_failed = get_assistant_response(active_query, fleet_context)
        st.info(response)
        if ai_failed:
            st.warning("⚠️ AI unavailable — showing keyword response.", icon="⚠️")

        if st.button("✖ Clear", key="clear_assistant"):
            st.session_state["assistant_query"] = ""
            st.rerun()

    st.markdown("---")
    st.markdown("**📡 Current Fleet Context (what the assistant is reasoning over)**")

    ctx_rows = []
    for aid, asset in st.session_state.fleet.items():
        ctx_rows.append({
            "Asset ID":        aid,
            "Type":            asset["asset_type"],
            "Department":      asset["department"],
            "Status":          asset["status"],
            "Failed":          "Yes" if asset["is_failed"] else "No",
            "Hours Down":      calculate_impact(asset)["hours_down"] if asset["is_failed"] else "—",
            "Revenue at Risk": f"${calculate_impact(asset)['revenue_at_risk_usd']:,.2f}" if asset["is_failed"] else "—",
        })
    st.dataframe(pd.DataFrame(ctx_rows), use_container_width=True, hide_index=True)

# ═══════════════════════════════════════════════════════════════════════════════
# TAB 4 — Incident Log
# ═══════════════════════════════════════════════════════════════════════════════
with tab_log:

    if not st.session_state.incident_log:
        st.info("📭 No closed incidents yet. Incidents are logged here automatically when a failed asset is restored — either manually or by the background simulation.")
    else:
        log = st.session_state.incident_log

        # ── Summary metrics strip ──────────────────────────────────────────────
        total_incidents = len(log)
        total_revenue_closed = sum(
            float(e["Revenue Impact"].replace("$", "").replace(",", ""))
            for e in log
        )
        avg_duration = round(sum(e["Duration (min)"] for e in log) / total_incidents, 1)

        lc1, lc2, lc3 = st.columns(3)
        lc1.metric("📋 Total Incidents", total_incidents)
        lc2.metric("💰 Total Revenue Impact Closed", f"${total_revenue_closed:,.2f}")
        lc3.metric("⏱️ Avg Incident Duration", f"{avg_duration} min")

        st.markdown("<br>", unsafe_allow_html=True)

        # ── Full log table ─────────────────────────────────────────────────────
        log_df = pd.DataFrame(log[::-1])   # most recent first
        st.dataframe(log_df, use_container_width=True, hide_index=True)
        st.caption(f"{total_incidents} incident(s) recorded this session.")
