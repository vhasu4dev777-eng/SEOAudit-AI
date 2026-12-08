"""Small, robots-aware breadth-first crawl of static documents."""
from collections import deque
from dataclasses import dataclass, field
import json
import ssl
import threading
import time
from urllib.parse import urljoin, urlsplit

import urllib3
import certifi
from bs4 import BeautifulSoup
from defusedxml import ElementTree
from defusedxml.common import DefusedXmlException
from protego import Protego

from utils.validators import normalize, origin, public_ips, same_site

AGENT = "SEOAuditAI"
MAX_BODY = 2_000_000
_last_request = 0.0
_site_delay = {}
_scheduler = threading.Lock()
_tls = ssl.create_default_context()
_tls.load_verify_locations(certifi.where())


@dataclass
class Fetch:
    url: str
    status: int | None = None
    headers: dict = field(default_factory=dict)
    body: bytes = b""
    redirects: list = field(default_factory=list)
    error: str = ""


def request(url, delay=0.75, read_body=True):
    """Pin the connection to a validated address while preserving TLS identity."""
    global _last_request
    parts = urlsplit(url)
    addresses = public_ips(url)
    target = parts.path + ("?" + parts.query if parts.query else "")
    options = dict(timeout=urllib3.Timeout(connect=4, read=6), retries=False)
    if parts.scheme == "https":
        pool = urllib3.HTTPSConnectionPool(addresses[0], server_hostname=parts.hostname,
                                           assert_hostname=parts.hostname, ssl_context=_tls,
                                           **options)
    else:
        pool = urllib3.HTTPConnectionPool(addresses[0], **options)
    try:
        with _scheduler:
            now = time.monotonic()
            if len(_site_delay) > 512:
                for host, next_time in list(_site_delay.items()):
                    if next_time <= now:
                        del _site_delay[host]
            time.sleep(max(0, _last_request + 0.75 - now,
                           _site_delay.get(parts.hostname, 0) - now))
            _last_request = time.monotonic()
            _site_delay[parts.hostname] = _last_request + delay
        response = pool.urlopen("GET", target, headers={"Host": parts.netloc,
                                "User-Agent": f"{AGENT}/1.0", "Accept-Encoding": "identity"},
                                redirect=False, preload_content=False)
        headers = {k.lower(): v for k, v in response.headers.items()}
        result = Fetch(url, response.status, headers)
        if response.status == 200 and read_body:
            if headers.get("content-encoding", "identity").lower() != "identity":
                result.error = "Unsupported content encoding."
                return result
            deadline = time.monotonic() + 10
            chunks = bytearray()
            for chunk in response.stream(16384, decode_content=False):
                chunks.extend(chunk)
                if len(chunks) > MAX_BODY or time.monotonic() > deadline:
                    result.error = "Response exceeded the size or time limit."
                    return result
            result.body = bytes(chunks)
        return result
    finally:
        pool.close()


class Client:
    def __init__(self):
        self.robots = {}
        self.rate_limited = set()

    def fetch(self, url, obey=True, read_body=True, known=None, scope=None):
        redirects = []
        seen = set()
        for _ in range(6):
            try:
                url = normalize(url)
                if url in seen:
                    return Fetch(url, redirects=redirects, error="Redirect loop.")
                if scope and not same_site(scope, url):
                    return Fetch(url, redirects=redirects, error="Redirect leaves crawl scope.")
                if urlsplit(url).hostname in self.rate_limited:
                    return Fetch(url, redirects=redirects, error="Site already returned HTTP 429 during this audit.")
                seen.add(url)
                delay = 0.75
                if obey:
                    rules, _ = self.policy(url)
                    if not rules.can_fetch(url, AGENT):
                        return Fetch(url, redirects=redirects, error="Blocked by robots.txt policy.")
                    delay = max(delay, rules.crawl_delay(AGENT) or 0)
                    rate = rules.request_rate(AGENT)
                    if rate and rate.requests:
                        delay = max(delay, rate.seconds / rate.requests)
                    if delay > 10:
                        return Fetch(url, redirects=redirects, error="Site requests a longer crawl delay.")
                if known and url in known:
                    return Fetch(url, 200, redirects=redirects)
                result = request(url, delay, read_body)
                if result.status == 429:
                    self.rate_limited.add(urlsplit(url).hostname)
            except ValueError as exc:
                return Fetch(url, redirects=redirects, error=str(exc))
            except (urllib3.exceptions.HTTPError, OSError):
                return Fetch(url, redirects=redirects, error="Connection failed or timed out.")
            result.redirects = redirects.copy()
            location = result.headers.get("location")
            if result.status not in {301, 302, 303, 307, 308} or not location:
                return result
            redirects.append(url)
            url = urljoin(url, location)
        return Fetch(url, redirects=redirects, error="Too many redirects.")

    def policy(self, url):
        base = origin(url)
        if base not in self.robots:
            result = self.fetch(base + "robots.txt", obey=False)
            if result.status == 200 and not result.error and not result.body.lstrip().startswith(b"<"):
                rules = Protego.parse(result.body.decode("utf-8-sig", errors="replace"))
                status = "Available"
            elif result.status in {404, 410}:
                rules = Protego.parse("")
                status = f"Missing (HTTP {result.status})"
            else:
                rules = Protego.parse("User-agent: *\nDisallow: /")
                status = "Unverified, crawl skipped"
            self.robots[base] = rules, status
        return self.robots[base]


