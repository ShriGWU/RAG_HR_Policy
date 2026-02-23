from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

import requests
import yaml

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)
SourceType = Literal["html", "pdf"]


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


def fetch_source(source: SourceConfig, output_dir: Path | None = None) -> FetchedSource:
    settings = get_settings()
    target_dir = output_dir or settings.raw_data_path
    target_dir.mkdir(parents=True, exist_ok=True)

    response = requests.get(source.url, timeout=settings.request_timeout_seconds)
    response.raise_for_status()
    fetched_at = datetime.now(timezone.utc).isoformat()

    local_path = target_dir / f"{_safe_slug(source.company)}{_guess_extension(source.type, response.headers.get('content-type'))}"
    local_path.write_bytes(response.content)
    local_path.with_suffix(local_path.suffix + ".meta.json").write_text(
        json.dumps(
            {
                "company": source.company,
                "url": source.url,
                "type": source.type,
                "fetched_at": fetched_at,
                "content_type": response.headers.get("content-type"),
            },
            indent=2,
        ),
        encoding="utf-8",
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
    )


def fetch_all_sources(sources: list[SourceConfig] | None = None) -> list[FetchedSource]:
    configs = sources or load_sources_config()
    fetched = [fetch_source(cfg) for cfg in configs]
    logger.info("all_sources_fetched", extra={"count": len(fetched)})
    return fetched

