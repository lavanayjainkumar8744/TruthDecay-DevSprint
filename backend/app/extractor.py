from __future__ import annotations

import ipaddress
import re
import socket
from urllib.parse import urlparse

import httpx

from .models import AnalyzeRequest, InputType, SourceInput

_URL_RE = re.compile(r"https?://[^\s\)\]>\"']+")
_MD_LINK_RE = re.compile(r"\[([^\]]+)\]\((https?://[^\)]+)\)")
_CLI_FLAG_RE = re.compile(r"--[a-zA-Z0-9][a-zA-Z0-9\-_]{1,48}")
_RFC_RE = re.compile(r"\bRFC\s*(\d{3,5})\b", re.IGNORECASE)

_PRIMARY_DOMAINS = (
    "rfc-editor.org",
    "datatracker.ietf.org",
    "docs.python.org",
    "fastapi.tiangolo.com",
    "peps.python.org",
    "w3.org",
    "developer.mozilla.org",
)


def is_safe_public_url(url: str) -> bool:
    """Reject non-HTTP(S) schemes and private/loopback/link-local/reserved IPs (SSRF guard)."""
    try:
        parsed = urlparse(url)
    except ValueError:
        return False

    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return False

    hostname = parsed.hostname.lower()
    if hostname in ("localhost", "127.0.0.1", "::1", "0.0.0.0"):
        return False

    try:
        addr_infos = socket.getaddrinfo(hostname, None)
    except socket.gaierror:
        return False

    for info in addr_infos:
        ip_str = info[4][0]
        try:
            ip_obj = ipaddress.ip_address(ip_str)
        except ValueError:
            return False
        if (
            ip_obj.is_private
            or ip_obj.is_loopback
            or ip_obj.is_link_local
            or ip_obj.is_multicast
            or ip_obj.is_reserved
            or ip_obj.is_unspecified
        ):
            return False

    return True


_HREF_RE = re.compile(r'href=["\'](https?://[^"\']+)["\']', re.IGNORECASE)


