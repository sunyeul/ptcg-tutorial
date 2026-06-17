from __future__ import annotations

from pathlib import Path
from typing import Self

from pydantic import RootModel, model_validator


class Deck(RootModel[list[int]]):
    @model_validator(mode="after")
    def exactly_60(self) -> Self:
        if len(self.root) != 60:
            raise ValueError(
                f"Deck must contain exactly 60 cards, got {len(self.root)}"
            )
        return self


def _resolve_deck_path(
    path: Path | str,
    fallbacks: tuple[Path, ...],
) -> Path:
    candidate = Path(path)
    if candidate.is_file():
        return candidate

    for fallback in fallbacks:
        if fallback.is_file():
            return fallback

    raise FileNotFoundError(f"Deck file not found: {candidate}")


def load_deck(
    path: Path | str,
    *,
    fallbacks: tuple[Path, ...] = (),
) -> list[int]:
    resolved = _resolve_deck_path(path, fallbacks)
    with resolved.open() as f:
        deck = [int(line) for line in f.readlines() if line.strip()]

    return Deck(deck).root