@dataclass
class Page:
    url: str
    depth: int
    title: str
    meta: dict
    headings: list
    text: str
    images: list
    links: list
    canonical: list
    jsonld: list
    structured: bool
    headers: dict
    redirects: list
    answers: list
    dates: list


def extract(result, depth=0):
    soup = BeautifulSoup(result.body, "html.parser")
    meta = {}
    for tag in soup.find_all("meta"):
        key = tag.get("name") or tag.get("property") or tag.get("itemprop")
        if key:
            key = key.lower()
            value = tag.get("content", "").strip()
            meta[key] = (meta[key] + ", " + value) if key in meta else value
    base = urljoin(result.url, soup.base.get("href", "")) if soup.base else result.url

    def resolve(href):
        try:
            return normalize(urljoin(base, href))
        except ValueError:
            return ""

    canonical = [resolve(tag.get("href", "")) if tag.get("href") else ""
                 for tag in soup.find_all("link", rel="canonical")]
    jsonld = []
    for tag in soup.find_all("script", type="application/ld+json"):
        try:
            value = json.loads(tag.string or "")
            if isinstance(value, (list, dict)) and value:
                jsonld.append(value)
        except (ValueError, RecursionError):
            pass
    structured = bool(jsonld or soup.find(attrs={"itemscope": True}) or soup.find(attrs={"typeof": True}))
    title = soup.title.get_text(" ", strip=True) if soup.title else ""
    for tag in soup.select("script, style, noscript, template, [hidden], [aria-hidden=true]"):
        tag.decompose()
    content = soup.find("main") or soup.find("article") or soup.body or soup
    headings = [(int(tag.name[1]), tag.get_text(" ", strip=True))
                for tag in content.find_all(["h1", "h2", "h3", "h4", "h5", "h6"])]
    links = [(url, tag.get_text(" ", strip=True) or tag.get("aria-label", "")
              or (tag.img.get("alt", "") if tag.img else ""))
             for tag in soup.find_all("a", href=True)
             if not tag["href"].startswith("#") and (url := resolve(tag["href"]))]
    answers = [(tag.get_text(" ", strip=True), following.get_text(" ", strip=True))
               for tag in content.find_all(["h2", "h3", "h4"])
               if tag.get_text(strip=True).endswith("?")
               and (following := tag.find_next_sibling()) and following.name == "p"]
    return Page(result.url, depth, title, meta, headings, content.get_text(" ", strip=True),
                [(tag.get("src", ""), tag.get("alt")) for tag in soup.find_all("img")],
                links, canonical, jsonld, structured, result.headers, result.redirects, answers,
                [tag["datetime"] for tag in content.find_all("time", datetime=True)])


@dataclass
class Crawl:
    seed: str
    pages: list
    attempts: list
    client: Client
    max_pages: int
    max_depth: int


def crawl(seed, max_pages=20, max_depth=2, progress=None, client=None):
    seed = normalize(seed)
    max_pages = max(1, min(int(max_pages), 40))
    max_depth = max(0, min(int(max_depth), 5))
    client = client or Client()
    pages, attempts, visited = {}, [], set()
    queue = deque([(seed, 0)])
    queued = {seed}
    scope = seed
    while queue and len(attempts) < max_pages:
        url, depth = queue.popleft()
        if url in visited:
            continue
        result = client.fetch(url, known=visited, scope=scope if attempts else None)
        attempts.append(result)
        if progress:
            progress(len(attempts), max_pages, url)
        if (not result.error and result.status == 200 and result.url not in visited
                and "html" in result.headers.get("content-type", "").lower()):
            if depth == 0:
                scope = result.url
            page = extract(result, depth)
            pages[result.url] = page
            if depth < max_depth:
                for link, _ in page.links:
                    if same_site(scope, link) and link not in queued and len(queued) < 2000:
                        queued.add(link)
                        queue.append((link, depth + 1))
        if result.status is not None:
            visited.update([result.url, *result.redirects])
        result.body = b""
    return Crawl(seed, list(pages.values()), attempts, client, max_pages, max_depth)


def sitemap(client, url):
    rules, _ = client.policy(url)
    queue = deque(list(rules.sitemaps) or [origin(url) + "sitemap.xml"])
    visited, locations = set(), set()
    parsed = 0
    while queue and len(visited) < 4:
        try:
            target = normalize(queue.popleft())
        except ValueError:
            continue
        if target in visited or not same_site(url, target):
            continue
        visited.add(target)
        result = client.fetch(target, scope=url)
        if result.status != 200 or result.error:
            continue
        try:
            tree = ElementTree.fromstring(result.body)
        except (ElementTree.ParseError, DefusedXmlException):
            continue
        kind = tree.tag.rsplit("}", 1)[-1]
        if kind not in {"urlset", "sitemapindex"}:
            continue
        parsed += 1
        for entry in tree:
            for child in entry:
                if child.tag.rsplit("}", 1)[-1] != "loc" or not child.text:
                    continue
                if kind == "sitemapindex" and len(queue) < 20:
                    queue.append(child.text.strip())
                elif kind == "urlset":
                    try:
                        candidate = normalize(child.text)
                        if same_site(url, candidate):
                            locations.add(candidate)
                    except ValueError:
                        continue
    return parsed, locations
