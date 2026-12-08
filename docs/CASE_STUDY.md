# Case study | Python.org SEO audit

Sri Mandir was the requested site. Its robots.txt policy could not be verified from this environment, so no Sri Mandir pages were audited. This case study uses Python.org as the permitted alternative.

## Scope and results

The crawl ran on 8 December 2026 with one level of discovery, a three-attempt page budget, and at most two additional link probes. Python.org's robots.txt was retrieved and allowed the sampled pages. All three returned HTTP 200.

| Page | Title | H1 count | Static text words | Internal link instances |
| --- | --- | ---: | ---: | ---: |
| [Homepage](https://www.python.org/) | Welcome to Python.org | 5 | 803 | 86 |
| [Python Software Foundation](https://www.python.org/psf-landing/) | Python Software Foundation | 5 | 511 | 72 |
| [Job Board](https://www.python.org/jobs/) | Python Job Board \| Python.org | 1 | 670 | 176 |

- **Metadata.** All three pages used the same 52-character description. Draft a Foundation-specific description about its role and a Job Board description about browsing or posting jobs. No HTML canonical was found in the sample. Review whether the site's URL variations justify explicit self-referencing canonicals.
- **Headings.** The homepage and Foundation page each had five H1 elements. Review whether a primary H1 would clarify each page's structure and demote secondary sections where appropriate. The Job Board's extracted heading sequence began with an H2 before the H1.
- **Internal links.** The crawler found two generic or empty anchors on the homepage. Check those links in context and use descriptive anchor text or an accessible name. The sample contained no missing contextual link candidates above the configured threshold.
- **Keyword usage.** “Python programming language” appeared in the homepage body and shared description, and in the Foundation page's headings. On the Job Board the phrase appeared only in the shared description. Consider job-seeker wording on that page if consistent with user intent.
- **Content and readiness.** All three pages contained structured markup. The custom readiness score was 91.7. None of the three surfaced a detected Q&A pattern. A short job-posting Q&A may help if the site has recurring questions and can answer them accurately. The job listings' text produced a high sentence-length proxy, so review the rendered list manually before making any copy changes.
- **Performance.** No PageSpeed key was configured for this case, so lab and field metrics were unavailable. The performance category was excluded and the custom overall SEO score was 88.6.

These numbers reflect a bounded static-HTML sample. Search Console, rendered layouts, field performance, external ranking data and AI citations were outside the measured scope. No changes were deployed and no traffic or ranking gains were measured.

## Reusable template

1. Record the site, date, crawl policy, target phrase, page limits and exact URLs analyzed.
2. Capture HTTP and metadata evidence, heading structure, internal links and content opportunities.
3. List lab and field metrics with source, device and availability where available.
4. Record readiness indicators and the custom score alongside its scope and limitations.
5. Prioritize changes by observed issue and suggest a way to verify each change.
6. Record outcomes only after deployment and measurement.
