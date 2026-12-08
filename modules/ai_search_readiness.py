import json
import re

from modules.technical_seo import potentially_indexable
from utils.helpers import check, words
from utils.validators import same_site


def analyze(pages):
    rows = []
    for page in pages:
        data = json.dumps(page.jsonld, ensure_ascii=False).casefold()
        article = any(x in data for x in ('"article"', '"blogposting"', '"newsarticle"'))
        heads = [(level, title) for level, title in page.headings if title]
        tokens = words(page.text)
        topical_overlap = set(words(" ".join(title for _, title in heads))) & set(tokens)
        external = any(not same_site(page.url, url) and len(words(anchor)) > 1 for url, anchor in page.links)
        tests = [
            ("Structured data", page.structured, "Add accurate, applicable structured data."),
            ("Parseable JSON-LD", bool(page.jsonld), "Check JSON-LD syntax and validate eligible markup."),
            ("Descriptive headings", any(level == 1 and len(words(title)) >= 2 for level, title in heads),
             "Give the primary section a clear, topic-specific heading."),
            ("Question and answer structure", bool(page.answers) or '"faqpage"' in data,
             "Use question headings and nearby answers if they fit the content."),
            ("Direct answer", any(5 <= len(words(answer)) <= 60 for _, answer in page.answers)
             if page.answers else None, "Place a concise answer directly below the relevant question."),
            ("Article author", bool(page.meta.get("author") or '"author"' in data) if article else None,
             "Identify the author or editorial team where appropriate."),
            ("Publication date", bool(page.dates or page.meta.get("article:published_time")
                                      or '"datepublished"' in data) if article else None,
             "Surface the actual publication date on editorial content."),
            ("Modification date", bool(page.meta.get("article:modified_time") or '"datemodified"' in data)
             if article else None, "Show a modification date when the article is materially updated."),
            ("Possible source references", external if article else None,
             "Cite original sources where the article makes verifiable claims."),
            ("Content organization", any(level >= 2 for level, _ in heads) if len(tokens) >= 100 else None,
             "Divide longer content into descriptive sections."),
            ("Content clarity proxy", len(tokens) / max(1, len(re.findall(r'[.!?](?:\s|$)', page.text))) <= 30
             if tokens else None, "Review long passages for clarity."),
            ("Topic coverage proxy", len(topical_overlap) >= 4 if len(tokens) >= 50 else None,
             "Use headings that reflect the main concepts and entities covered."),
            ("Potential indexability", potentially_indexable(page),
             "Review exclusion directives and verify real index status in Search Console."),
        ]
        rows.extend(check("AI search readiness", page.url, name, status,
                          "Detected" if status else ("Needs review" if status is False else "Not applicable"),
                          action) for name, status, action in tests)
    return rows
