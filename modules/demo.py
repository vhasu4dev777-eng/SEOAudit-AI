"""Offline demonstration using local, explicitly synthetic HTML fixtures."""
from urllib.parse import urlsplit

from protego import Protego

from modules.audit import assess
from modules.crawler import Client, Fetch, crawl
from utils.config import ROOT

SEED = "https://garden.example/"
FIXTURES = {"/": "index.html", "/basil": "basil.html", "/containers": "containers.html"}


class DemoClient(Client):
    def policy(self, url):
        parser = Protego.parse(f"User-agent: *\nAllow: /\nSitemap: {SEED}sitemap.xml")
        return parser, "Available"

    def fetch(self, url, obey=True, read_body=True, known=None, scope=None):
        path = urlsplit(url).path
        if path == "/sitemap.xml":
            body = ("<urlset>" + "".join(f"<url><loc>{SEED.rstrip('/')}{path}</loc></url>"
                                        for path in FIXTURES) + "</urlset>").encode()
            return Fetch(url, 200, {"content-type": "application/xml"}, body)
        if path not in FIXTURES:
            return Fetch(url, 404)
        body = (ROOT / "sample_data" / "garden" / FIXTURES[path]).read_bytes() if read_body else b""
        return Fetch(url, 200, {"content-type": "text/html"}, body)


def demo_audit():
    return assess(crawl(SEED, client=DemoClient()), "balcony herb garden")
