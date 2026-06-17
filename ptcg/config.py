from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="PTCG_", env_nested_delimiter="__")

    project_root: Path = Field(
        default_factory=lambda: Path(__file__).resolve().parents[1]
    )
    default_player: str = "random"

    @property
    def data_dir(self) -> Path:
        return self.project_root / "data"

    @property
    def output_dir(self) -> Path:
        return self.project_root / "output"

    @property
    def players_dir(self) -> Path:
        return self.project_root / "players"

    @property
    def card_images_dir(self) -> Path:
        return self.data_dir / "card_images"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

# Backward-compatible aliases for transitional imports.
PROJECT_ROOT = settings.project_root
DATA_DIR = settings.data_dir
OUTPUT_DIR = settings.output_dir
PLAYERS_DIR = settings.players_dir
DEFAULT_PLAYER = settings.default_player
CARD_IMAGES_DIR = settings.card_images_dir
