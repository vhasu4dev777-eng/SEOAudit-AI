# SEOAudit AI

SEOAudit AI is a local Streamlit application for auditing public website HTML, prioritizing SEO issues, and turning crawl and search-performance data into content recommendations. It brings together checks that otherwise require separate tools and documents.

## Features

- Robots-aware, rate-limited single-page and multi-page crawling with URL validation, redirect checks and public-address connection pinning.
- On-page and technical findings with severity, evidence and next steps. Review titles, metadata, headings, alt text, links, canonicals, sitemaps, viewport tags and potential indexability.
- Keyword frequency, TF-IDF phrases, intent heuristics and imported keyword data. Compare your site with up to three competitors and explore potential topic gaps.
- Internal link opportunities based on cosine similarity across page titles, headings and body text.
- Rule-based and optional Gemini-assisted content optimization, plus a heuristic AI search readiness assessment.
- Optional mobile and desktop PageSpeed Insights with Lighthouse lab metrics, CrUX field metrics and suggested fixes.
- Search Console CSV analytics with date, query and page filters, weighted average position and low-CTR opportunities.
- PDF and CSV exports. The local synthetic website and Search Console sample work without keys.

## Architecture

~~~mermaid
**[Try the live app on Streamlit](https://seoaudit-ai.streamlit.app/)**

flowchart LR
    UI[Streamlit workspace] --> Crawler[Bounded public HTML crawler]
    Crawler --> Audit[On-page, technical and readiness checks]
    Crawler --> NLP[TF-IDF keywords, gaps and link suggestions]
    Audit --> Score[Weighted SEO score]
    NLP --> Score
    Score --> UI
    UI --> PSI[Optional PageSpeed Insights]
    PSI --> Score
    UI --> AI[Optional Gemini drafts]
    CSV[Search Console and keyword CSVs] --> UI
    UI --> Reports[PDF and CSV downloads]
~~~

`app.py` contains the Streamlit views. `modules/` contains the crawler, audit checks, API integrations, analytics and reporting. `utils/` holds URL validation, environment loading and CSV formatting. `sample_data/` contains synthetic demo inputs, `tests/` contains pytest and dashboard checks, and `docs/` contains the case study, SEO concepts and portfolio material.

## Run on Windows

Tested with Python 3.13. In PowerShell, open the project folder and run:

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
~~~

Open the local URL shown in the terminal. Try **Load sample audit**, or enter a public URL and select **Run SEO audit**. Use a single-page audit and zero link probes for the smallest request footprint. The page budget counts crawl attempts, with separate bounded requests for robots.txt, sitemaps and link probes. Streamlit retains results during navigation in the current session.

### Optional API setup

Copy `.env.example` to `.env` and restart Streamlit after editing it.

| Variable | Where to get it or how to set it |
| --- | --- |
| `GEMINI_API_KEY` | Create a key in [Google AI Studio](https://aistudio.google.com/apikey). |
| `GEMINI_MODEL` | Enter a model ID available to your account that supports `generateContent`, without the `models/` prefix. See the [Gemini model reference](https://ai.google.dev/gemini-api/docs/models). |
| `PAGESPEED_API_KEY` | Enable PageSpeed Insights API in a Google Cloud project and set a restricted API key. See the [Google setup guide](https://developers.google.com/speed/docs/insights/v5/get-started/). |

API calls require an explicit action in the dashboard. Review provider quotas and terms before enabling them. Gemini receives a bounded source excerpt, keyword and available original metadata when selected. Use the rule-based optimizer for local processing.

## Application screenshots

![Start a website audit](screenshots/home.png)

![SEO overview for a synthetic sample audit](screenshots/overview.png)

![Synthetic Search Console analytics](screenshots/search-console.png)

## Scoring

| Category | Base weight |
| --- | ---: |
| On-page SEO | 25% |
| Technical SEO | 20% |
| Content optimization | 20% |
| Internal linking | 15% |
| Website performance | 10% |
| AI search readiness | 10% |

Each applicable check contributes 100 points for a pass, 50 for a warning and 0 for a critical issue. Category scores average applicable check instances. The performance score averages available mobile and desktop Lighthouse results. Available category weights are divided by their combined base weight. The overall score is the weighted mean, shown to one decimal. An audit with no analyzed HTML has no overall score. Category weights and scored check counts appear in the dashboard.

Titles of 25–65 characters, descriptions of 70–165 characters, 100-word coverage and 25-word sentence averages are editorial prompts for manual review. Internal links use a 0.18 similarity cutoff with higher priority at 0.40. Scores express this application's checks, and Google uses its own ranking and indexing systems.

## Test and explore

~~~powershell
.\.venv\Scripts\python.exe -m pytest -q
~~~

- [Case study and reusable template](docs/CASE_STUDY.md)
- [SEO concepts](docs/SEO_CONCEPTS.md)
- [Interview guide](docs/INTERVIEW_GUIDE.md)
- [Resume project entry](docs/RESUME.md)
- [Project status](PROJECT_STATUS.md)

## Limitations and possible extensions

The crawler uses server-returned HTML, samples destinations and sitemap files, and stays on an exact hostname after the seed redirects. It has no JavaScript rendering, login or Search Console OAuth. HTTPS validation uses trusted certificates and blocks unverifiable robots policies. Geo-restrictions and bot challenges can limit results. Technical signals do not confirm inclusion in Google's index. Layout and sentence heuristics may be noisy on navigation-heavy pages or non-English text. Topic differences require editorial validation. Search volume, ranking and CPC only appear when supplied in an import. AI readiness does not track citations or visibility, and Gemini output requires review. Search Console exports can omit rows and report differently by aggregation grain. Session history is temporary.

Future work could add opt-in SQLite history, an authorized rendering workflow, more languages and cross-crawl comparisons. For a public deployment, add application-level access controls and infrastructure egress restrictions before accepting untrusted traffic.
