from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from collections import deque
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal
from urllib.parse import urljoin, urlsplit, urlunsplit

import requests
import yaml
from bs4 import BeautifulSoup

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)
SourceType = Literal["html", "pdf"]
DEFAULT_USER_AGENT = "hr-policy-rag/1.0 (+https://localhost)"
BLOCKED_SUFFIXES = (
    ".pdf",
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".svg",
    ".webp",
    ".zip",
    ".doc",
    ".docx",
    ".ppt",
    ".pptx",
)


@dataclass(slots=True)
class SourceConfig:
    company: str
    type: SourceType
    url: str
    notes: str | None = None


@dataclass(slots=True)
class FetchedSource:
    source: SourceConfig
    fetched_at: str
    local_path: Path
    content_type: str | None
    resolved_url: str


@dataclass(slots=True)
class HtmlPage:
    resolved_url: str
    html_text: str
    content_type: str | None
    discovered_links: list[str]
    fetched_via: str


class BrowserRenderer:
    def __init__(self, timeout_ms: int) -> None:
        self.timeout_ms = timeout_ms
        self._playwright = None
        self._browser = None

    def render(self, url: str) -> HtmlPage | None:
        try:
            from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
            from playwright.sync_api import sync_playwright
        except ImportError:
            logger.warning("playwright_not_installed")
            return None

        try:
            if self._playwright is None:
                self._playwright = sync_playwright().start()
                self._browser = self._playwright.chromium.launch(headless=True)

            assert self._browser is not None
            page = self._browser.new_page()
            try:
                page.goto(url, wait_until="networkidle", timeout=self.timeout_ms)
                html_text = page.content()
                final_url = _canonicalize_url(page.url)
                links = _extract_dom_links(page.eval_on_selector_all("a[href]", "els => els.map(el => el.href)"), final_url)
                return HtmlPage(
                    resolved_url=final_url,
                    html_text=html_text,
                    content_type="text/html; rendered",
                    discovered_links=links,
                    fetched_via="browser",
                )
            finally:
                page.close()
        except PlaywrightTimeoutError:
            logger.warning("playwright_render_timeout", extra={"url": url, "timeout_ms": self.timeout_ms})
            return None
        except Exception:
            logger.exception("playwright_render_failed", extra={"url": url})
            return None

    def close(self) -> None:
        if self._browser is not None:
            self._browser.close()
            self._browser = None
        if self._playwright is not None:
            self._playwright.stop()
            self._playwright = None


def load_sources_config(path: Path | None = None) -> list[SourceConfig]:
    settings = get_settings()
    yaml_path = path or settings.sources_yaml
    data = yaml.safe_load(yaml_path.read_text(encoding="utf-8")) or {}
    return [SourceConfig(**item) for item in data.get("sources", [])]


def _safe_slug(value: str) -> str:
    return "".join(ch.lower() if ch.isalnum() else "-" for ch in value).strip("-")


def _guess_extension(source_type: SourceType, content_type: str | None) -> str:
    if source_type == "pdf":
        return ".pdf"
    if content_type and "html" in content_type.lower():
        return ".html"
    return ".txt"


def _canonicalize_url(url: str) -> str:
    parsed = urlsplit(url)
    path = parsed.path or "/"
    normalized_path = path if path == "/" else path.rstrip("/")
    return urlunsplit((parsed.scheme, parsed.netloc, normalized_path, "", ""))


def _scope_prefix(seed_url: str) -> str:
    seed_path = (urlsplit(seed_url).path or "/").rstrip("/")
    if not seed_path:
        return "/"
    return seed_path + "/"


def _is_allowed_html_link(candidate_url: str, seed_url: str) -> bool:
    candidate = urlsplit(candidate_url)
    seed = urlsplit(seed_url)

    if candidate.scheme not in {"http", "https"}:
        return False
    if candidate.netloc.lower() != seed.netloc.lower():
        return False

    candidate_path = (candidate.path or "/").rstrip("/") or "/"
    if candidate_path.lower().endswith(BLOCKED_SUFFIXES):
        return False

    seed_path = (seed.path or "/").rstrip("/") or "/"
    if seed_path == "/":
        return True
    scope_prefix = _scope_prefix(seed_url)
    return candidate_path == seed_path or candidate_path.startswith(scope_prefix)


def _extract_html_links(html_text: str, base_url: str) -> list[str]:
    soup = BeautifulSoup(html_text, "lxml")
    hrefs = [(anchor.get("href") or "").strip() for anchor in soup.select("a[href]")]
    return _extract_dom_links(hrefs, base_url)


def _extract_dom_links(hrefs: list[str], base_url: str) -> list[str]:
    discovered: list[str] = []
    seen: set[str] = set()
    for href in hrefs:
        if not href:
            continue
        absolute = _canonicalize_url(urljoin(base_url, href))
        if absolute in seen:
            continue
        seen.add(absolute)
        discovered.append(absolute)
    return discovered


