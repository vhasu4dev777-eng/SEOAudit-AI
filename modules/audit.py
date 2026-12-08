from dataclasses import dataclass
from datetime import datetime, timezone

from modules import ai_search_readiness, internal_linking, onpage_seo, scoring, technical_seo
from modules.crawler import Crawl, crawl
from modules.keyword_analysis import keyword_rows


@dataclass
class Audit:
    crawl: Crawl
    date: str
    keyword: str
    findings: list
    inventory: list
    links: list
    keywords: list
    recommendations: list
    performance: dict
    score: float | None = None
    categories: list | None = None

    def rescore(self):
        self.score, self.categories = scoring.calculate(self.findings, self.performance)
        if not self.crawl.pages:
            self.score = None


def assess(result, keyword="", link_limit=12, inspect_sitemap=True):
    onpage, inventory = onpage_seo.analyze(result.pages, keyword)
    technical, links = technical_seo.analyze(result, link_limit, inspect_sitemap)
    recommendations, assessed = internal_linking.recommend(result.pages)
    findings = (onpage + technical + internal_linking.findings(result.pages, recommendations, assessed)
                + ai_search_readiness.analyze(result.pages))
    audit = Audit(result, datetime.now(timezone.utc).isoformat(timespec="seconds"), keyword, findings,
                  inventory, links, keyword_rows([p.text for p in result.pages], keyword), recommendations, {})
    audit.rescore()
    return audit


def run(url, keyword="", max_pages=20, depth=2, progress=None, link_limit=12):
    return assess(crawl(url, max_pages, depth, progress), keyword, link_limit)
