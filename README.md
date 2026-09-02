# SpendSignal AI

> **A B2B CFO Risk Early-Warning Radar for procurement and macro risk synthesis.**

SpendSignal AI is an AI-powered, early-warning macroeconomic risk and market intelligence agent designed for B2B corporate finance teams.

**Demo video:** _coming shortly_ | **Repository:** you are here | **Author:** [Tejas Hendre](https://www.tejashendre.com/)

---

## 1. The Business Problem (Why I built this)

While standard finance platforms audit budgets based on internal, backward-looking invoices, **SpendSignal AI acts as a forward-looking early-warning radar**. It continuously monitors global macroeconomic events (freight surcharges, SaaS inflation index rises, energy spikes, airline strikes), quantifies them into real-time Risk Scores, synthesizes executive summaries using Google's Gemini LLM, and triggers actionable spend control playbooks.

---

## 2. System Architecture & Flow

`mermaid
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
    
    style B fill:#f9f,stroke:#333,stroke-width:2px
    style G fill:#bbf,stroke:#333,stroke-width:2px
`

---

## 3. Core Principles & Execution (How I do my work)

I approach tool development by addressing real-world operational constraints and data integrity first:

1. **Multi-Layer Resilient Ingestion**: Pings GDELT 2.0 with browser-mimicking headers to bypass Cloudflare WAF blocks. If rate-limits occur, the service instantly shifts to a custom-engineered Google News XML RSS Search Ingestor to pull live, current global B2B finance news.
2. **Dynamic Link Verification Engine**: Prior to saving, every URL undergoes a real-time HTTP handshake validation check. Paywalled pages (401/403) and broken links (404) are programmatically filtered out and excluded, creating a **self-cleaning database ledger** with 100% active, free-to-read links.
3. **Volatility-Weighted Risk Scoring**: Counts news frequency per category and applies custom weights reflecting real-world macroeconomic volatility (e.g., higher weights for Energy and Logistics).
4. **Mixed Timezone Normalization**: Automatically standardizes timezone-naive GDELT datetime strings and timezone-aware Google News RFC-822 strings into a single unified UTC timezone using Pandas, preventing system crashes.

---

## 4. Tech Stack

- **Core System:** Python, SQLite
- **Intelligence & APIs:** Google Gemini LLM API, GDELT 2.0 API, Google News RSS
- **Frontend UI:** Streamlit (Theme-Responsive glassmorphic design)
- **Data Processing:** Pandas

---

## 5. Usage / Installation

**1. Clone & Setup Workspace**
`ash
git clone https://github.com/tejashendre/spendsignal-ai.git
cd spendsignal-ai
`

**2. Configure Environment variables**
Create a .env file in the root directory:
`	ext
GEMINI_API_KEY=your_google_gemini_api_key
`

**3. Install Dependencies**
`ash
python -m pip install -r requirements.txt
`

**4. Execute Data Synchronization**
Runs database seeding, live GDELT & Google News searches, link verification, scoring calculations, and AI brief compilation:
`ash
python src/ingestion.py
python src/scoring.py
python src/ai_agent.py
`

**5. Launch Streamlit Local Server**
`ash
python -m streamlit run dashboard.py --server.port 8501
`
Open **[http://localhost:8501](http://localhost:8501)** in your browser.
