"""Streamlit dashboard for public-web and offline SEO audits."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from modules import competitor_analysis, content_optimizer, performance, search_console
from modules.audit import run
from modules.demo import demo_audit
from modules.keyword_analysis import import_keywords, intent, keyword_rows
from utils.config import ROOT
from utils.helpers import csv_bytes
from utils.validators import normalize

st.set_page_config(page_title="SEOAudit AI", page_icon="◈", layout="wide")
st.markdown("""
<style>
[data-testid="stSidebar"] {border-right:1px solid #d6e6df;}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h2 {color:#075c51;}
.block-container {padding-top:2.4rem; max-width:1280px;}
.hero {background:linear-gradient(120deg,#092e2b,#075b4d); color:#ecfffa;
       padding:2.2rem 2.6rem; border-radius:20px; margin:.5rem 0 1.65rem;}
.hero h1 {color:#fff; font-size:clamp(2rem,5vw,3.6rem); line-height:1.05; padding:.35rem 0;}
.hero p {font-size:1.06rem; color:#d3efe6; margin:.6rem 0 0;}
.eyebrow {color:#a8e4ce; font-weight:650; letter-spacing:.16em; font-size:.75rem;}
[data-testid="stMetric"] {padding:.65rem 0;}
@media (max-width:600px) {.hero{padding:1.3rem;}}
</style>
""", unsafe_allow_html=True)

SECTIONS = ("Home", "SEO overview", "On-page SEO", "Technical SEO", "Website performance",
            "Keyword research", "Competitor analysis", "Internal linking", "AI content optimizer",
            "AI search readiness", "Search Console analytics", "Audit reports")

with st.sidebar:
    st.markdown("## ◈ SEOAudit AI")
    st.caption("SEO & content intelligence")
    section = st.radio("Workspace", SECTIONS, label_visibility="collapsed", key="nav")
    if st.session_state.get("audit"):
        st.divider()
        st.caption("Current audit")
        st.write(st.session_state.audit.crawl.seed)

audit = st.session_state.get("audit")
if section != "Home":
    st.title(section)
if st.session_state.get("demo") and section not in {"Home", "Search Console analytics"}:
    st.info("Synthetic demo audit · Findings come from three local HTML files.")


def table(rows, empty="No rows in this view."):
    frame = pd.DataFrame(rows)
    if frame.empty:
        st.caption(empty)
    else:
        st.dataframe(frame, hide_index=True, width="stretch")


def download(label, rows, filename):
    if not pd.DataFrame(rows).empty:
        st.download_button(label, csv_bytes(rows), filename, "text/csv", key=filename)


def launch(url, keyword="", pages=20, depth=2, links=12):
    meter = st.progress(0, text="Checking site access policy")

    def update(count, total, current):
        meter.progress(count / total, text=f"Checked {count}/{total} crawl URLs · {current[:140]}")

    try:
        return run(url, keyword.strip()[:180], pages, depth, update, links)
    finally:
        meter.empty()


def findings(category):
    rows = [row for row in audit.findings if row["Category"] in category]
    severities = st.multiselect("Severity", ["Critical", "Warning", "Passed", "Unavailable"],
                                default=["Critical", "Warning", "Passed", "Unavailable"], key=f"sev-{section}")
    urls = sorted({row["URL"] for row in rows})
    selected = st.selectbox("Page", ["All pages", *urls], key=f"url-{section}")
    table([row for row in rows if row["Severity"] in severities
           and selected in {"All pages", row["URL"]}])
    return rows


def performance_runs(url):
    with ThreadPoolExecutor(max_workers=2) as executor:
        strategies = ("mobile", "desktop")
        return dict(zip(strategies, executor.map(lambda mode: performance.analyze(url, mode), strategies)))


def display_value(value):
    return value if value is not None else "Unavailable"


def show_performance(result):
    st.metric("Lighthouse performance", display_value(result["score"]))
    if result.get("error"):
        st.info(result["error"])
    if result.get("metrics"):
        frame = pd.DataFrame(result["metrics"]).astype(object)
        table(frame.where(frame.notna(), "Unavailable"))
        table(result["opportunities"], "No performance opportunities returned by Lighthouse.")


if section == "Home":
    st.markdown(
        '<section class="hero"><div class="eyebrow">SEO & CONTENT AUDIT</div>'
        '<h1>See what holds your site back.</h1>'
        '<p>Audit public pages, spot content gaps and prioritize the fixes that matter.</p></section>',
        unsafe_allow_html=True)
    left, right = st.columns([3, 2], gap="large")
    with left:
        with st.form("audit-form", border=True):
            st.subheader("Start a website audit")
            url = st.text_input("Website URL", placeholder="https://example.com")
            keyword = st.text_input("Target keyword (optional)", max_chars=180)
            competitors = st.text_input("Competitor URLs (optional)", placeholder="Separate up to three URLs with commas")
            with st.expander("Crawl settings"):
                mode = st.radio("Crawl type", ["Multi-page", "Single page"], horizontal=True)
                a, b, c = st.columns(3)
                pages = a.number_input("Page budget", 1, 40, 20)
                depth = b.number_input("Max depth", 0, 5, 2)
                limit = c.number_input("Link probes", 0, 24, 12)
            started = st.form_submit_button("Run SEO audit", type="primary")
    with right:
        with st.container(border=True):
            st.subheader("Explore a sample audit")
            st.write("Analyze a synthetic gardening website to preview findings and reports without an API key.")
            demo = st.button("Load sample audit")
        st.caption("The crawler reads server-rendered HTML. JavaScript-rendered content may require manual inspection.")
    if started:
        try:
            targets = [normalize(value) for value in competitors.split(",") if value.strip()]
            if len(targets) > 3:
                raise ValueError("Enter up to three competitor URLs.")
            audit = launch(url, keyword, 1 if mode == "Single page" else pages,
                           0 if mode == "Single page" else depth, limit)
            st.session_state.update(audit=audit, demo=False, competitors=targets, comparison=None)
            if audit.crawl.pages:
                st.success(f"Audit finished · {len(audit.crawl.pages)} HTML pages analyzed. Open SEO overview for results.")
            else:
                attempt = audit.crawl.attempts[0]
                st.warning(f"No HTML pages analyzed. {attempt.error or f'HTTP {attempt.status} or a non-HTML response.'}")
        except ValueError as exc:
            st.error(str(exc))
    if demo:
        st.session_state.update(audit=demo_audit(), demo=True, comparison=None, competitors=[])
        st.success("Sample audit loaded. Open SEO overview to explore it.")

elif section == "SEO overview" and audit:
    st.caption("Custom audit score based on sampled pages and applicable checks.")
    counts = Counter(row["Severity"] for row in audit.findings)
    for col, label, value in zip(st.columns(4), ["Pages analyzed", "Critical issues", "Warnings", "Passed"],
                                 [len(audit.crawl.pages), counts["Critical"], counts["Warning"], counts["Passed"]]):
        col.metric(label, value)
    left, right = st.columns([1, 2], gap="large")
    with left:
        if audit.score is None:
            st.info("Score unavailable because no HTML pages were analyzed.")
        else:
            fig = go.Figure(go.Indicator(mode="gauge+number", value=audit.score,
                                         title={"text": "SEO health"},
                                         gauge={"axis": {"range": [0, 100]}, "bar": {"color": "#087F72"},
                                                "steps": [{"range": [0, 100], "color": "#E4F1EC"}]}))
            fig.update_layout(height=260, margin=dict(l=30, r=30, t=45, b=15))
            st.plotly_chart(fig, width="stretch")
    with right:
        table(audit.categories)
        st.caption(f"{counts['Unavailable']} check results excluded from scoring. See README for the calculation.")
    st.subheader("Priority recommendations")
    priority = [r for r in audit.findings if r["Severity"] in {"Critical", "Warning"}]
    table(sorted(priority, key=lambda row: row["Severity"] != "Critical")[:30], "No critical issues or warnings detected.")

elif section == "On-page SEO" and audit:
    st.caption("Title length, word count and phrase placement are contextual review indicators.")
    table(audit.inventory)
    rows = findings({"On-page SEO", "Content optimization"})
    download("Download on-page findings", rows, "on-page.csv")

elif section == "Technical SEO" and audit:
    st.caption("Potential indexability reflects observed signals. Confirm Google indexing in Search Console.")
    rows = findings({"Technical SEO"})
    st.subheader("Link checks")
    label = st.selectbox("Link result", ["All", "Broken", "Unverified", "Reachable", "Not sampled"])
    table([row for row in audit.links if label == "All" or row["Result"] == label])
    download("Download technical findings", rows, "technical.csv")

elif section == "Website performance" and audit:
    st.caption("Lighthouse is a controlled lab run. CrUX field metrics are real-user measurements when available.")
    if not audit.crawl.pages or st.session_state.get("demo"):
        st.info("Run a public website audit to enable PageSpeed.")
    else:
        if st.button("Run mobile and desktop PageSpeed", type="primary"):
            with st.spinner("Running PageSpeed Insights"):
                audit.performance = performance_runs(audit.crawl.pages[0].url)
                audit.rescore()
        if not audit.performance:
            st.info("No PageSpeed runs for this audit yet.")
        else:
            for tab, mode in zip(st.tabs(["Mobile", "Desktop"]), ("mobile", "desktop")):
                with tab:
                    show_performance(audit.performance[mode])

elif section == "Keyword research":
    st.caption("Analyze observed phrases and import metrics from your own keyword research exports.")
    target = st.text_input("Target phrase", value=audit.keyword if audit else "", max_chars=180)
    source = st.text_area("Text to analyze (optional)", max_chars=200000)
    docs = [source] if source.strip() else ([page.text for page in audit.crawl.pages] if audit else [])
    if target.strip():
        st.metric("Estimated intent", intent(target))
    rows = keyword_rows(docs, target)
    size = st.selectbox("Phrase length", ["All", "Unigram", "Bigram", "Trigram"])
    lengths = {"Unigram": 1, "Bigram": 2, "Trigram": 3}
    table([row for row in rows if size == "All" or row["Words"] == lengths[size]],
          "Add page text or run a website audit to extract phrases.")
    topics = [row["Phrase"] for row in rows if row["Words"] >= 2][:8]
    if topics:
        st.write("Related and longer topic candidates")
        st.write(" · ".join(topics))
    if target.strip() and st.button("Ask Gemini for semantic suggestions"):
        output, error = content_optimizer.generate(
            "Suggest related and long-tail phrases, article topics and search intent. Explain why each fits.",
            {"keyword": target, "observed_phrases": topics})
        st.session_state["keyword_ai"] = (target, output, error)
    if st.session_state.get("keyword_ai", ("",))[0] == target and target:
        _, output, error = st.session_state.keyword_ai
        if output:
            st.caption("AI-generated suggestions · Review before using")
            st.text(output)
        else:
            st.info(error)
    download("Download extracted phrases", rows, "keywords.csv")
    upload = st.file_uploader("Import keyword research CSV", type="csv")
    if upload:
        try:
            imported = import_keywords(upload.getvalue())
            table(imported)
            download("Download imported keyword data", imported, "keyword-import.csv")
        except (ValueError, pd.errors.ParserError) as exc:
            st.error(str(exc))

elif section == "Competitor analysis" and audit:
    st.caption("Content coverage comparisons use sampled HTML. Verified ranking gaps require ranking data.")
    with st.form("competitors"):
        text_urls = st.text_input("Competitor URLs", value=", ".join(st.session_state.get("competitors", [])),
                                  placeholder="Separate up to three URLs with commas")
        scope = st.slider("Pages to crawl per competitor", 1, 10, 3)
        include_speed = st.checkbox("Run mobile and desktop PageSpeed for each site")
        submitted = st.form_submit_button("Compare sites", type="primary")
    if submitted:
        try:
            targets = list(dict.fromkeys(normalize(v) for v in text_urls.split(",") if v.strip()))
            if not 1 <= len(targets) <= 3:
                raise ValueError("Enter one to three competitor URLs.")
            if not audit.crawl.pages:
                raise ValueError("Run an audit with at least one accessible page first.")
            others = [launch(url, audit.keyword, scope, min(scope - 1, 2), 0) for url in targets]
            if include_speed:
                with st.spinner("Running comparison performance checks"):
                    for item in [audit, *others]:
                        if item.crawl.pages and not item.crawl.seed.startswith("https://garden.example/"):
                            item.performance = performance_runs(item.crawl.pages[0].url)
                            item.rescore()
            st.session_state.comparison = competitor_analysis.compare([audit, *others])
        except ValueError as exc:
            st.error(str(exc))
    if st.session_state.get("comparison"):
        summary, pages, gaps = st.session_state.comparison
        unavailable = [row["Site"] for row in summary if not row["HTML pages"]]
        if unavailable:
            st.warning("No accessible HTML for: " + ", ".join(unavailable))
        table(summary)
        observed = pd.DataFrame(summary).dropna(subset=["SEO score"])
        if not observed.empty:
            st.plotly_chart(px.bar(observed, x="Site", y="SEO score", range_y=[0, 100],
                                   color_discrete_sequence=["#087F72"]), width="stretch")
        with st.expander("Sampled pages and keyword placement"):
            table(pages)
        st.subheader("Potential content opportunities")
        table(gaps, "No distinct competitor topics found in the sampled content.")
        download("Download comparison", summary, "competitors.csv")
        download("Download sampled competitor pages", pages, "competitor-pages.csv")
        download("Download topic opportunities", gaps, "competitor-topics.csv")

elif section == "Internal linking" and audit:
    st.caption("Suggested links use cosine similarity across page titles, headings and visible text.")
    priority = st.selectbox("Priority", ["All", "High", "Review"])
    table([row for row in audit.recommendations if priority in {"All", row["Priority"]}],
          "No suggestions for the current sample. Try a crawl with several related pages.")
    download("Download link recommendations", audit.recommendations, "internal-links.csv")

elif section == "AI content optimizer":
    st.caption("Review every draft before use. Gemini sends a bounded excerpt and your target term to Google.")
    with st.form("optimizer"):
        url = st.text_input("Page URL (optional)")
        existing = st.selectbox("Use a crawled page", ["None", *[p.url for p in audit.crawl.pages]] if audit else ["None"])
        keyword = st.text_input("Target keyword", value=audit.keyword if audit else "", max_chars=180)
        source = st.text_area("Original content", max_chars=200000)
        ai = st.checkbox("Send this content to Gemini")
        submitted = st.form_submit_button("Generate suggestions", type="primary")
    if submitted:
        try:
            item = next((page for page in audit.crawl.pages if page.url == existing), None) if audit else None
            if url.strip():
                from modules.crawler import crawl
                fetched = crawl(url, 1, 0)
                if not fetched.pages:
                    attempt = fetched.attempts[0]
                    raise ValueError(f"Page unavailable. {attempt.error or f'HTTP {attempt.status} or non-HTML content.'}")
                item = fetched.pages[0]
            original = source.strip() or (item.text if item else "")
            if not original and not keyword.strip():
                raise ValueError("Enter a keyword, page URL or original text.")
            title = item.title if item else ""
            description = item.meta.get("description", "") if item else ""
            with st.spinner("Preparing recommendations"):
                output = content_optimizer.optimize(original, keyword, title, description, ai)
            st.session_state.optimizer = (original, title, description, *output)
        except ValueError as exc:
            st.error(str(exc))
    if st.session_state.get("optimizer"):
        original, title, description, label, output, note = st.session_state.optimizer
        if note:
            st.info(note)
        left, right = st.columns(2)
        left.subheader("Original content")
        left.write(title)
        left.caption(description)
        left.text_area("Source excerpt", original[:16000], disabled=True, height=370)
        right.subheader(label)
        right.code(output, language=None, wrap_lines=True)
        right.download_button("Download suggestions", output, "content-suggestions.txt")

elif section == "AI search readiness" and audit:
    st.caption("Heuristic readiness assessment. It does not measure LLM citations or Google AI Overview rankings.")
    score = next(row["Score"] for row in audit.categories if row["Category"] == "AI search readiness")
    st.metric("Readiness score", display_value(score))
    findings({"AI search readiness"})

elif section == "Search Console analytics":
    st.caption("Analyze CSV exports you supply. Select one file at a time to avoid counting overlapping totals twice.")
    uploads = st.file_uploader("Upload query, page, date or combined exports", type="csv", accept_multiple_files=True)
    demo = st.checkbox("Use synthetic Search Console sample", value=not uploads)
    if demo or uploads:
        try:
            if demo:
                st.info("Synthetic demonstration data · No real search performance is shown.")
                data = (ROOT / "sample_data" / "search_console_synthetic.csv").read_bytes()
            else:
                choice = st.selectbox("Export to analyze", range(len(uploads)),
                                      format_func=lambda index: uploads[index].name)
                data = uploads[choice].getvalue()
            frame = search_console.load_csv(data)
            if "Date" in frame and frame["Date"].notna().any():
                dates = frame["Date"].dropna()
                start, end = dates.min().date(), dates.max().date()
                bounds = st.date_input("Date range", (start, end), min_value=start, max_value=end)
                if len(bounds) == 2:
                    frame = frame[frame["Date"].between(*map(pd.Timestamp, bounds))]
            for key in ("Query", "Page"):
                if key in frame:
                    query = st.text_input(f"Filter {key.lower()}")
                    if query:
                        frame = frame[frame[key].astype("string").str.contains(query, case=False, regex=False, na=False)]
            stats = search_console.totals(frame)
            ctr = f"{stats['CTR']:.2%}" if stats["CTR"] is not None else "Unavailable"
            pos = f"{stats['Position']:.2f}" if stats["Position"] is not None else "Unavailable"
            for col, label, value in zip(st.columns(4), ["Clicks", "Impressions", "CTR", "Average position"],
                                         [f"{stats['Clicks']:,.0f}", f"{stats['Impressions']:,.0f}", ctr, pos]):
                col.metric(label, value)
            st.caption("CTR uses total clicks ÷ impressions. Average position is weighted by impressions for rows with position.")
            if "Date" in frame:
                trend = search_console.grouped(frame, "Date")
                if not trend.empty:
                    measure = st.radio("Trend metric", ["Clicks", "Impressions", "CTR", "Position"], horizontal=True)
                    chart = px.line(trend, x="Date", y=measure, markers=True,
                                    color_discrete_sequence=["#087F72"])
                    chart.update_layout(height=320, margin=dict(l=15, r=15, t=20, b=20))
                    if measure == "CTR":
                        chart.update_yaxes(tickformat=".1%")
                    st.plotly_chart(chart, width="stretch")
            for key in ("Query", "Page"):
                if key in frame:
                    st.subheader(f"Top {key.lower()}s" if key == "Page" else "Top queries")
                    ranked = search_console.grouped(frame, key).sort_values("Clicks", ascending=False)
                    table(ranked.head(30))
                    st.write(f"{key} opportunities · high impressions, below-average CTR")
                    opportunities = search_console.opportunities(frame, key)
                    table(opportunities)
                    download(f"Download {key.lower()} opportunities", opportunities, f"search-{key.lower()}-opportunities.csv")
                    if key == "Query":
                        st.write("Queries in average positions 4–20")
                        table(ranked[pd.to_numeric(ranked["Position"], errors="coerce").between(4, 20)])
            download("Download filtered Search Console data", frame, "search-console.csv")
        except (ValueError, pd.errors.ParserError, UnicodeError):
            st.error("Unable to load the CSV. Verify its format and Clicks and Impressions columns.")

elif section == "Audit reports" and audit:
    from modules.report_generator import pdf_report

    st.caption("Download the current audit and share the findings with your team.")
    st.download_button("Download complete PDF", pdf_report(audit, st.session_state.get("demo", False)),
                       "seo-audit.pdf", "application/pdf", type="primary")
    download("Download all findings", audit.findings, "audit-findings.csv")
    download("Download page inventory", audit.inventory, "page-inventory.csv")
    download("Download link probes", audit.links, "link-probes.csv")
    download("Download keyword analysis", audit.keywords, "report-keywords.csv")
    download("Download internal linking recommendations", audit.recommendations, "report-links.csv")

else:
    st.info("Start a website audit or load the sample from Home.")
