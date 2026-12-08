from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "app.py"


def test_demo_navigation_and_reports():
    app = AppTest.from_file(str(APP), default_timeout=30).run()
    assert not app.exception
    next(item for item in app.button if item.label == "Load sample audit").click().run()
    assert len(app.session_state["audit"].crawl.pages) == 3
    for section in ["SEO overview", "On-page SEO", "Technical SEO", "Website performance", "Keyword research",
                    "Competitor analysis", "Internal linking", "AI content optimizer", "AI search readiness",
                    "Search Console analytics", "Audit reports"]:
        app.sidebar.radio[0].set_value(section).run()
        assert not app.exception, section
