# 📡 SpendSignal AI — CFO Spend Risk Early-Warning Radar

SpendSignal AI is an AI-powered, early-warning macroeconomic risk and market intelligence agent designed for B2B corporate finance teams. 

While standard finance platforms audit budgets based on internal, backward-looking invoices, **SpendSignal AI acts as a forward-looking early-warning radar**. It continuously monitors global macroeconomic events (freight surcharges, SaaS inflation index rises, energy spikes, airline strikes), quantifies them into real-time Risk Scores, synthesizes executive summaries using Google's Gemini LLM, and triggers actionable spend control playbooks.

---

## 🏗️ System Architecture

```mermaid
graph TD
    A[Global Headlines] -->|Ingestion Service| B(src/ingestion.py)
    B -->|Layer 1: GDELT 2.0 Doc API| C{Active HTTP Link Verifier}
    B -->|Layer 2: Google News RSS| C
    B -->|Layer 3: Yahoo Finance Fallbacks| C
    C -->|Rejects 404/401 Paywalls| D[(spendsignal.db)]
    D -->|Layer 4: Risk Index Engine| E(src/scoring.py)
    E -->|Weighted 1-100 Score| D
    D -->|Layer 5: AI Analyst Brief| F(src/ai_agent.py)
    F -->|Google Gemini API| D
    D -->|Layer 6: Theme-Responsive UI| G[dashboard.py]
    G -->|Streamlit Dashboard| H[Active B2B CFO Playbook]
```

---

## 🌟 Advanced Technical Highlights

1. **Multi-Layer Resilient Ingestion**: Ping GDELT 2.0 with browser-mimicking headers to bypass Cloudflare WAF blocks. If rate-limits occur, the service instantly shifts to a custom-engineered **Google News XML RSS Search Ingestor** to pull live, current global B2B finance news.
2. **Dynamic Link Verification Engine**: Prior to saving, every URL undergoes a real-time HTTP handshake validation check. Paywalled pages (`401/403`) and broken links (`404`) are programmatically filtered out and excluded, creating a **self-cleaning database ledger** with 100% active, free-to-read links.
3. **Volatility-Weighted Risk Scoring**: Counts news frequency per category and applies custom weights reflecting real-world macroeconomic volatility (e.g. higher weights for Energy and Logistics).
4. **Mixed Timezone Normalization**: Automatically standardizes timezone-naive GDELT datetime strings and timezone-aware Google News RFC-822 strings into a single unified UTC timezone using Pandas, preventing system crashes.
5. **Theme-Responsive UI Design**: Styled using HSL semi-transparent CSS glassmorphic overlays. Decoupled from hardcoded black values, the dashboard dynamically adapts:
   - **In Dark Mode**: Renders as premium, deep-gray glass sheets.
   - **In Light Mode**: Instantly shifts to elegant, clean, light-gray glass cards with crisp black typography (resembling premium SaaS platforms like Stripe and Moss).
6. **Gemini Brief Synthesis**: Utilizes Google's Gemini LLM to draft quantitative summaries of the highest risk factors, incorporating a robust localized mock brief engine if API keys are absent.

---

## 📂 Project Structure

```text
SpendSignalAI/
├── data/
│   └── spendsignal.db           # SQLite Database holding articles, risk scores, and briefs
├── src/
│   ├── ingestion.py             # SQLite schemas, GDELT/Google News RSS Ingestor, & Link Verifier
│   ├── scoring.py               # Volatility-weighted Risk Index Engine
│   └── ai_agent.py              # Gemini LLM Brief synthesis agent (FutureWarning suppressed)
├── dashboard.py                 # Premium, theme-responsive Streamlit Frontend
├── requirements.txt             # Python packages listing
└── .env                         # Local environment configuration file
```

---

## ⚡ Quick Start & Installation

### 1. Clone & Setup Workspace
```bash
git clone https://github.com/yourusername/spendsignal-ai.git
cd spendsignal-ai
```

### 2. Configure Environment variables
Create a `.env` file in the root directory:
```text
GEMINI_API_KEY=your_google_gemini_api_key
```

### 3. Install Dependencies
```bash
python -m pip install -r requirements.txt
```

### 4. Execute Data Synchronization
Runs database seeding, live GDELT & Google News searches, link verification, scoring calculations, and AI brief compilation:
```bash
python src/ingestion.py
python src/scoring.py
python src/ai_agent.py
```

### 5. Launch Streamlit Local Server
```bash
python -m streamlit run dashboard.py --server.port 8501
```
Open **[http://localhost:8501](http://localhost:8501)** in your browser!

---

## 🛡️ Spend Categories & CFO Actions Matrix

- **Logistics**: (Suez delay/freight cost queries) $\rightarrow$ *Mandate pre-approvals on carrier surcharges > $1,000; lock spot-rates.*
- **Cloud Software**: (Cloud pricing/SaaS inflation queries) $\rightarrow$ *Freeze non-essential sandbox instances; audit licenses.*
- **Energy**: (Utility cost/gas spikes queries) $\rightarrow$ *Trigger PPAs and hedging clauses; scale back peak power operations.*
- **Travel**: (Airline strike/travel disruption queries) $\rightarrow$ *Cap travel card limits; flag flights > €500.*
- **Hardware**: (Semiconductor shortage queries) $\rightarrow$ *Delay corporate replacement cycles by 90 days; purchase wholesale.*
- **Office Supplies / Marketing / Professional Services**: (Operational overhead queries) $\rightarrow$ *Consolidate suppliers; cap consulting retainers.*
