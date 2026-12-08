from collections import Counter
import re

from utils.helpers import check, has_phrase, words
from utils.validators import same_site


def analyze(pages, keyword=""):
    titles = Counter(page.title.casefold() for page in pages if page.title)
    descriptions = Counter(page.meta["description"].casefold() for page in pages
                           if page.meta.get("description"))
    findings, inventory = [], []
    for page in pages:
        def add(name, status, evidence, action, category="On-page SEO"):
            findings.append(check(category, page.url, name, status, evidence, action))

        desc = page.meta.get("description", "")
        for label, value, counts, low, high in [
            ("Title", page.title, titles, 25, 65), ("Meta description", desc, descriptions, 70, 165)
        ]:
            add(f"{label} presence", True if value else "Critical", value or "Missing",
                f"Write a unique, descriptive {label.lower()}.")
            if value:
                add(f"{label} length", low <= len(value) <= high, f"{len(value)} characters",
                    "Review clarity and likely snippet truncation. The range is a review heuristic.")
                add(f"{label} uniqueness", counts[value.casefold()] == 1, counts[value.casefold()],
                    f"Differentiate this {label.lower()} from the other crawled pages.")
        levels = [level for level, _ in page.headings]
        add("H1", levels.count(1) == 1, f"{levels.count(1)} H1 headings",
            "Use one descriptive primary heading when appropriate for the page layout.")
        hierarchy = bool(levels) and levels[0] == 1 and all(b <= a + 1 for a, b in zip(levels, levels[1:]))
        add("Heading hierarchy", hierarchy, " → ".join(map(str, levels)) or "No headings",
            "Use nesting that reflects the document outline.")
        missing = sum(alt is None for _, alt in page.images)
        empty = sum(alt == "" for _, alt in page.images)
        add("Image alt attributes", missing == 0, f"{missing} missing; {empty} empty",
            "Describe informative images. Verify that empty alt text is intentional on decorative images.")
        generic = sum(text.strip().casefold() in {"", "click here", "read more", "learn more", "here"}
                      for _, text in page.links)
        add("Descriptive link anchors", generic == 0, f"{generic} generic or empty anchors",
            "Describe the linked destination in the anchor text or accessible name.")
        add("Open Graph", bool(page.meta.get("og:title") and page.meta.get("og:description")),
            ", ".join(k for k in page.meta if k.startswith("og:")) or "Missing",
            "Provide share metadata where social previews matter.")
        add("Structured data", page.structured, "Markup found" if page.structured else "None detected",
            "Add schema markup where the visible page content qualifies, then validate it.")
        tokens = words(page.text)
        sentences = len([s for s in re.split(r"[.!?]+(?:\s|$)", page.text) if s.strip()])
        average = round(len(tokens) / sentences, 1) if sentences else None
        add("Content coverage", len(tokens) >= 100, f"{len(tokens)} words",
            "Review whether the page gives readers enough information for its purpose.", "Content optimization")
        add("Sentence length proxy", average <= 25 if average is not None else None,
            f"{average} words per sentence" if average is not None else "Unavailable",
            "Check long sentences and split them where that improves clarity.", "Content optimization")
        places = {label: has_phrase(value, keyword) for label, value in (
            ("Title", page.title), ("Meta description", desc), ("Headings", " ".join(t for _, t in page.headings)),
            ("Body", page.text))} if keyword.strip() else {}
        if places:
            add("Target phrase placement", places["Body"] and (places["Title"] or places["Headings"]),
                ", ".join(k for k, v in places.items() if v) or "Phrase absent",
                "Check topical alignment and use the phrase naturally in prominent sections.",
                "Content optimization")
        inventory.append({"URL": page.url, "Title": page.title, "Meta description": desc,
                          **{f"H{i}": " | ".join(t for level, t in page.headings if level == i)
                             for i in range(1, 4)},
                          "Words": len(tokens), "Words / sentence": average,
                          "Internal links": sum(same_site(page.url, target) for target, _ in page.links),
                          "External links": sum(not same_site(page.url, target) for target, _ in page.links),
                          "Missing alt": missing, "Empty alt": empty, "Structured data": page.structured,
                          "Phrase placement": ", ".join(k for k, v in places.items() if v)})
    return findings, inventory
