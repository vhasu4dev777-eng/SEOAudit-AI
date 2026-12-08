"""Validate public HTTP destinations before any connection."""
import ipaddress
import re
import socket
from urllib.parse import quote, urlsplit, urlunsplit


def normalize(value):
    value = value.strip()
    if not value or len(value) > 2048 or re.search(r"[\x00-\x20\x7f\\]", value):
        raise ValueError("Enter a valid website URL.")
    if "://" not in value:
        value = "https://" + value
    try:
        parts = urlsplit(value)
        host = (parts.hostname or "").rstrip(".").encode("idna").decode().lower()
        port = parts.port
    except (UnicodeError, ValueError):
        raise ValueError("Enter a valid website URL.") from None
    if (parts.scheme not in {"http", "https"} or not host or parts.username is not None
            or port not in {None, 80 if parts.scheme == "http" else 443}
            or host == "localhost" or host.endswith((".localhost", ".local", ".internal"))
            or not re.fullmatch(r"[a-z0-9.:-]+", host)):
        raise ValueError("Use a public HTTP or HTTPS URL on its standard port.")
    if ":" not in host and "." not in host:
        raise ValueError("Enter a public domain or IP address.")
    return urlunsplit((parts.scheme, f"[{host}]" if ":" in host else host,
                       quote(parts.path or "/", safe="/%:@!$&'()*+,;=-._~"),
                       quote(parts.query, safe="/%:?@!$&'()*+,;=-._~"), ""))


def public_ips(url):
    parts = urlsplit(normalize(url))
    try:
        addresses = dict.fromkeys(row[4][0] for row in socket.getaddrinfo(
            parts.hostname, 443 if parts.scheme == "https" else 80, type=socket.SOCK_STREAM))
    except OSError:
        raise ValueError("The hostname could not be resolved.") from None
    for address in addresses:
        ip = ipaddress.ip_address(address)
        if (not ip.is_global or ip.is_multicast or ip.is_reserved
                or getattr(ip, "ipv4_mapped", None) or getattr(ip, "scope_id", None)):
            raise ValueError("The URL resolves to a restricted network address.")
    if not addresses:
        raise ValueError("The hostname could not be resolved.")
    return list(addresses)


def same_site(a, b):
    return urlsplit(a).hostname == urlsplit(b).hostname


def origin(url):
    parts = urlsplit(url)
    return f"{parts.scheme}://{parts.netloc}/"
