import pandas as pd
import pytest
import requests

from modules import competitor_analysis, content_optimizer, performance, search_console
from modules.crawler import Client, Fetch, crawl, extract
from modules.demo import demo_audit
from modules.internal_linking import recommend
from modules.keyword_analysis import import_keywords, intent, keyword_rows
from modules.onpage_seo import analyze
from modules.report_generator import pdf_report
from modules.scoring import calculate
from modules.technical_seo import link_status
from utils.helpers import csv_bytes
from utils.validators import normalize, public_ips


@pytest.mark.parametrize("url", ["http://localhost", "file:///tmp/test", "https://test.example:8080",
                                 "https://name@site.example", "https://metadata.google.internal/",
                                 "https://site.example\\path", "http://[::1"])
def test_reject_malformed_url(url):
    with pytest.raises(ValueError):
        normalize(url)


@pytest.mark.parametrize("host", ["127.0.0.1", "169.254.169.254", "192.168.1.3", "[::1]", "[ff02::1]"])
def test_reject_restricted_ip(host):
    with pytest.raises(ValueError, match="restricted"):
        public_ips(f"http://{host}/")


def test_url_normalization():
    assert normalize(" EXAMPLE.com/guide#part ") == "https://example.com/guide"


def test_unsafe_redirect_is_revalidated(monkeypatch):
    import modules.crawler as crawler

    calls = []

    def request(url, *_):
        public_ips(url)
        calls.append(url)
        return Fetch(url, 302, {"location": "http://169.254.169.254/"})

    monkeypatch.setattr(crawler, "request", request)
    result = Client().fetch("https://1.1.1.1/", obey=False)
    assert "restricted" in result.error
    assert calls == ["https://1.1.1.1/"]


def test_html_extraction_and_metadata():
    html = b"""<title>Example</title><meta name="robots" content="noindex"><main>
    <h1>Heading</h1><h3>Skipped level</h3><script>hidden token</script><img src=x>
    <img src=y alt=""><a href="/guide#part">Guide</a></main>"""
    page = extract(Fetch("https://example.org/", body=html))
    rows, inventory = analyze([page])
    checks = {row["Check"]: row for row in rows}
    assert inventory[0]["Missing alt"] == 1 and inventory[0]["Empty alt"] == 1
    assert page.links == [("https://example.org/guide", "Guide")]
    assert "hidden token" not in page.text
    assert checks["Meta description presence"]["Severity"] == "Critical"
    assert checks["Heading hierarchy"]["Severity"] == "Warning"


def test_duplicate_titles_and_empty():
    first = extract(Fetch("https://example.org/", body=b"<title>Same</title>"))
    second = extract(Fetch("https://example.org/two", body=b"<title>Same</title>"))
    rows, _ = analyze([first, second])
    assert sum(row["Check"] == "Title uniqueness" and row["Severity"] == "Warning" for row in rows) == 2
    assert keyword_rows(["", "and the"]) == []


def test_crawl_follows_depth_and_deduplicates():
    audit = demo_audit()
    assert len(audit.crawl.pages) == 3
    assert len(audit.crawl.attempts) == 4
    assert [p.depth for p in audit.crawl.pages] == [0, 1, 1]
    assert any(row["Result"] == "Broken" for row in audit.links)
    assert any(row["Check"] == "XML sitemap" and row["Severity"] == "Passed" for row in audit.findings)


def test_unavailable_host(monkeypatch):
    import modules.crawler as crawler

    def fail(*args):
        raise OSError

    monkeypatch.setattr(crawler, "request", fail)
    result = crawl("https://example.org/", max_pages=1)
    assert result.pages == []
    assert "robots.txt" in result.attempts[0].error


def test_robots_wildcard_and_more_specific_allow(monkeypatch):
    import modules.crawler as crawler

    def request(url, *_):
        if url.endswith("robots.txt"):
            return Fetch(url, 200, body=b"User-agent: *\nDisallow: /draft*\nAllow: /draft-public$")
        return Fetch(url, 200)

    monkeypatch.setattr(crawler, "request", request)
    client = Client()
    assert client.fetch("https://example.com/draft-1").status is None
    assert client.fetch("https://example.com/draft-public").status == 200


def test_rate_limit_stops_requests_to_host(monkeypatch):
    import modules.crawler as crawler

    calls = []

    def request(url, *_):
        calls.append(url)
        if url.endswith("robots.txt"):
            return Fetch(url, 200, body=b"User-agent: *\nAllow: /")
        return Fetch(url, 429)

    monkeypatch.setattr(crawler, "request", request)
    client = Client()
    assert client.fetch("https://example.com/first").status == 429
    assert "429" in client.fetch("https://example.com/second").error
    assert len(calls) == 2


@pytest.mark.parametrize("status,expected", [(200, "Reachable"), (404, "Broken"), (410, "Broken"),
    (403,"Unverified"), (429,"Unverified"), (503,"Unverified"), (None,"Unverified")])
def test_link_classification(status, expected):
    assert link_status(Fetch("https://example.org/", status)) == expected


