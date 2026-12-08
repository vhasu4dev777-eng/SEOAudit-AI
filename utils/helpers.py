import re

import pandas as pd


def words(text):
    return re.findall(r"[^\W\d_]+(?:['’][^\W\d_]+)?", text.casefold())


def has_phrase(text, phrase):
    tokens = words(phrase)
    return bool(tokens) and f" {' '.join(tokens)} " in f" {' '.join(words(text))} "


def check(category, url, name, outcome, evidence, action):
    status = {True: "Passed", False: "Warning", None: "Unavailable"}.get(outcome, outcome)
    return dict(Category=category, URL=url, Check=name, Severity=status,
                Evidence=str(evidence), Recommendation=action if status != "Passed" else "")


def csv_bytes(rows):
    frame = pd.DataFrame(rows).copy()
    # Keep website and upload strings from executing as spreadsheet formulas.
    def escape(value):
        if isinstance(value, str) and (value.startswith(("\t", "\r", "\n"))
                                      or value.lstrip().startswith(("=", "+", "-", "@"))):
            return "'" + value
        return value

    frame.columns = [escape(column) for column in frame.columns]
    for column in frame.select_dtypes(include=["object", "string"]):
        frame[column] = frame[column].map(escape)
    return frame.to_csv(index=False).encode("utf-8-sig")
