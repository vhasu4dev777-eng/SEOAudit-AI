# SEOAudit AI interview guide

## Short explanation

I built a Python and Streamlit tool that crawls public websites and turns real page findings into prioritized SEO recommendations. It also compares competitor content, suggests internal links and turns Search Console CSVs into performance charts.

## Technical walkthrough

Users submit a URL and select crawl limits. The crawler validates HTTP destinations, resolves public addresses and pins each connection to one of those addresses. Redirects are followed explicitly and validated. BeautifulSoup extracts server-rendered HTML data. A bounded breadth-first traversal avoids repeated pages and applies robots policies and request pacing.

| Module | Responsibility |
| --- | --- |
| `crawler` and `validators` | Public URL validation, DNS and TLS handling, robots parsing, link discovery and bounded XML sitemap parsing. |
| `onpage_seo` and `technical_seo` | Page and site checks that return evidence, severity and recommended actions. |
| `keyword_analysis` and `competitor_analysis` | Phrase frequency, TF-IDF, intent heuristics and sampled topic comparisons. |
| `internal_linking` | Sparse TF-IDF features and pairwise cosine similarity with existing-link exclusions. |
| `content_optimizer` | Rules plus optional Gemini generation with system instructions and bounded, untrusted input. |
| `ai_search_readiness` | Observable HTML and text checks for structured, interpretable content. |
| `performance` | PageSpeed response normalization for Lighthouse and CrUX. |
| `search_console` | CSV normalization, filtering and impression-weighted analytics. |
| `audit`, `scoring` and `report_generator` | Module orchestration, category scoring and ReportLab PDFs. |
| `app.py` | Streamlit state, Plotly charts, filters, progress and downloads. |

BeautifulSoup handles irregular HTML without running scripts. Scikit-learn gives deterministic, inspectable content features. Pandas handles uploaded tabular data. Plotly gives readers interactive charts. Requests calls Google endpoints and urllib3 handles DNS-pinned website connections. Streamlit reduces dashboard plumbing. Pytest fixtures cover edge cases without requiring Google credentials.

## SEO interview questions

**What is the difference between crawling and indexing?** Crawling fetches a resource. Indexing incorporates content into a search engine's index. Page access and directives inform evaluation, and actual status requires a source such as Search Console URL Inspection.

**What would you investigate for high impressions and low CTR?** Start with query, page, device and position context. Compare the search intent and snippet with the landing page. Review the SERP and look for mismatches before changing the title or description.

**How do you diagnose a broken link?** A confirmed 404 or 410 is evidence. Rate limiting, blocking and transient failures need further verification.

**Why do internal links matter?** They improve discovery and navigation. A descriptive anchor gives visitors context about where the link leads.

## Project interview questions

**How are recommendations prioritized?** Critical findings and warnings are backed by observations. Missing data is visible and excluded from scoring. Content similarity produces candidates for editorial review.

**How do you find competitor gaps?** Rank phrases with TF-IDF and compare sampled topic coverage. External ranking data is needed to establish positions or ranking gaps.

**What happens if Google APIs are unavailable?** All HTML, NLP, CSV and rule-based flows still work. The performance weight is redistributed when there is no usable Lighthouse run.

**How do you handle prompt injection?** Keep trusted instructions in a system message and pass crawled text as untrusted bounded input. The model has no publishing or tool access. Human review remains part of the workflow.

**What would you add next?** Compare repeated crawls using consented local history. Add rendered HTML inspection for sites where it is permitted, and extend multilingual text analysis.
