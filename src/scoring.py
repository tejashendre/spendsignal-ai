"""Scores each category by what its headlines say about cost and supply.

Every headline is read as rising (dearer or harder to get), falling (cheaper or
easing) or unclear. The score is the smoothed share of rising among the clear
ones: 50 is balanced, 100 means nearly all of them point up. Below MIN_CLEAR
clear headlines there is no score, because a handful of stories proves nothing.
"""
import re

try:
    from src.ingestion import SPEND_CATEGORIES, connect
except ImportError:  # run as a script: python src/scoring.py
    from ingestion import SPEND_CATEGORIES, connect

MIN_CLEAR = 5
HIGH, MEDIUM = 70, 40

RISING = re.compile(
    r"\b(rise|rises|rising|rose|soar\w*|surg(e|es|ed|ing)|jump(s|ed|ing)?|spik(e|es|ed|ing)|climb\w*"
    r"|hik(e|es|ed|ing)|increas(e|es|ed|ing)|higher|costlier|shortages?|strike|walkout|delays?|delayed"
    r"|disrupt\w*|record high|squeeze\w*|skyrocket\w*|up \d[\d.]*%?)\b",
    re.IGNORECASE,
)
FALLING = re.compile(
    r"\b(fall|falls|falling|fell|drop(s|ped|ping)?|declin(e|es|ed|ing)|lower|eas(e|es|ed|ing)|cut|cuts"
    r"|cheaper|slump\w*|plung(e|es|ed|ing)|tumbl(e|es|ed|ing)|slid(e|es|ing)?|sink(s|ing)?|down \d[\d.]*%?)\b",
    re.IGNORECASE,
)


def direction(title):
    up, down = bool(RISING.search(title)), bool(FALLING.search(title))
    return "unclear" if up == down else "rising" if up else "falling"


def score(rising, falling):
    clear = rising + falling
    return None if clear < MIN_CLEAR else round(100 * (rising + 1) / (clear + 2))


def level(value):
    if value is None:
        return "Not enough news"
    return "High" if value >= HIGH else "Medium" if value >= MEDIUM else "Low"


def calculate_risk_scores():
    conn = connect()
    results = {}
    with conn:
        rows = conn.execute("SELECT rowid, category, title FROM headlines").fetchall()
        read = [(direction(title), rowid, category) for rowid, category, title in rows]
        conn.executemany("UPDATE headlines SET direction = ? WHERE rowid = ?", [r[:2] for r in read])
        conn.execute("DELETE FROM scores")
        for category in SPEND_CATEGORIES:
            found = [d for d, _, c in read if c == category]
            rising, falling = found.count("rising"), found.count("falling")
            results[category] = score(rising, falling)
            conn.execute(
                "INSERT INTO scores VALUES (?, ?, ?, ?, ?)",
                (category, results[category], rising, falling, len(found)),
            )
    conn.close()
    return results


if __name__ == "__main__":
    for name, value in calculate_risk_scores().items():
        print(f"{name}: {'not enough news' if value is None else value}")