def _write_raw_html(output_dir: Path, company: str, url: str, content: bytes) -> Path:
    slug = _safe_slug(company)
    url_path = (urlsplit(url).path or "/").strip("/")
    path_slug = _safe_slug(url_path) or "index"
    local_path = output_dir / f"{slug}-{path_slug}.html"
    suffix = 1
    while local_path.exists():
        existing_meta = local_path.with_suffix(local_path.suffix + ".meta.json")
        if existing_meta.exists():
            try:
                meta = json.loads(existing_meta.read_text(encoding="utf-8"))
                if meta.get("resolved_url") == url:
                    break
            except Exception:
                pass
        local_path = output_dir / f"{slug}-{path_slug}-{suffix}.html"
        suffix += 1
    local_path.write_bytes(content)
    return local_path


def _session() -> requests.Session:
    session = requests.Session()
    session.headers.update({"User-Agent": DEFAULT_USER_AGENT})
    return session


def _request_page(session: requests.Session, url: str) -> requests.Response:
    settings = get_settings()
    response = session.get(url, timeout=settings.request_timeout_seconds)
    response.raise_for_status()
    return response


def _extract_visible_text_length(html_text: str) -> int:
    soup = BeautifulSoup(html_text, "lxml")
    for tag in soup(["script", "style", "noscript", "svg"]):
        tag.decompose()
    return len(" ".join(soup.stripped_strings))


def _looks_like_shell_page(html_text: str, discovered_links: list[str]) -> bool:
    soup = BeautifulSoup(html_text, "lxml")
    html_tag = soup.find("html")
    title = (soup.title.string or "").strip().lower() if soup.title and soup.title.string else ""
    attrs = html_tag.attrs if html_tag else {}
    has_notion_marker = any(str(key).startswith("data-notion") for key in attrs)
    visible_text_length = _extract_visible_text_length(html_text)
    return has_notion_marker or title == "notion" or (len(discovered_links) == 0 and visible_text_length < 1200)


def _fetch_static_html(session: requests.Session, url: str) -> HtmlPage | None:
    response = _request_page(session, url)
    content_type = response.headers.get("content-type")
    if content_type and "html" not in content_type.lower():
        return None
    resolved_url = _canonicalize_url(response.url)
    html_text = response.text
    return HtmlPage(
        resolved_url=resolved_url,
        html_text=html_text,
        content_type=content_type,
        discovered_links=_extract_html_links(html_text, resolved_url),
        fetched_via="requests",
    )


def _fetch_robots_sitemaps(session: requests.Session, seed_url: str) -> list[str]:
    parsed = urlsplit(seed_url)
    robots_url = urlunsplit((parsed.scheme, parsed.netloc, "/robots.txt", "", ""))
    try:
        response = _request_page(session, robots_url)
    except Exception:
        return []

    sitemap_urls: list[str] = []
    for raw_line in response.text.splitlines():
        line = raw_line.strip()
        if line.lower().startswith("sitemap:"):
            sitemap_urls.append(line.split(":", 1)[1].strip())
    return sitemap_urls


def _parse_sitemap_urls(xml_text: str) -> tuple[list[str], list[str]]:
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return [], []

    namespace = ""
    if root.tag.startswith("{"):
        namespace = root.tag.split("}", 1)[0] + "}"

    page_urls: list[str] = []
    sitemap_urls: list[str] = []
    if root.tag == f"{namespace}urlset":
        for entry in root.findall(f"{namespace}url"):
            loc = entry.findtext(f"{namespace}loc")
            if loc:
                page_urls.append(loc.strip())
    elif root.tag == f"{namespace}sitemapindex":
        for entry in root.findall(f"{namespace}sitemap"):
            loc = entry.findtext(f"{namespace}loc")
            if loc:
                sitemap_urls.append(loc.strip())
    return page_urls, sitemap_urls


def _discover_sitemap_links(session: requests.Session, seed_url: str, max_pages: int) -> list[str]:
    parsed = urlsplit(seed_url)
    default_sitemap = urlunsplit((parsed.scheme, parsed.netloc, "/sitemap.xml", "", ""))
    pending = deque([default_sitemap, *_fetch_robots_sitemaps(session, seed_url)])
    seen_sitemaps: set[str] = set()
    discovered: list[str] = []
    seen_urls: set[str] = set()

    while pending and len(discovered) < max_pages:
        sitemap_url = pending.popleft()
        if sitemap_url in seen_sitemaps:
            continue
        seen_sitemaps.add(sitemap_url)

        try:
            response = _request_page(session, sitemap_url)
        except Exception:
            continue

        page_urls, nested_sitemaps = _parse_sitemap_urls(response.text)
        for nested in nested_sitemaps:
            if nested not in seen_sitemaps:
                pending.append(nested)
        for page_url in page_urls:
            canonical = _canonicalize_url(page_url)
            if canonical in seen_urls:
                continue
            if not _is_allowed_html_link(canonical, seed_url):
                continue
            seen_urls.add(canonical)
            discovered.append(canonical)
            if len(discovered) >= max_pages:
                break
    return discovered


