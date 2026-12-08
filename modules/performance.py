import os

import requests

from utils import config
from utils.validators import normalize, public_ips

ENDPOINT = "https://www.googleapis.com/pagespeedonline/v5/runPagespeed"
METRICS = {
    "LCP": ("largest-contentful-paint", "LARGEST_CONTENTFUL_PAINT_MS", "ms"),
    "INP": (None, "INTERACTION_TO_NEXT_PAINT", "ms"),
    "CLS": ("cumulative-layout-shift", "CUMULATIVE_LAYOUT_SHIFT_SCORE", ""),
    "FCP": ("first-contentful-paint", "FIRST_CONTENTFUL_PAINT_MS", "ms"),
    "TTFB": ("server-response-time", "EXPERIMENTAL_TIME_TO_FIRST_BYTE", "ms"),
    "Speed Index": ("speed-index", None, "ms"),
    "TBT": ("total-blocking-time", None, "ms"),
}


def parse(payload):
    lighthouse = payload.get("lighthouseResult", {})
    audits = lighthouse.get("audits", {})
    score = lighthouse.get("categories", {}).get("performance", {}).get("score")
    if lighthouse.get("runtimeError"):
        score, audits = None, {}
    page = payload.get("loadingExperience", {}).get("metrics", {})
    origin = payload.get("originLoadingExperience", {}).get("metrics", {})
    rows = []
    for name, (lab, field, unit) in METRICS.items():
        field_values = [scope.get(field, {}).get("percentile") for scope in (page, origin)]
        if name == "CLS":
            field_values = [v / 100 if v is not None else None for v in field_values]
        rows.append({"Metric": name, "Unit": unit, "Lighthouse lab": audits.get(lab, {}).get("numericValue"),
                     "Page field p75": field_values[0], "Origin field p75": field_values[1]})
    opportunities = [{"Finding": audit.get("title", key), "Details": audit.get("description", ""),
                      "Estimated savings ms": audit.get("details", {}).get("overallSavingsMs")}
                     for key, audit in audits.items() if audit.get("details", {}).get("type") == "opportunity"
                     and isinstance(audit.get("score"), (float, int)) and audit["score"] < 0.9]
    return {"score": round(score * 100) if score is not None else None, "metrics": rows,
            "opportunities": opportunities, "error": "" if score is not None else "Lab run unavailable."}


def analyze(url, strategy):
    key = os.getenv("PAGESPEED_API_KEY", "").strip()
    if not key:
        return {"score": None, "error": "Set PAGESPEED_API_KEY to enable PageSpeed."}
    try:
        url = normalize(url)
        public_ips(url)
        response = requests.get(ENDPOINT, params={"url": url, "strategy": strategy,
                                                 "category": "performance", "key": key},
                                timeout=(5, 65), allow_redirects=False)
        if response.status_code != 200:
            return {"score": None, "error": f"PageSpeed returned HTTP {response.status_code}. Check key or quota."}
        return parse(response.json())
    except ValueError:
        return {"score": None, "error": "Invalid URL or unexpected PageSpeed response."}
    except (requests.RequestException, AttributeError, TypeError):
        return {"score": None, "error": "The PageSpeed service is unavailable or timed out."}
