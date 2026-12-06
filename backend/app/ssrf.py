from __future__ import annotations

import ipaddress
import socket
from urllib.parse import urlparse


class SsrfError(ValueError):
    pass


_BLOCKED_HOSTS = {
    "localhost",
    "localhost.localdomain",
    "metadata.google.internal",
    "metadata.google",
}


def _bad_ip(value: str) -> bool:
    try:
        addr = ipaddress.ip_address(value)
    except ValueError:
        return True
    return not addr.is_global


def public_ips(host: str) -> list[str]:
    cleaned = (host or "").strip().lower().rstrip(".")
    if not cleaned or cleaned in _BLOCKED_HOSTS or cleaned.endswith(".local") or cleaned.endswith(".internal"):
        raise SsrfError("That address is not allowed.")
    if cleaned.isdigit() or cleaned.startswith("0x") or cleaned.startswith("0"):
        raise SsrfError("That address is not allowed.")
    try:
        ipaddress.ip_address(cleaned)
        ips = [cleaned]
    except ValueError:
        try:
            records = socket.getaddrinfo(cleaned, None)
        except socket.gaierror as error:
            raise SsrfError("Could not resolve that host.") from error
        ips = list({item[4][0] for item in records})
    if not ips or any(_bad_ip(ip) for ip in ips):
        raise SsrfError("That address is not allowed.")
    return ips


def check_url(url: str) -> str:
    parsed = urlparse(url.strip())
    if parsed.scheme not in {"http", "https"}:
        raise SsrfError("Only http and https URLs are allowed.")
    if parsed.username or parsed.password:
        raise SsrfError("That address is not allowed.")
    host = parsed.hostname
    if host is None:
        raise SsrfError("That address is not allowed.")
    public_ips(host)
    return url.strip()
