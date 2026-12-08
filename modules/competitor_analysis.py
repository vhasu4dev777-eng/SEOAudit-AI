from urllib.parse import urlsplit

from modules.keyword_analysis import keyword_rows
from modules.scoring import calculate


def compare(audits):
    summary, pages, opportunities = [], [], []
    topic_sets = []
    for item in audits:
        host = urlsplit(item.crawl.pages[0].url if item.crawl.pages else item.crawl.seed).hostname
        rows = item.inventory
        topics = keyword_rows([page.text for page in item.crawl.pages])
        topic_sets.append((host, {row["Phrase"]: row for row in topics}))
        strengths = []
        if rows and all(row["Title"] and row["Meta description"] for row in rows):
            strengths.append("Metadata present on all sampled pages")
        if rows and all(row["Structured data"] for row in rows):
            strengths.append("Structured markup on all sampled pages")
        if rows and all(row["H1"] for row in rows):
            strengths.append("H1 present on all sampled pages")
        summary.append({"Site": host, "Seed URL": item.crawl.seed, "HTML pages": len(rows), "SEO score": item.score,
                        "Mean words": round(sum(row["Words"] for row in rows) / len(rows)) if rows else None,
                        "Pages with structured data": sum(row["Structured data"] for row in rows),
                        "Internal links / page": round(sum(row["Internal links"] for row in rows) / len(rows), 1)
                        if rows else None, "Mobile performance": item.performance.get("mobile", {}).get("score"),
                        "Desktop performance": item.performance.get("desktop", {}).get("score"),
                        "Leading topics": ", ".join(row["Phrase"] for row in topics[:6]),
                        "Observed strengths": " | ".join(strengths)})
        for row in rows:
            page_checks = [finding for finding in item.findings if finding["URL"] == row["URL"]
                           and finding["Check"] != "Potential orphan"]
            pages.append({"Site": host, "Page check score": calculate(page_checks)[0], **row})
    if topic_sets and audits[0].crawl.pages:
        own = {row["Phrase"] for row in keyword_rows([page.text for page in audits[0].crawl.pages], limit=8000)}
        for host, topics in topic_sets[1:]:
            candidates = [row for term, row in topics.items() if term not in own and row["Words"] >= 2]
            for row in candidates[:12]:
                opportunities.append({"Competitor": host, "Candidate topic": row["Phrase"],
                                      "Occurrences": row["Occurrences"], "Intent": row["Intent heuristic"],
                                      "Recommendation": "Validate relevance and expand coverage where it serves the audience."})
    return summary, pages, opportunities
