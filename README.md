# SpendSignal AI

[![tests](https://github.com/tejashendre/spendsignal-ai/actions/workflows/tests.yml/badge.svg)](https://github.com/tejashendre/spendsignal-ai/actions/workflows/tests.yml)

A small dashboard for finance teams. It reads the news about eight spend categories, such as freight, energy and hardware, and shows where headlines point to higher prices or trouble with supply.

![The dashboard: logistics and travel score high, with the briefing next to the chart](media/dashboard.jpg)

<sub>Real headlines from the week to 30 December 2026.</sub>

## Why

Invoices show a price rise after it has happened. News about freight rates, strikes or chip shortages often comes first. This is a demo of how a finance team could watch for that without reading eight news feeds.

## How it works

```mermaid
flowchart LR
    N[Google News, 8 searches] --> F[Drop repeats and off-topic stories]
    F --> D{What does the headline say?}
    D -->|dearer, scarce, disrupted| R[Rising]
    D -->|cheaper, easing| L[Falling]
    D -->|both or neither| U[Not counted]
    R --> S[Score 0 to 100]
    L --> S
    S --> B[Briefing and suggestions]
```

**The score** is the share of rising headlines among those that clearly point one way: 50 is balanced, 70 or more is high. A category with fewer than five clear headlines gets no score, because a few stories prove nothing.

**The briefing** is written by Gemini from the scores and headlines on the page, if you set a key. Without one, or if Gemini fails, it is built from the counts and quotes the latest headline.

**Every score can be checked.** The headlines behind it are listed on the page with publisher, time and link.

## Run it

You need Python 3.11 or newer. No key is required.

```bash
git clone https://github.com/tejashendre/spendsignal-ai.git
cd spendsignal-ai
python -m pip install -r requirements.txt
python -m streamlit run dashboard.py
```

For a written briefing, create a `.env` file:

```text
GEMINI_API_KEY=your_key
GEMINI_MODEL=gemini-3.8-flash
```

The steps also run on their own: `python src/ingestion.py 7d`, `python src/scoring.py`, `python src/ai_agent.py`.

## Tests

```bash
python -m pip install pytest
python -m pytest
```

9 tests, no network needed. They cover reading the feed, unsafe links, the direction of a headline, the score, a source that fails, and a briefing without Gemini.

## What the first version got wrong

A review in December 2026 found that the first version looked better than it was:

| Fault | Now |
|---|---|
| It kept at most five stories per category, so a busy category always got the same score | The score depends on what the headlines say |
| When a search found nothing, it showed built-in sample headlines as news | It says there is not enough news |
| The Gemini model it called had been retired, so every briefing was a fixed text with invented reasons | A current model, or a briefing made only from counts and real headlines |
| "Verified" links only meant that Google answered | The claim is gone |

## Limits

- It reads headlines, not articles, and decides with word lists. Some headlines are read the wrong way.
- News volume is not price data. A high score means "look here first", not "prices went up".
- English news, searched from the US edition of Google News.
- The suggestions are fixed texts per category, not advice for a real company.

Tejas Hendre · [tejashendre.com](https://www.tejashendre.com) · [LinkedIn](https://www.linkedin.com/in/tejashendre)