def _write_source_metadata(
    local_path: Path,
    source: SourceConfig,
    fetched_at: str,
    content_type: str | None,
    resolved_url: str,
    fetched_via: str,
) -> None:
    local_path.with_suffix(local_path.suffix + ".meta.json").write_text(
        json.dumps(
            {
                "company": source.company,
                "url": source.url,
                "resolved_url": resolved_url,
                "type": source.type,
                "fetched_at": fetched_at,
                "content_type": content_type,
                "fetched_via": fetched_via,
            },
            indent=2,
        ),
        encoding="utf-8",
    )


def fetch_source(source: SourceConfig, output_dir: Path | None = None) -> FetchedSource:
    settings = get_settings()
    target_dir = output_dir or settings.raw_data_path
    target_dir.mkdir(parents=True, exist_ok=True)

    with _session() as session:
        response = _request_page(session, source.url)
    fetched_at = datetime.now(timezone.utc).isoformat()

    local_path = target_dir / f"{_safe_slug(source.company)}{_guess_extension(source.type, response.headers.get('content-type'))}"
    local_path.write_bytes(response.content)
    _write_source_metadata(
        local_path=local_path,
        source=source,
        fetched_at=fetched_at,
        content_type=response.headers.get("content-type"),
        resolved_url=_canonicalize_url(response.url),
        fetched_via="requests",
    )

    logger.info(
        "source_fetched",
        extra={
            "company": source.company,
            "source_type": source.type,
            "url": source.url,
            "bytes": len(response.content),
            "path": str(local_path),
        },
    )
    return FetchedSource(
        source=source,
        fetched_at=fetched_at,
        local_path=local_path,
        content_type=response.headers.get("content-type"),
        resolved_url=_canonicalize_url(response.url),
    )


def fetch_html_source(source: SourceConfig, output_dir: Path | None = None) -> list[FetchedSource]:
    settings = get_settings()
    target_dir = output_dir or settings.raw_data_path
    target_dir.mkdir(parents=True, exist_ok=True)

    max_pages = max(1, settings.html_crawl_max_pages)
    queue: deque[str] = deque([_canonicalize_url(source.url)])
    seen: set[str] = set()
    fetched_sources: list[FetchedSource] = []
    browser = BrowserRenderer(timeout_ms=settings.html_render_timeout_seconds * 1000)

    try:
        with _session() as session:
            if settings.html_use_sitemaps:
                for sitemap_url in _discover_sitemap_links(session, source.url, max_pages):
                    if sitemap_url not in seen:
                        queue.append(sitemap_url)

            while queue and len(fetched_sources) < max_pages:
                candidate_url = queue.popleft()
                if candidate_url in seen:
                    continue
                seen.add(candidate_url)

                try:
                    page = _fetch_static_html(session, candidate_url)
                except Exception:
                    logger.exception("html_fetch_failed", extra={"url": candidate_url})
                    continue

                if page is None:
                    continue

                should_render = settings.html_crawl_render_mode == "always" or (
                    settings.html_crawl_render_mode == "auto"
                    and _looks_like_shell_page(page.html_text, page.discovered_links)
                )
                if should_render:
                    rendered_page = browser.render(candidate_url)
                    if rendered_page is not None:
                        page = rendered_page

                seen.add(page.resolved_url)
                fetched_at = datetime.now(timezone.utc).isoformat()
                local_path = _write_raw_html(target_dir, source.company, page.resolved_url, page.html_text.encode("utf-8"))
                _write_source_metadata(
                    local_path=local_path,
                    source=source,
                    fetched_at=fetched_at,
                    content_type=page.content_type,
                    resolved_url=page.resolved_url,
                    fetched_via=page.fetched_via,
                )

                fetched_sources.append(
                    FetchedSource(
                        source=source,
                        fetched_at=fetched_at,
                        local_path=local_path,
                        content_type=page.content_type,
                        resolved_url=page.resolved_url,
                    )
                )

                for discovered in page.discovered_links:
                    if discovered in seen:
                        continue
                    if not _is_allowed_html_link(discovered, source.url):
                        continue
                    queue.append(discovered)
    finally:
        browser.close()

    logger.info(
        "html_source_crawled",
        extra={
            "company": source.company,
            "seed_url": source.url,
            "fetched_pages": len(fetched_sources),
            "max_pages": max_pages,
            "render_mode": settings.html_crawl_render_mode,
            "used_sitemaps": settings.html_use_sitemaps,
        },
    )
    return fetched_sources


def fetch_all_sources(sources: list[SourceConfig] | None = None) -> list[FetchedSource]:
    configs = sources or load_sources_config()
    fetched: list[FetchedSource] = []
    for cfg in configs:
        if cfg.type == "html":
            fetched.extend(fetch_html_source(cfg))
        else:
            fetched.append(fetch_source(cfg))
    logger.info("all_sources_fetched", extra={"count": len(fetched)})
    return fetched
