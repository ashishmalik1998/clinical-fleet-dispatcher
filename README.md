# 🏥 Clinical Fleet Dispatcher

> Hospital equipment downtime intelligence platform — live asset monitoring, revenue-at-risk calculation, patient impact tracking, and AI-powered operations assistant built with Streamlit.

***

## 🎯 The Problem

When a hospital MRI or CT scanner goes down, the biomedical team gets an alert. But the operations director — the person who needs to act on it — finds out an hour later, after patients have already arrived for cancelled appointments, revenue has been lost, and the rerouting window has closed.

**Clinical Fleet Dispatcher closes that gap.** It translates equipment failure signals into business-language decisions, delivered to the right person in real time.

***

## ✨ Features

- **Live Asset Monitoring** — Real-time status tracking across all medical imaging and lab equipment
- **Revenue-at-Risk Calculator** — Calculates financial impact as downtime accumulates, updated every 30 seconds
- **Patient Impact Tracking** — Tracks affected patients per asset based on throughput rates
- **AI Operations Assistant** — Ask natural language questions about current fleet status and get actionable recommendations
- **Dual Assistant Modes** — AI mode (powered by Groq LLaMA 3) with automatic fallback to keyword mode — works with or without an API key
- **Manual Simulation Controls** — Simulate failures and restorations on demand for demos and training
- **Incident Log** — Auto-generated recovery banners with duration and revenue impact when assets come back online

***

## 🖥️ Demo

### Asset Fleet Tab
Monitor all equipment in real time. Red = failed, green = operational. See time down and revenue accumulating live.

### Business Impact Tab
Total revenue at risk and patients affected across all current incidents, updated every 30 seconds.

### Operations Assistant Tab
Ask questions in plain English:
- *"Which assets are currently down?"*
- *"How much revenue are we losing right now?"*
- *"What should I do about the MRI being down?"*
- *"Should I cancel the afternoon radiology block?"*

***

## 🚀 Getting Started

### Prerequisites

- Python 3.9 or higher
- pip

### Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/clinical-fleet-dispatcher.git
cd clinical-fleet-dispatcher

# Install dependencies
pip install -r requirements.txt

# Run the app
streamlit run app.py
```

The app runs immediately in **Keyword Mode** with no API key required.

***

## 🤖 Enabling AI Mode (Optional)

To unlock the Groq-powered AI assistant:

1. Get a free API key at [console.groq.com](https://console.groq.com) — takes 2 minutes, no credit card required
2. Copy the example secrets file:
   ```bash
   cp .streamlit/secrets.toml.example .streamlit/secrets.toml
   ```
3. Add your key to `.streamlit/secrets.toml`:
   ```toml
   GROQ_API_KEY = "your_groq_api_key_here"
   ```
4. Restart the app — AI Mode will activate automatically

> **No key? No problem.** The app works fully in Keyword Mode out of the box. AI Mode is an optional upgrade.

***

## 🏗️ Architecture

```
clinical-fleet-dispatcher/
├── app.py                          # Main Streamlit application
├── requirements.txt                # Python dependencies
├── .streamlit/
│   ├── secrets.toml.example        # API key template (safe to commit)
│   └── secrets.toml                # Your actual keys (gitignored)
└── README.md
```

### How the AI Assistant Works

The Operations Assistant supports two modes:

| Mode | How it works | Requires |
|------|-------------|----------|
| **AI Mode** | Sends live fleet context + user question to Groq LLaMA 3 (llama3-8b-8192). Retrieves current asset state at query time — revenue, duration, patients affected — and injects it as structured context into the LLM prompt. | Groq API key |
| **Keyword Mode** | Rule-based keyword matching against live session state. Deterministic, works offline, never fails. | Nothing |

If AI Mode is enabled but the API call fails, the assistant silently falls back to Keyword Mode and shows an amber warning.

***

## 💡 Product Context

This project was built as a portfolio piece targeting operations intelligence tooling for mid-size hospitals (200–500 beds). 

**The market gap:** CMMS tools alert biomedical engineers when equipment fails. OEM tools like GE OnWatch alert on device degradation. Neither translates that signal into a business decision for the operations director. Clinical Fleet Dispatcher is that translation layer — from technical event to financial consequence to recommended action.

**The realistic go-to-market path** for a product like this is not direct hospital sales (procurement cycles are 12–18 months) but licensing to OEM vendors like Roche or Siemens who already have hospital relationships and can bundle it into existing enterprise contracts.

***

## 🔧 Configuration

### Asset Configuration
Assets and their revenue rates are configured in `app.py`. Default assets include:

| Asset | Type | Hourly Revenue |
|-------|------|---------------|
| RAD-MRI-01, RAD-MRI-02 | MRI Scanner | ~$866/hr |
| IMG-CT-01 | CT Scanner | ~$480/hr |
| IMG-US-01 | Ultrasound | ~$240/hr |
| LAB-ANA-01 | Lab Analyzer | ~$200/hr |

### Simulation Settings
- Assets auto-fail and auto-recover on a randomized cycle
- Minimum failure duration before auto-recovery: 3 minutes
- Revenue and patient impact update every 30 seconds
- Manual Simulate Failure / Restore controls always available

***

## 🛠️ Built With

- [Streamlit](https://streamlit.io) — App framework
- [Groq](https://console.groq.com) — LLM inference (LLaMA 3, optional)
- [Plotly](https://plotly.com) — Charts and visualizations
- [Pandas](https://pandas.pydata.org) — Data handling

***

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.

***

## 🙋 About

Built by a PM learner exploring the intersection of hospital operations, medical device telemetry, and product-led AI tooling.

Connect on [LinkedIn](https://linkedin.com/in/yourprofile) to discuss the product thinking behind this project.
