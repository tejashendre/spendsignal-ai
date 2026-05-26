import os
import sqlite3
from datetime import datetime

# Database path
DB_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data')
DB_PATH = os.path.join(DB_DIR, 'spendsignal.db')

# Volatility weights reflecting macroeconomic impact & standard article frequencies
CATEGORY_WEIGHTS = {
    "Logistics": 15,            # Highly volatile due to global freight/strikes
    "Cloud Software": 10,        # Impactful SaaS increases
    "Energy": 20,                # High impact oil/gas/power market volatility
    "Travel": 12,                # Airline strikes and travel surges
    "Office Supplies": 6,        # Low baseline volatility
    "Professional Services": 8,  # Linear services fee adjustments
    "Marketing Spend": 10,       # High seasonal keyword auction fluctuations
    "Hardware": 12               # Severe shortages drive exponential spikes
}

BASE_NOISE_FLOOR = 15

def calculate_risk_scores():
    """Calculates risk scores based on article volume in database and saves them."""
    if not os.path.exists(DB_PATH):
        print("[ERROR] Database file does not exist. Run ingestion first!")
        return False
        
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    print("[INFO] Computing category risk scores...")
    
    # Ensure tables exist just in case
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS risk_scores (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        category TEXT UNIQUE NOT NULL,
        score INTEGER NOT NULL,
        signals_count INTEGER DEFAULT 0,
        calculated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)
    
    results = {}
    
    for category, weight in CATEGORY_WEIGHTS.items():
        # Count the number of articles we have ingested for this category
        cursor.execute("SELECT COUNT(*) FROM articles WHERE category = ?", (category,))
        count = cursor.fetchone()[0]
        
        # Scoring Formula: S = min(100, max(10, base + count * weight))
        raw_score = BASE_NOISE_FLOOR + (count * weight)
        clamped_score = min(100, max(10, raw_score))
        
        # Save or update score
        cursor.execute("""
        INSERT INTO risk_scores (category, score, signals_count, calculated_at)
        VALUES (?, ?, ?, CURRENT_TIMESTAMP)
        ON CONFLICT(category) DO UPDATE SET
            score = excluded.score,
            signals_count = excluded.signals_count,
            calculated_at = CURRENT_TIMESTAMP
        """, (category, clamped_score, count))
        
        results[category] = {
            "score": clamped_score,
            "signals_count": count
        }
        print(f"[SCORING] {category}: Score = {clamped_score} (Signals Count = {count})")
        
    conn.commit()
    conn.close()
    print("[SUCCESS] All risk scores compiled and written to database.")
    return results

if __name__ == "__main__":
    calculate_risk_scores()
