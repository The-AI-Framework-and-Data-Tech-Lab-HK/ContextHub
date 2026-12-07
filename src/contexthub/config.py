from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parents[2]


def _normalize_postgres_url(url: str) -> str:
    if url.startswith("postgresql+asyncpg://"):
        return "postgresql://" + url.removeprefix("postgresql+asyncpg://")
    if url.startswith("postgres://"):
        return "postgresql://" + url.removeprefix("postgres://")
    return url


class Settings(BaseSettings):
    database_url: str = "postgresql://contexthub:contexthub@localhost:5432/contexthub"
    api_key: str = "changeme"
    openai_base_url: str = "https://api.openai.com/v1"
    chat_model: str = "gpt-4o-mini"
    # DashScope's optional request parameter; leave unset for other providers.
    chat_enable_thinking: bool | None = None
    embedding_model: str = "text-embedding-3-small"
    memory_enabled: bool = False
    memory_config_path: str | None = None
    memory_chat_api_key: str = Field(default="", repr=False, exclude=True)
    memory_embedding_api_key: str = Field(default="", repr=False, exclude=True)
    typesafe_api_key: str = Field(default="", repr=False, exclude=True)
    propagation_enabled: bool = True
    propagation_sweep_interval: int = 30    # Seconds between recovery sweeps.
    propagation_lease_timeout: int = 300    # Seconds before reclaiming processing leases.
    # Propagate marked_stale events across multiple derived_from edges.
    # Disabled by default; enable for stale-propagation experiments.
    propagation_cascade_on_stale: bool = False
    lifecycle_enabled: bool = True
    lifecycle_sweep_interval: int = 3600
    openai_api_key: str = ""
    embedding_dimensions: int = 1536
    rerank_strategy: Literal["keyword", "none", "by_type"] = "keyword"
    search_over_retrieve_factor: int = 3
    search_default_top_k: int = 10
    catalog_type: str = "mock"  # Carrier-specific: catalog connector type
    doc_store_root: str = "./data/docs"
    max_document_size_mb: int = 50
    max_token_per_node: int = 2000

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
    )

    @property
    def asyncpg_database_url(self) -> str:
        return _normalize_postgres_url(self.database_url)

    @property
    def sqlalchemy_database_url(self) -> str:
        url = _normalize_postgres_url(self.database_url)
        if url.startswith("postgresql://"):
            return "postgresql+asyncpg://" + url.removeprefix("postgresql://")
        return url
