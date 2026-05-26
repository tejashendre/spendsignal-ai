import os
import sqlite3
import warnings
warnings.filterwarnings("ignore", category=FutureWarning)
import google.generativeai as genai
from dotenv import load_dotenv

# Load env variables
load_dotenv()

# Database path
DB_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data')
DB_PATH = os.path.join(DB_DIR, 'spendsignal.db')

def get_top_risk_headlines():
    """Retrieves top 10 articles from categories with the highest risk scores."""
    if not os.path.exists(DB_PATH):
        return [], None, 0
        
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # 1. Fetch top 10 headlines joined by category risk scores
    cursor.execute("""
        SELECT a.title, a.domain, a.category, r.score
        FROM articles a
        JOIN risk_scores r ON a.category = r.category
        ORDER BY r.score DESC, a.id DESC
        LIMIT 10
    """)
    headlines = cursor.fetchall()
    
    # 2. Fetch highest risk category
    cursor.execute("SELECT category, score FROM risk_scores ORDER BY score DESC LIMIT 1")
    highest_row = cursor.fetchone()
    highest_risk_cat = highest_row[0] if highest_row else "None"
    
    # 3. Fetch total signals count
    cursor.execute("SELECT SUM(signals_count) FROM risk_scores")
    total_signals = cursor.fetchone()[0] or 0
    
    conn.close()
    return headlines, highest_risk_cat, total_signals

def generate_local_fallback_brief(highest_risk_cat, total_signals):
    """Generates a high-fidelity local CFO brief dynamically based on actual database scores."""
    if not os.path.exists(DB_PATH):
        return "No data available in the system yet. Run an ingestion cycle to begin."
        
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT category, score FROM risk_scores")
    scores = {row[0]: row[1] for row in cursor.fetchall()}
    conn.close()
    
    highest_score = scores.get(highest_risk_cat, 0)
    logistics_score = scores.get("Logistics", 0)
    energy_score = scores.get("Energy", 0)
    cloud_score = scores.get("Cloud Software", 0)
    travel_score = scores.get("Travel", 0)
    
    brief = (
        f"**EXECUTIVE CFO RADAR ANALYSIS (Local Analyst Engine):** "
        f"Compounding macroeconomic signals indicate significant upward pricing pressure this week. "
        f"The most acute risk resides within the **{highest_risk_cat}** sector (Risk Score: {highest_score}/100), "
        f"driven by high volumes of industry signals ({total_signals} total signals tracked). "
    )
    
    # Add category-specific insights dynamically based on what has the highest scores
    risk_points = []
    if logistics_score > 50:
        risk_points.append(f"Logistics (Score: {logistics_score}) faces severe carrier surcharge escalation and port delay overheads")
    if energy_score > 50:
        risk_points.append(f"Energy (Score: {energy_score}) markets show natural gas price spikes impacting manufacturing energy rates")
    if cloud_score > 50:
        risk_points.append(f"Cloud Software (Score: {cloud_score}) is reacting to compute-inflation pass-throughs due to AI infrastructure costs")
    if travel_score > 50:
        risk_points.append(f"Travel (Score: {travel_score}) budgets are exposed to impending strikes and aviation fuel spikes")
        
    if risk_points:
        brief += "Particularly, " + ", while ".join(risk_points) + ". "
    else:
        brief += "General category noise levels remain stable across our tracking nodes. "
        
    brief += (
        "CFOs are advised to immediately review carrier logistics contracts, freeze non-essential Cloud sandbox resources, "
        "and deploy strict B2B travel pre-approvals to proactively defend margins before Q3 expense reports manifest."
    )
    return brief

def generate_ai_brief():
    """Generates the executive CFO brief using Gemini or fallback, and saves to SQLite."""
    headlines, highest_risk_cat, total_signals = get_top_risk_headlines()
    
    if not headlines:
        print("[WARNING] No headlines available in database to synthesize.")
        return "No risk headlines ingested yet. Execute a live sync."
        
    # Standard prompt for Gemini
    prompt_text = "Review these global news headlines and write a 1-paragraph brief for a CFO explaining which B2B spend categories face immediate cost-inflation risks and why. Write in an authoritative, clear, and highly quantitative voice:\n\n"
    for title, domain, category, score in headlines:
        prompt_text += f"- [{category} - Risk: {score}/100] \"{title}\" (published via {domain})\n"
        
    api_key = os.getenv("GEMINI_API_KEY")
    brief_content = ""
    is_fallback = True
    
    if api_key and not api_key.startswith("YOUR_") and len(api_key) > 10:
        try:
            print("[INFO] Contacting Gemini API for CFO brief synthesis...")
            genai.configure(api_key=api_key)
            model = genai.GenerativeModel(
                model_name='gemini-1.5-flash',
                system_instruction="You are a corporate finance risk analyst. Review these news headlines and write a 1-paragraph brief for a CFO explaining which spend categories face immediate cost-inflation risks and why. Write in a sophisticated, clear, and highly quantitative voice."
            )
            response = model.generate_content(prompt_text)
            brief_content = response.text.strip()
            is_fallback = False
            print("[SUCCESS] Gemini brief generated successfully.")
        except Exception as e:
            print(f"[WARNING] Gemini API request failed: {e}. Falling back to smart analyst generator.")
            
    if is_fallback:
        brief_content = generate_local_fallback_brief(highest_risk_cat, total_signals)
        print("[SUCCESS] Generated high-fidelity dynamic fallback brief.")
        
    # Save the brief in SQLite
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO ai_briefs (brief, highest_risk_category, total_signals)
        VALUES (?, ?, ?)
    """, (brief_content, highest_risk_cat, total_signals))
    conn.commit()
    conn.close()
    
    return brief_content

if __name__ == "__main__":
    brief = generate_ai_brief()
    print("\n--- CFO EXECUTIVE BRIEFING ---")
    print(brief)