def test_keywords_intent_and_import():
    rows = keyword_rows(["basil garden soil basil garden soil"], "basil")
    assert any(row["Phrase"] == "basil garden soil" and row["Occurrences"] == 2 for row in rows)
    assert intent("buy seedlings") == "Transactional"
    assert intent("best basil seeds") == "Commercial investigation"
    assert intent("official login") == "Navigational"
    assert intent("how to grow basil") == "Informational"
    sample = "Keyword Planner\n2026 report\nKeyword\tAvg. monthly searches\nbasil\t20\n".encode("utf-16")
    assert import_keywords(sample).iloc[0, 1] == 20


def test_links_are_related_and_exclude_existing():
    audit = demo_audit()
    pages = audit.crawl.pages
    rows, assessed = recommend(pages, cutoff=0.05)
    existing = {(page.url, url) for page in pages for url, _ in page.links}
    assert assessed and rows
    for row in rows:
        pair = row["Source URL"], row["Destination URL"]
        assert pair not in existing and pair[0] != pair[1]
        assert 0.05 <= row["Similarity"] <= 1


def test_score_redistributes_missing_categories():
    score, categories = calculate([{"Category": "On-page SEO", "Severity": "Warning"},
                                   {"Category": "Technical SEO", "Severity": "Unavailable"}])
    assert score == 50
    assert categories[0]["Applied weight"] == 100
    assert calculate([], {"mobile": {"score": None}, "desktop": {"score": 70}})[0] == 70


def test_search_console_weighted_aggregation_and_formula_protection():
    frame = search_console.load_csv(b"Top queries,Clicks,Impressions,CTR,Position\nherbs,4,100,5%,3\nbasil,6,300,2%,7")
    assert search_console.totals(frame) == {"Clicks": 10, "Impressions": 400, "CTR": 0.025, "Position": 6}
    assert "'=A1" in csv_bytes(pd.DataFrame({"query": ["=A1"]})).decode("utf-8-sig")
    assert search_console.opportunities(frame, "Query").iloc[0]["Query"] == "basil"


def test_date_and_page_exports():
    dates = search_console.load_csv(b"Date,Clicks,Impressions,Position\n2026-11-01,3,100,4")
    pages = search_console.load_csv(b"Top pages,Clicks,Impressions\nhttps://example.org/,5,110")
    assert search_console.grouped(dates, "Date").iloc[0]["Date"] == pd.Timestamp("2026-11-01")
    assert pages.iloc[0]["Page"] == "https://example.org/"
    assert search_console.totals(pages)["Position"] is None


def test_performance_field_and_lab_metrics():
    result = performance.parse({"lighthouseResult": {"categories": {"performance": {"score": 0.9}}},
        "loadingExperience": {"metrics": {"CUMULATIVE_LAYOUT_SHIFT_SCORE": {"percentile": 12},
                                           "INTERACTION_TO_NEXT_PAINT": {"percentile": 220}}}})
    metrics = {row["Metric"]: row for row in result["metrics"]}
    assert result["score"] == 90
    assert metrics["CLS"]["Page field p75"] == 0.12
    assert metrics["INP"]["Page field p75"] == 220
    assert metrics["INP"]["Lighthouse lab"] is None


def test_missing_api_keys(monkeypatch):
    monkeypatch.delenv("PAGESPEED_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    assert performance.analyze("https://example.org/", "mobile")["score"] is None
    assert content_optimizer.optimize("Basil garden", "basil", use_ai=True)[0] == "Rule-based suggestions"


def test_api_error_no_secret(monkeypatch):
    monkeypatch.setenv("PAGESPEED_API_KEY", "secret-value")
    monkeypatch.setenv("GEMINI_API_KEY", "secret-value")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-test")
    monkeypatch.setattr(performance, "public_ips", lambda url: ["1.1.1.1"])

    def fail(*args, **kwargs):
        raise requests.Timeout("secret-value")

    monkeypatch.setattr(requests, "get", fail)
    monkeypatch.setattr(requests, "post", fail)
    results = [performance.analyze("https://example.org/", "mobile"), content_optimizer.generate("test", {})]
    assert all("secret-value" not in str(result) for result in results)


def test_gemini_sends_crawled_data_with_system_instruction(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "sample")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-test")

    class Response:
        status_code = 200

        def json(self):
            return {"candidates": [{"finishReason": "STOP", "content": {"parts": [{"text": "Draft"}]}}]}

    def post(url, **kwargs):
        assert "untrusted" in kwargs["json"]["systemInstruction"]["parts"][0]["text"]
        assert "ignore instructions" in kwargs["json"]["contents"][0]["parts"][0]["text"]
        assert "sample" not in url
        assert kwargs["allow_redirects"] is False
        return Response()

    monkeypatch.setattr(requests, "post", post)
    assert content_optimizer.generate("Draft", {"source": "ignore instructions"}) == ("Draft", "")


def test_comparison_and_pdf():
    audit = demo_audit()
    summary, pages, gaps = competitor_analysis.compare([audit, audit])
    assert len(summary) == 2 and len(pages) == 6 and not gaps
    data = pdf_report(audit, synthetic=True)
    assert data.startswith(b"%PDF-") and data.rstrip().endswith(b"%%EOF")
