WEIGHTS = {"On-page SEO": 25, "Technical SEO": 20, "Content optimization": 20,
           "Internal linking": 15, "Website performance": 10, "AI search readiness": 10}
POINTS = {"Passed": 100, "Warning": 50, "Critical": 0}


def calculate(findings, performance=None):
    buckets = {name: [] for name in WEIGHTS}
    for finding in findings:
        severity = finding["Severity"]
        if severity in POINTS:
            buckets[finding["Category"]].append(POINTS[severity])
    buckets["Website performance"] = [item["score"] for item in (performance or {}).values()
                                      if item.get("score") is not None]
    active = sum(WEIGHTS[name] for name, values in buckets.items() if values)
    scores, overall = [], 0
    for name, values in buckets.items():
        score = sum(values) / len(values) if values else None
        weight = 100 * WEIGHTS[name] / active if values else 0
        if score is not None:
            overall += score * weight / 100
        scores.append({"Category": name, "Score": round(score, 1) if score is not None else None,
                       "Base weight": WEIGHTS[name], "Applied weight": round(weight, 1),
                       "Scored checks / runs": len(values)})
    return (round(overall, 1) if active else None), scores
