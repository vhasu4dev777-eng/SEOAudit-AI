import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from utils.helpers import check


def recommend(pages, cutoff=0.18):
    if len(pages) < 2:
        return [], False
    documents = [" ".join([page.title, *(text for _, text in page.headings), page.text]) for page in pages]
    model = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), max_features=10000)
    try:
        similarity = cosine_similarity(model.fit_transform(documents))
    except ValueError:
        return [], False
    rows = []
    for i, source in enumerate(pages):
        existing = {url for url, _ in source.links}
        for j in np.argsort(-similarity[i], kind="stable"):
            dest, score = pages[j], float(similarity[i, j])
            aliases = {dest.url, *dest.redirects, *dest.canonical}
            if i == j or score < cutoff or existing & aliases:
                continue
            anchor = next((text for level, text in dest.headings if level == 1 and text), dest.title)
            if not anchor:
                continue
            rows.append({"Source URL": source.url, "Destination URL": dest.url, "Similarity": round(score, 3),
                         "Suggested anchor": anchor[:100],
                         "Reason": "The pages share terms in visible text, titles or headings.",
                         "Priority": "High" if score >= 0.4 else "Review"})
    return sorted(rows, key=lambda row: -row["Similarity"]), True


def findings(pages, rows, assessed):
    missing = {row["Source URL"] for row in rows}
    return [check("Internal linking", page.url, "Related page coverage",
                  page.url not in missing if assessed else None,
                  "Related unlinked page found" if page.url in missing else (
                      "No strong unlinked match found" if assessed else "At least two analyzable pages needed"),
                  "Review the suggested contextual links and add those that help readers.") for page in pages]
