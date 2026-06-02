import os

import streamlit as st

from logic.router import find_alternatives

# ── Keyword lists ─────────────────────────────────────────────────────────────
COST_KEYWORDS = [
    "cost", "revenue", "money", "financial", "dollars", "losing",
    "loss", "impact", "expensive", "budget", "charge", "bill",
]
PATIENT_KEYWORDS = [
    "patient", "appointment", "reschedule", "backlog", "waiting",
    "people", "volume", "capacity", "delay", "queue", "affected",
]
PRIORITY_KEYWORDS = [
    "priority", "critical", "urgent", "oncology", "emergency",
]
ACTION_KEYWORDS = [
    "fix", "restore", "repair", "action", "do", "next", "steps",
    "recommend", "suggest", "advise", "plan", "now", "should", "help",
]
REROUTE_KEYWORDS = [
    "alternative", "reroute", "available", "capacity", "other machine",
    "redirect", "transfer", "send", "nearby", "closest", "where",
]
STATUS_KEYWORDS = [
    "status", "down", "broken", "offline", "working", "operational",
    "failed", "current",
]


# ── Groq AI response ──────────────────────────────────────────────────────────
def _get_groq_key() -> str | None:
    try:
        return st.secrets.get("GROQ_API_KEY")
    except Exception:
        pass
    return os.environ.get("GROQ_API_KEY")


def _build_fleet_context_string(fleet_context: dict) -> str:
    if not fleet_context:
        return "No assets are currently failed. All equipment is operational."
    lines = []
    for asset_id, ctx in fleet_context.items():
        lines.append(
            f"- {asset_id}: DOWN for {ctx['hours_down']} hrs | "
            f"Revenue at risk: ${ctx['revenue_at_risk_usd']:,.2f} | "
            f"Patients affected: {ctx['patients_affected']} | "
            f"Priority: {ctx['clinical_priority']}"
        )
    return "\n".join(lines)


def _call_groq(user_question: str, fleet_context: dict) -> tuple[str, bool]:
    """Returns (response_text, used_ai). Falls back to keyword on any error."""
    try:
        from groq import Groq  # lazy import — only needed in AI mode

        api_key = _get_groq_key()
        if not api_key:
            raise ValueError("No API key")

        client = Groq(api_key=api_key)
        fleet_str = _build_fleet_context_string(fleet_context)

        completion = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are an operations assistant for a hospital equipment monitoring system. "
                        "Answer in 2-3 concise sentences using specific numbers from the context provided. "
                        "Be direct and actionable.\n\n"
                        f"Current fleet status:\n{fleet_str}"
                    ),
                },
                {"role": "user", "content": user_question},
            ],
            max_tokens=300,
            temperature=0.3,
        )
        return completion.choices[0].message.content.strip(), True
    except Exception:
        return _keyword_response(user_question, fleet_context), False


