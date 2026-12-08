from collections import Counter
import hashlib
import re
from urllib.parse import urlsplit

from modules.crawler import AGENT, sitemap
from utils.helpers import check, words
from utils.validators import same_site


def link_status(result):
    if result.error or result.status is None:
        return "Unverified"
    if result.status in {404, 410}:
        return "Broken"
    if 200 <= result.status < 300:
        return "Reachable"
    return "Unverified"


def directives(page):
    return ", ".join(filter(None, [page.meta.get("robots"), page.meta.get("googlebot"),
                                   page.headers.get("x-robots-tag")]))


def potentially_indexable(page):
    # Explicit noindex or none is a conservative signal. Header agent scoping
    # and conflicting canonical directives warrant manual review.
    return not re.search(r"\b(noindex|none)\b", directives(page), re.I)


def analyze(crawl, link_limit=12, inspect_sitemap=True):
    findings, link_rows = [], []

    def add(url, name, status, evidence, action):
        findings.append(check("Technical SEO", url, name, status, evidence, action))

    visited = {result.url: result for result in crawl.attempts}
    for result in crawl.attempts:
        classification = link_status(result)
        severity = True if classification == "Reachable" else (
            "Critical" if classification == "Broken" else None)
        add(result.url, "HTTP response", severity, result.error or result.status,
            "Check the URL and confirm whether it should be accessible.")
        if result.redirects:
            chain = " → ".join([*result.redirects, result.url])
            add(result.url, "Redirect chain", None if result.error else len(result.redirects) == 1,
                chain, "Link directly to the final valid destination and review redirect failures.")

    seed = crawl.pages[0].url if crawl.pages else crawl.seed
    rules, status = crawl.client.policy(seed)
    add(seed, "Robots.txt", True if status == "Available" else (False if status.startswith("Missing") else None),
        f"{status}. Seed allowed: {rules.can_fetch(seed, AGENT)}. "
        f"Delay: {rules.crawl_delay(AGENT)}. Rate: {rules.request_rate(AGENT)}. "
        f"Sitemaps declared: {len(list(rules.sitemaps))}.",
        "Review crawl directives and publish a sitemap reference if appropriate.")
    https = urlsplit(seed).scheme == "https" and bool(crawl.pages)
    if crawl.pages and not https:
        secure = crawl.client.fetch(seed.replace("http://", "https://", 1), read_body=False)
        https = link_status(secure) == "Reachable" and secure.url.startswith("https://")
    add(seed, "HTTPS availability", https if crawl.pages else None, seed,
        "Serve the site over HTTPS and redirect HTTP to the secure version.")
    parsed, sitemap_urls = sitemap(crawl.client, seed) if crawl.pages and inspect_sitemap else (0, set())
    add(seed, "XML sitemap", True if parsed else None, f"{parsed} XML files parsed; {len(sitemap_urls)} URLs",
        "Verify that an accessible XML sitemap is declared in robots.txt.")

    signatures = {page.url: hashlib.sha256(" ".join(words(page.text)).encode()).hexdigest()
                  for page in crawl.pages if len(words(page.text)) >= 30}
    copies = Counter(signatures.values())
    destinations = {}
    for page in crawl.pages:
        canonical = page.canonical
        good = len(canonical) == 1 and bool(canonical[0]) and same_site(page.url, canonical[0])
        add(page.url, "Canonical configuration", good, " | ".join(canonical) or "None declared",
            "Review the HTML canonical. Use one valid preferred URL and verify intentional cross-domain targets.")
        if good and canonical[0] != page.url:
            add(page.url, "Alternate canonical", False, canonical[0],
                "Confirm this URL is intended to consolidate into the canonical target.")
        add(page.url, "Potential indexability", potentially_indexable(page), directives(page) or "No exclusion found",
            "Verify that index exclusion is intentional. Use Search Console URL Inspection for Google status.")
        add(page.url, "Mobile viewport", "width=device-width" in page.meta.get("viewport", "").replace(" ", ""),
            page.meta.get("viewport", "Missing"), "Configure a responsive viewport and test on mobile.")
        add(page.url, "Crawl depth", page.depth < 3, page.depth,
            "Review paths to important pages and link to them from useful hubs.")
        sig = signatures.get(page.url)
        add(page.url, "Duplicate body text", copies[sig] == 1 if sig else None,
            f"{copies[sig]} matching pages" if sig else "Insufficient text",
            "Review exact normalized text duplication and differentiate or consolidate pages.")
        for dest, _ in page.links:
            destinations.setdefault(dest, []).append(page.url)

    if len(crawl.pages) >= 2 and sitemap_urls:
        for url in sorted(sitemap_urls - destinations.keys() - set(visited))[:20]:
            add(url, "Potential orphan", False, "Listed in sitemap. No inbound link found in sampled HTML.",
                "Confirm with a broader crawl and add a contextual route where useful.")
    probes = [(url, sources) for url, sources in destinations.items() if url not in visited]
    internal = [item for item in probes if same_site(seed, item[0])]
    external = [item for item in probes if not same_site(seed, item[0])]
    sampled = dict(internal[:(link_limit + 1) // 2] + external[:link_limit // 2])
    for url, sources in probes:
        if len(sampled) >= link_limit:
            break
        sampled.setdefault(url, sources)
    for url, sources in destinations.items():
        result = visited.get(url) or (crawl.client.fetch(url, read_body=False) if url in sampled else None)
        label = link_status(result) if result else "Not sampled"
        evidence = (result.error or str(result.status)) if result else "Outside link-check budget"
        if result and result.redirects:
            evidence += " | " + " → ".join([*result.redirects, result.url])
        link_rows.append({"Source": sources[0], "Destination": url, "Sources": len(set(sources)),
                          "Type": "Internal" if same_site(seed, url) else "External",
                          "Result": label, "Evidence": evidence})
        if result:
            add(sources[0], "Link destination", {"Broken": "Critical", "Reachable": True}.get(label),
                f"{url} | {evidence}", "Update or remove confirmed broken links, or verify untested links manually.")
    return findings, link_rows
