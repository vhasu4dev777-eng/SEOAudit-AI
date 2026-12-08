from collections import Counter
import re

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, TfidfVectorizer

from utils.helpers import words


def phrases(text):
    tokens = words(text)
    for size in (1, 2, 3):
        for i in range(len(tokens) - size + 1):
            group = tokens[i:i + size]
            if all(token not in ENGLISH_STOP_WORDS and len(token) > 1 for token in group):
                yield " ".join(group)


def keyword_rows(documents, target="", limit=60):
    documents = [document for document in documents if document.strip()]
    if not documents:
        return []
    vectorizer = TfidfVectorizer(analyzer=phrases, max_features=8000)
    try:
        matrix = vectorizer.fit_transform(documents)
    except ValueError:
        return []
    counts = Counter(term for doc in documents for term in phrases(doc))
    topics = vectorizer.get_feature_names_out()
    scores = np.asarray(matrix.mean(axis=0)).ravel()
    selected = sorted(range(len(topics)), key=lambda i: (-scores[i], topics[i]))
    anchor = set(words(target)) - ENGLISH_STOP_WORDS
    if anchor:
        selected.sort(key=lambda i: not bool(set(topics[i].split()) & anchor))
    return [{"Phrase": str(topics[i]), "Words": len(topics[i].split()), "Occurrences": counts[topics[i]],
             "TF-IDF": round(float(scores[i]), 4), "Intent heuristic": intent(topics[i])}
            for i in selected[:limit]]


def intent(query):
    query = query.casefold().strip()
    patterns = [
        ("Transactional", r"\b(buy|book|order|hire|coupon|subscribe|download|reserve)\b"),
        ("Commercial investigation", r"\b(best|price|pricing|review|compare|versus|vs|alternatives)\b"),
        ("Navigational", r"\b(login|log in|official|website|homepage|sign in)\b"),
    ]
    return next((label for label, pattern in patterns if re.search(pattern, query)), "Informational")


def import_keywords(data):
    for encoding in ("utf-8-sig", "utf-16", "cp1252"):
        try:
            text = data.decode(encoding)
            break
        except UnicodeError:
            continue
    else:
        raise ValueError("The CSV encoding could not be read.")
    from io import StringIO

    for line, value in enumerate(text.splitlines()[:12]):
        if not re.search(r'(?:^|[,;\t])\s*"?keyword(?:s| phrase)?"?\s*(?:[,;\t]|$)', value, re.I):
            continue
        frame = pd.read_csv(StringIO(text), skiprows=line, sep=None, engine="python")
        return frame
    raise ValueError("Expected a Keyword column. Export a CSV from your keyword tool.")
