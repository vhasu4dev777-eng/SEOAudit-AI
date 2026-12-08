# SEO concepts

## SEO fundamentals

Search engine optimization makes pages easier to discover, understand and use. Traffic depends on demand, competition, relevance and the experience visitors get after clicking. Define an audience and conversion goal before interpreting changes.

| Area | What it covers |
| --- | --- |
| On-page | Titles, headings, text, descriptions, images and page-level links. |
| Technical | Discovery, HTTP responses, redirects, canonicalization, rendering, performance and indexing directives. |
| Off-page | Signals outside the site, including editorial backlinks, brand mentions and reputation. |

Titles and descriptions help visitors understand what a page offers. Search engines may rewrite them. Word count and keyword frequency help diagnose content coverage and have no universal optimum.

## Crawling and indexing

A crawler discovers URLs and fetches permitted resources. Indexing is a separate decision about storing a page in a search index. Robots.txt controls crawl access. A `noindex` directive needs to be visible to a search crawler for it to act on the directive. A canonical communicates a preferred URL, and search engines can select a different one. XML sitemaps help discovery and can include URLs whose index status still needs verification.

HTTP 404 and 410 indicate a missing resource in the sampled response. HTTP 429 indicates rate limiting. Timeouts and access challenges leave link status unverified. Review important inaccessible destinations manually.

## Keyword research and search intent

Start with the audience's wording, then review first-party queries and a keyword provider's export where available. TF-IDF extracts phrases distinctive within a collection of documents. Counts describe the text observed in a crawl. Search volume describes demand from an external source.

| Intent | Example |
| --- | --- |
| Informational | How to grow basil |
| Navigational | Python official documentation |
| Commercial investigation | Best pots for indoor herbs |
| Transactional | Buy basil seedlings |

Review search results for ambiguous terms. A single query may express multiple intents.

## Internal links and content gaps

Contextual links give visitors a route to related pages. Anchor text should explain the destination. Orphan candidates require enough crawl and sitemap coverage to confirm. A content gap is an underrepresented topic in the sampled pages. A ranking gap requires observed ranking data for comparable queries, locations, devices and dates.

## Core Web Vitals

LCP relates to when the largest visible content element renders. INP summarizes responsiveness to interactions. CLS measures unexpected layout shifts. Lighthouse reports a controlled lab run, while CrUX field data aggregates real-user experiences for eligible pages or origins. FCP and TTFB provide more loading context, and Speed Index and TBT are useful Lighthouse diagnostics.

## Search Console metrics

Clicks count qualifying clicks from search. Impressions count qualifying appearances. Aggregate CTR divides clicks by impressions. Position summarizes the topmost position under the export's scope. SEOAudit AI uses impression weighting for rows that include position. Apply filters within one export grain and avoid merging separate date, page and query reports as additive totals.

## AI search and GEO

Generative Engine Optimization describes efforts to improve how easily generative search systems interpret content. Clear headings, succinct answers, accurate structured data and relevant authorship or citations can help readers interpret material. The app measures these observable properties through a heuristic. Direct visibility and citations require independent evidence.