def fetch_url_text(url: str, timeout: float = 8.0) -> tuple[str, str, list[str]]:
    """Fetch a public URL safely and return (title, cleaned_text, outbound_urls)."""
    if not is_safe_public_url(url):
        raise ValueError(f"Blocked unsafe or private URL: {url}")

    headers = {"User-Agent": "TruthDecay-Bot/0.1 (+https://github.com/lavanayjainkumar8744)"}
    with httpx.Client(timeout=timeout, follow_redirects=False, headers=headers) as client:
        resp = client.get(url)
        resp.raise_for_status()
        raw = resp.text[:40000]

    title_match = re.search(r"<title[^>]*>(.*?)</title>", raw, re.IGNORECASE | re.DOTALL)
    title = re.sub(r"\s+", " ", title_match.group(1)).strip() if title_match else urlparse(url).netloc
    outbound = list(dict.fromkeys(_HREF_RE.findall(raw)))[:50]

    cleaned = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", raw, flags=re.IGNORECASE | re.DOTALL)
    cleaned = re.sub(r"<[^>]+>", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return title, cleaned[:6000], outbound


def infer_domain_type(url: str | None) -> str:
    if not url:
        return "unknown"
    low = url.lower()
    if any(dom in low for dom in _PRIMARY_DOMAINS):
        return "primary_spec" if ("rfc" in low or "ietf" in low or "w3.org" in low) else "official_docs"
    if "github.com" in low and ("/commit/" in low or "/releases/" in low):
        return "git_commit"
    if any(k in low for k in ("medium.com", "dev.to", "hashnode", "blog", "substack")):
        return "blog"
    if "wiki" in low:
        return "wiki"
    return "unknown"


def extract_atomic_claims(text: str) -> list[dict[str, str | None]]:
    """Extract up to 3 atomic, verifiable claims from raw text or Markdown."""
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", text) if len(s.strip()) >= 12]
    if not sentences:
        sentences = [text.strip()]

    claims: list[dict[str, str | None]] = []
    seen: set[str] = set()

    for sent in sentences:
        clean = re.sub(r"^[\-\*\#\>\s]+", "", sent).strip()
        if not clean or clean.lower() in seen:
            continue
        seen.add(clean.lower())

        flag_match = _CLI_FLAG_RE.search(clean)
        rfc_match = _RFC_RE.search(clean)
        low = clean.lower()

        if flag_match or any(k in low for k in ("uvicorn", "fastapi", "pytest", "pip", "cli", "flag")):
            claim_type = "technical_cli"
            symbol = flag_match.group(0) if flag_match else None
        elif any(k in low for k in ("python", "httpstatus", "ast.", "json.", "import ", "==")):
            claim_type = "python_code"
            symbol = None
        elif rfc_match:
            claim_type = "rfc_spec"
            symbol = f"RFC {rfc_match.group(1)}"
        else:
            claim_type = "general"
            symbol = None

        claims.append({"text": clean[:400], "claim_type": claim_type, "target_symbol": symbol})
        if len(claims) >= 3:
            break

    return claims


def extract_sources_and_claims(req: AnalyzeRequest) -> tuple[str, list[dict[str, str | None]], list[SourceInput]]:
    """Normalize input (URL / multi-URLs / Markdown / text) into (working_text, atomic_claims, sources)."""
    working_text = req.content.strip()
    sources = list(req.sources)

    if req.input_type == InputType.URL:
        title, fetched, outbound = fetch_url_text(working_text)
        if not sources:
            sources.append(
                SourceInput(
                    id="src_fetched",
                    url=working_text,
                    title=title,
                    excerpt=fetched[:500],
                    domain_type=infer_domain_type(working_text),  # type: ignore[arg-type]
                    cites=outbound,
                    fetch_status="low_text" if len(fetched) < 40 else "ok",
                )
            )
        working_text = fetched or working_text

    # Multi-URL batch extraction (PDF 1.2 / 10.3: per-source status, partial failure does not crash)
    if req.urls and not sources:
        clean_urls = list(dict.fromkeys(u.strip() for u in req.urls if u.strip()))[:10]
        url_to_id = {u.rstrip("/"): f"src_{idx}" for idx, u in enumerate(clean_urls, start=1)}
        outbound_map: dict[str, list[str]] = {}

        for idx, u in enumerate(clean_urls, start=1):
            sid = f"src_{idx}"
            try:
                title, fetched, outbound = fetch_url_text(u)
                status = "low_text" if len(fetched) < 40 else "ok"
                outbound_map[sid] = outbound
                sources.append(
                    SourceInput(
                        id=sid,
                        url=u,
                        title=title[:80] or urlparse(u).netloc,
                        excerpt=fetched[:500] or "Page returned minimal readable text.",
                        domain_type=infer_domain_type(u),  # type: ignore[arg-type]
                        fetch_status=status,
                    )
                )
            except ValueError as exc:
                sources.append(
                    SourceInput(
                        id=sid,
                        url=u,
                        title=urlparse(u).netloc or u[:40],
                        excerpt="Blocked by SSRF / URL safety policy.",
                        domain_type="unknown",
                        fetch_status="blocked_ssrf",
                        error_detail=str(exc),
                    )
                )
            except httpx.TimeoutException:
                sources.append(
                    SourceInput(
                        id=sid,
                        url=u,
                        title=urlparse(u).netloc or u[:40],
                        excerpt="Source fetch timed out after 8s.",
                        domain_type=infer_domain_type(u),  # type: ignore[arg-type]
                        fetch_status="timeout",
                        error_detail="Request timed out after 8s.",
                    )
                )
            except Exception as exc:
                sources.append(
                    SourceInput(
                        id=sid,
                        url=u,
                        title=urlparse(u).netloc or u[:40],
                        excerpt="Failed to fetch source URL.",
                        domain_type=infer_domain_type(u),  # type: ignore[arg-type]
                        fetch_status="http_error",
                        error_detail=str(exc)[:180],
                    )
                )

        # Resolve observed outbound links between submitted URLs
        for s in sources:
            if s.id and s.id in outbound_map:
                matched = [
                    url_to_id[link.rstrip("/")]
                    for link in outbound_map[s.id]
                    if link.rstrip("/") in url_to_id and url_to_id[link.rstrip("/")] != s.id
                ]
                s.cites = list(dict.fromkeys(matched))

    if not sources:
        md_links = _MD_LINK_RE.findall(working_text)
        seen_urls: set[str] = set()
        for idx, (label, url) in enumerate(md_links, start=1):
            if url in seen_urls:
                continue
            seen_urls.add(url)
            sources.append(
                SourceInput(
                    id=f"src_{idx}",
                    url=url,
                    title=label.strip()[:80] or f"Source {idx}",
                    excerpt=working_text[:280],
                    domain_type=infer_domain_type(url),  # type: ignore[arg-type]
                )
            )

        if not md_links:
            for idx, url in enumerate(_URL_RE.findall(working_text), start=1):
                if url in seen_urls:
                    continue
                seen_urls.add(url)
                sources.append(
                    SourceInput(
                        id=f"src_{idx}",
                        url=url,
                        title=urlparse(url).netloc or f"Source {idx}",
                        excerpt=working_text[:280],
                        domain_type=infer_domain_type(url),  # type: ignore[arg-type]
                    )
                )

    if not sources:
        sources.append(
            SourceInput(
                id="src_claim",
                url=None,
                title="Submitted Claim (No External Citations)",
                excerpt=working_text[:350],
                domain_type="unknown",
            )
        )

    claims = extract_atomic_claims(working_text)
    return working_text, claims, sources
