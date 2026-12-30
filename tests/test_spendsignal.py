import pytest
import requests

from src import ai_agent, ingestion, scoring


@pytest.fixture(autouse=True)
def own_database(tmp_path, monkeypatch):
    monkeypatch.setattr(ingestion, "DB_DIR", str(tmp_path))
    monkeypatch.setattr(ingestion, "DB_PATH", str(tmp_path / "test.db"))
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)


def feed(*titles, link="https://news.google.com/{}"):
    items = "".join(
        f"<item><title>{title} - The Paper</title><link>{link.format(n)}</link>"
        f"<pubDate>Tue, 29 Dec 2026 09:02:39 GMT</pubDate><source url='https://p.example'>The Paper</source></item>"
        for n, title in enumerate(titles)
    )
    return f"<rss><channel>{items}</channel></rss>".encode()


class Answer:
    def __init__(self, content=b"", data=None):
        self.content, self.data = content, data

    def raise_for_status(self):
        pass

    def json(self):
        return self.data


def test_feed_drops_repeats_off_topic_stories_and_unsafe_links():
    rows = ingestion.parse_feed(feed("Freight rates rise", "FREIGHT rates rise!", "Village fair opens"), "Logistics")
    assert [(r["title"], r["publisher"], r["published"]) for r in rows] == [
        ("Freight rates rise", "The Paper", "2026-12-29T09:02:39+00:00")]
    assert ingestion.parse_feed(feed("Freight rates rise", link="javascript:alert({})"), "Logistics") == []


@pytest.mark.parametrize("title, expected", [
    ("Container rates soar on port delays", "rising"),
    ("Electricity prices fall for third month", "falling"),
    ("Oil up 4% as shipping costs ease", "unclear"),
    ("What is a freight forwarder?", "unclear"),
])
def test_direction(title, expected):
    assert scoring.direction(title) == expected


def test_score_follows_the_news_and_not_the_number_of_stories():
    assert scoring.score(5, 5) == scoring.score(40, 40) == 50
    assert scoring.score(20, 2) >= scoring.HIGH
    assert scoring.score(2, 20) < scoring.MEDIUM
    assert scoring.score(4, 0) is None


def test_run_names_failed_categories_and_drops_their_old_headlines(monkeypatch):
    rising = feed(*[f"Freight rates rise in port {n}" for n in range(9)])
    monkeypatch.setattr(ingestion.requests, "get", lambda *a, **k: Answer(rising))
    ingestion.sync_data("7d")
    assert scoring.calculate_risk_scores()["Logistics"] >= scoring.HIGH

    def only_energy(url, params, **kwargs):
        if "electricity" in params["q"]:
            return Answer(feed("Power prices fall"))
        raise requests.ConnectionError("offline")

    monkeypatch.setattr(ingestion.requests, "get", only_energy)
    ingestion.sync_data("7d")
    assert scoring.calculate_risk_scores()["Logistics"] is None
    assert "Logistics" in ingestion.connect().execute("SELECT failed FROM runs ORDER BY id DESC").fetchone()[0]


def test_a_full_outage_keeps_the_last_results(monkeypatch):
    monkeypatch.setattr(ingestion.requests, "get", lambda *a, **k: Answer(feed("Freight rates rise")))
    ingestion.sync_data("7d")

    def offline(*args, **kwargs):
        raise requests.ConnectionError("offline")

    monkeypatch.setattr(ingestion.requests, "get", offline)
    with pytest.raises(ConnectionError):
        ingestion.sync_data("7d")
    assert ingestion.connect().execute("SELECT COUNT(*) FROM headlines").fetchone()[0] == 1


def test_briefing_uses_gemini_and_falls_back_to_real_counts(monkeypatch):
    monkeypatch.setattr(ingestion.requests, "get", lambda *a, **k: Answer(feed(*[f"Freight rates rise in port {n}" for n in range(9)])))
    ingestion.sync_data("7d")
    scoring.calculate_risk_scores()
    plain = ai_agent.generate_brief()
    assert "9 headlines" in plain and "Freight rates rise in port" in plain

    monkeypatch.setenv("GEMINI_API_KEY", "test")
    monkeypatch.setattr(ai_agent.requests, "post", lambda *a, **k: Answer(
        data={"candidates": [{"content": {"parts": [{"text": "thinking", "thought": True}, {"text": "Look at freight."}]}}]}))
    assert ai_agent.generate_brief() == "Look at freight."
    monkeypatch.setattr(ai_agent.requests, "post", lambda *a, **k: Answer(data={"candidates": []}))
    assert ai_agent.generate_brief() == plain
