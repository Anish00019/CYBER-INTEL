"""Defensive local suspicious URL analysis.

This analyzer performs heuristic checks only. It never visits, exploits, scans,
or attacks a URL.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from urllib.parse import urlparse
import ipaddress
import re

SUSPICIOUS_KEYWORDS = {
    "login",
    "verify",
    "verification",
    "kyc",
    "secure",
    "account",
    "bank",
    "wallet",
    "refund",
    "bonus",
    "free",
    "gift",
    "urgent",
    "support",
    "update",
    "password",
    "otp",
    "claim",
}

SHORTENER_DOMAINS = {
    "bit.ly",
    "tinyurl.com",
    "t.co",
    "goo.gl",
    "ow.ly",
    "is.gd",
    "cutt.ly",
    "rebrand.ly",
}


@dataclass(frozen=True)
class UrlHeuristicResult:
    """Heuristic URL analysis output."""

    url: str
    risk: str
    score: int
    indicators: list[str]
    analyzer_version: str = "local-heuristic-v1"


class LocalUrlAnalyzer:
    """Defensive URL analyzer based on local heuristics."""

    analyzer_version = "local-heuristic-v1"

    def analyze(self, url: str) -> UrlHeuristicResult:
        """Analyze URL structure without connecting to the remote host."""

        normalized = normalize_url(url)
        parsed = urlparse(normalized)
        host = (parsed.hostname or "").lower()
        path_and_query = f"{parsed.path}?{parsed.query}".lower()

        score = 0
        indicators: list[str] = []

        if parsed.scheme == "http":
            score += 18
            indicators.append("Uses HTTP instead of HTTPS")
        elif parsed.scheme not in {"http", "https"}:
            score += 12
            indicators.append("Unusual or missing URL scheme")

        if len(normalized) > 120:
            score += 15
            indicators.append("Very long URL")
        elif len(normalized) > 75:
            score += 8
            indicators.append("Long URL")

        if _is_ip_address(host):
            score += 20
            indicators.append("IP address used instead of domain name")

        keyword_matches = sorted(keyword for keyword in SUSPICIOUS_KEYWORDS if keyword in host or keyword in path_and_query)
        if keyword_matches:
            score += min(20, 8 + len(keyword_matches) * 3)
            indicators.append(f"Suspicious keyword(s) detected: {', '.join(keyword_matches[:5])}")

        if host.count(".") >= 4:
            score += 10
            indicators.append("Excessive subdomain depth")

        if "@" in normalized:
            score += 15
            indicators.append("URL contains @ character")

        if "%" in normalized or "//" in parsed.path:
            score += 8
            indicators.append("Suspicious encoding or path structure")

        if host.startswith("xn--") or ".xn--" in host:
            score += 15
            indicators.append("Punycode domain may indicate lookalike text")

        if host in SHORTENER_DOMAINS:
            score += 12
            indicators.append("Known URL shortener domain")

        if re.search(r"(?:^|[.-])(?:secure|verify|login|account)[.-].*", host):
            score += 8
            indicators.append("Unusual URL structure with security-themed subdomain")

        if not indicators:
            indicators.append("No high-risk structural URL indicators detected")

        final_score = min(100, score)
        return UrlHeuristicResult(
            url=normalized,
            risk=risk_for_url_score(final_score),
            score=final_score,
            indicators=indicators,
            analyzer_version=self.analyzer_version,
        )


def normalize_url(url: str) -> str:
    """Normalize URL enough for local analysis."""

    value = (url or "").strip().rstrip(".,;:!?)\"'")
    if value.lower().startswith("www."):
        return f"http://{value}"
    return value


def risk_for_url_score(score: int) -> str:
    """Map URL score to risk label."""

    if score <= 25:
        return "LOW"
    if score <= 55:
        return "MEDIUM"
    if score <= 80:
        return "HIGH"
    return "CRITICAL"


def _is_ip_address(host: str) -> bool:
    try:
        ipaddress.ip_address(host)
        return True
    except ValueError:
        return False


@lru_cache(maxsize=1)
def get_url_analyzer() -> LocalUrlAnalyzer:
    """Return singleton URL analyzer."""

    return LocalUrlAnalyzer()
