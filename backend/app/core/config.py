from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_env: str = "dev"
    log_level: str = "INFO"
    cors_origins_raw: str = "http://localhost:5173,http://127.0.0.1:5173"

    llm_mode: Literal["mock", "openai"] = "mock"
    openai_api_key: str | None = None
    openai_model: str = "gpt-4o-mini"

    embedding_model_name: str = "BAAI/bge-small-en-v1.5"
    top_k: int = 5
    retrieval_score_threshold: float = 0.2
    chunk_size_chars: int = 1200
    chunk_overlap_chars: int = 150
    request_timeout_seconds: int = 30
    html_crawl_max_pages: int = 40
    html_crawl_render_mode: Literal["auto", "never", "always"] = "auto"
    html_render_timeout_seconds: int = 20
    html_use_sitemaps: bool = True

    chroma_dir: str = "app/.chroma"
    chroma_collection: str = "hr_policy_chunks"
    index_meta_dir: str = "app/.index_meta"
    raw_data_dir: str = "app/data/raw"
    processed_data_dir: str = "app/data/processed"
    sources_yaml_path: str = "app/rag/ingest/sources.yaml"

    @property
    def cors_origins(self) -> list[str]:
        return [o.strip() for o in self.cors_origins_raw.split(",") if o.strip()]

    @property
    def backend_root(self) -> Path:
        return Path(__file__).resolve().parents[2]

    @property
    def chroma_path(self) -> Path:
        return self.backend_root / self.chroma_dir

    @property
    def index_meta_path(self) -> Path:
        return self.backend_root / self.index_meta_dir

    @property
    def raw_data_path(self) -> Path:
        return self.backend_root / self.raw_data_dir

    @property
    def processed_data_path(self) -> Path:
        return self.backend_root / self.processed_data_dir

    @property
    def sources_yaml(self) -> Path:
        return self.backend_root / self.sources_yaml_path


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
