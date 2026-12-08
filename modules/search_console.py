"""Analyze each Search Console export at its own aggregation grain."""
from io import BytesIO
import re

import numpy as np
import pandas as pd

ALIASES = {"date": "Date", "day": "Date", "query": "Query", "top queries": "Query",
           "queries": "Query", "page": "Page", "top pages": "Page", "pages": "Page", "url": "Page",
           "clicks": "Clicks", "impressions": "Impressions", "ctr": "CTR",
           "position": "Position", "average position": "Position", "avg position": "Position"}


def load_csv(data):
    frame = pd.read_csv(BytesIO(data), encoding="utf-8-sig", sep=None, engine="python")
    frame = frame.rename(columns=lambda name: ALIASES.get(
        re.sub(r"[_\s]+", " ", name.strip().casefold()), name))
    if frame.columns.duplicated().any():
        raise ValueError("Two CSV columns map to the same Search Console field.")
    if not {"Clicks", "Impressions"} <= set(frame.columns):
        raise ValueError("CSV must contain Clicks and Impressions.")
    for column in ("Clicks", "Impressions", "Position"):
        if column in frame:
            values = pd.to_numeric(frame[column].astype(str).str.replace(",", "", regex=False), errors="coerce")
            frame[column] = values.where(np.isfinite(values) & (values >= (1 if column == "Position" else 0)))
    frame = frame.dropna(subset=["Clicks", "Impressions"]).copy()
    if frame.empty:
        raise ValueError("No rows contain valid click and impression counts.")
    if "Date" in frame:
        frame["Date"] = pd.to_datetime(frame["Date"], errors="coerce", format="mixed").dt.normalize()
    frame["CTR"] = frame["Clicks"].div(frame["Impressions"].replace(0, np.nan))
    return frame


def totals(frame):
    clicks, impressions = frame[["Clicks", "Impressions"]].sum()
    weighted = None
    if "Position" in frame:
        valid = frame.dropna(subset=["Position"])
        if valid["Impressions"].sum():
            weighted = float(np.average(valid["Position"], weights=valid["Impressions"]))
    return {"Clicks": clicks, "Impressions": impressions, "CTR": clicks / impressions if impressions else None,
            "Position": weighted}


def grouped(frame, key):
    rows = [{key: value, **totals(group)} for value, group in frame.groupby(key)]
    return pd.DataFrame(rows, columns=[key, "Clicks", "Impressions", "CTR", "Position"])


def opportunities(frame, key):
    rows = grouped(frame, key)
    cutoff = max(20, rows["Impressions"].median()) if not rows.empty else 20
    overall = totals(frame)["CTR"]
    result = rows[(rows["Impressions"] >= cutoff) & (rows["CTR"] < overall)].copy() if overall is not None else rows.iloc[:0].copy()
    result["Recommendation"] = "Review search intent and improve the title and snippet for this result."
    return result.sort_values("Impressions", ascending=False)