# ── Keyword response engine ───────────────────────────────────────────────────
def _keyword_response(user_question: str, fleet_context: dict) -> str:
    if not fleet_context:
        return (
            "No active failures detected. All assets are currently operational. "
            "Use the **⚡ Fail** button on any asset in the Assets Fleet tab to test the system."
        )

    q = user_question.lower()

    if any(kw in q for kw in STATUS_KEYWORDS):
        lines = []
        for asset_id, ctx in fleet_context.items():
            lines.append(
                f"- **{asset_id}** — Down for **{ctx['hours_down']} hrs** | "
                f"Revenue at risk: **${ctx['revenue_at_risk_usd']:,.2f}** | "
                f"Patients affected: **{ctx['patients_affected']}**"
            )
        return (
            f"**Active Failures ({len(fleet_context)} asset(s) down):**\n"
            + "\n".join(lines)
        )

    if any(kw in q for kw in COST_KEYWORDS):
        total_revenue = sum(ctx.get("revenue_at_risk_usd", 0) for ctx in fleet_context.values())
        top_id, top_ctx = max(fleet_context.items(), key=lambda x: x[1].get("revenue_at_risk_usd", 0))
        top_revenue = top_ctx.get("revenue_at_risk_usd", 0)
        top_rate = _get_hourly_rate(top_id)
        return (
            f"**Total Revenue at Risk:** ${total_revenue:,.2f} across {len(fleet_context)} failed asset(s).\n\n"
            f"**Highest Loss Asset:** {top_id} is causing the most loss at **${top_revenue:,.2f}** "
            f"(running at {top_rate}/hr based on CMS Medicare average reimbursement rates).\n\n"
            f"Every additional hour of downtime compounds this figure. Immediate escalation to biomedical engineering is recommended."
        )

    if any(kw in q for kw in PATIENT_KEYWORDS):
        total_patients = sum(ctx.get("patients_affected", 0) for ctx in fleet_context.values())
        fleet = st.session_state.get("fleet", {})
        reroute_options = []
        for asset_id in fleet_context:
            if asset_id in fleet:
                alts = find_alternatives(fleet[asset_id], fleet)
                if alts:
                    available = [a for a in alts if a["availability_status"] == "Available"]
                    reroute_options.append(
                        f"  - **{asset_id}** → reroute to "
                        f"{', '.join(a['asset_id'] for a in available) if available else 'Limited options only'}"
                    )
        reroute_str = "\n".join(reroute_options) if reroute_options else "  - No same-type alternatives currently available."
        return (
            f"**Total Patient Backlog:** {total_patients} patient(s) affected across all active failures.\n\n"
            f"**Rerouting Alternatives Available:**\n{reroute_str}\n\n"
            f"Use the Rerouting Options panel on each failure card to generate a full rescheduling plan."
        )

    if any(kw in q for kw in PRIORITY_KEYWORDS):
        lines = []
        for asset_id, ctx in fleet_context.items():
            priority = ctx.get("clinical_priority", "ROUTINE")
            flag = "🔴 CRITICAL" if priority == "CRITICAL" else "🟡 ROUTINE"
            lines.append(f"  - **{asset_id}:** {flag}")
        return (
            f"**Clinical Priority Classifications:**\n" + "\n".join(lines) + "\n\n"
            f"Departments tagged **Emergency** or **Oncology** are classified as **CRITICAL** because failures in these "
            f"units directly impact time-sensitive or life-critical patient care pathways. Any downtime in these "
            f"departments triggers an immediate escalation protocol and must be resolved within 1 hour."
        )

    if any(kw in q for kw in ACTION_KEYWORDS):
        asset_ids = ", ".join(fleet_context.keys())
        first_asset_id = next(iter(fleet_context))
        failed_at = st.session_state.fleet.get(first_asset_id, {}).get("failed_at")
        failure_time_str = failed_at.strftime("%Y-%m-%d %H:%M:%S") if failed_at else "Unknown"
        return (
            f"**Recommended Action Sequence for Active Failure(s): {asset_ids}**\n\n"
            f"1. **Notify Biomedical Engineering** — Log asset ID `{first_asset_id}` with failure timestamp {failure_time_str}. "
            f"Assign a priority ticket for physical inspection.\n\n"
            f"2. **Activate Rerouting Plan** — Navigate to the Rerouting Options panel and select the identified "
            f"alternative asset. Generate and confirm the rescheduling plan.\n\n"
            f"3. **Contact Scheduling Team** — Instruct the scheduling coordinator to begin patient rerouting. "
            f"Prioritize any CRITICAL department appointments first.\n\n"
            f"4. **Update CFO Dashboard** — Record the projected revenue impact from the Business Impact panel "
            f"and flag it in the daily financial report for executive visibility."
        )

    if any(kw in q for kw in REROUTE_KEYWORDS):
        fleet = st.session_state.get("fleet", {})
        lines = []
        for asset_id in fleet_context:
            if asset_id in fleet:
                alts = find_alternatives(fleet[asset_id], fleet)
                if alts:
                    for alt in alts:
                        status_icon = "🟢" if alt["availability_status"] == "Available" else "🟠"
                        lines.append(
                            f"  - {status_icon} **{alt['asset_id']}** ({alt['vendor']}) — "
                            f"{alt['department']}, {alt['location']} | "
                            f"Utilization: {alt['duty_cycle_pct']}% | {alt['availability_status']}"
                        )
                else:
                    lines.append(f"  - **{asset_id}**: No same-type alternatives found in fleet.")
        alts_str = "\n".join(lines) if lines else "  - No alternatives currently available."
        return (
            f"**Available Alternative Assets for Failed Equipment:**\n{alts_str}\n\n"
            f"Assets marked **Available** have utilization below 70% and can absorb additional load. "
            f"Assets marked **Limited** are above 70% utilization — use with caution and monitor for overload."
        )

    return (
        "Try asking about: **asset status**, **revenue impact**, **affected patients**, "
        "**rerouting options**, or **recommended actions**."
    )


# ── Public entry point ────────────────────────────────────────────────────────
def get_assistant_response(user_question: str, fleet_context: dict) -> tuple[str, bool, bool]:
    """
    Returns (response_text, used_ai, ai_failed).
    - used_ai=True  → response came from Groq LLM
    - ai_failed=True → Groq was attempted but fell back to keyword mode
    """
    ai_enabled = st.session_state.get("ai_mode_enabled", False)

    if ai_enabled:
        response, used_ai = _call_groq(user_question, fleet_context)
        ai_failed = ai_enabled and not used_ai
        return response, used_ai, ai_failed

    return _keyword_response(user_question, fleet_context), False, False


def _get_hourly_rate(asset_id: str) -> str:
    fleet = st.session_state.get("fleet", {})
    asset = fleet.get(asset_id, {})
    rate = asset.get("hourly_revenue_usd", 0)
    return f"${rate:,}"
