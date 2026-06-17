from __future__ import annotations

from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

AREA_NAMES: dict[int, str] = {
    1: "deck",
    2: "hand",
    3: "discard",
    4: "active",
    5: "bench",
    6: "prize",
    7: "stadium",
    8: "energy",
    12: "looking",
}

RESULT_REASONS: dict[int, str] = {
    1: "prize cards taken",
    2: "deck out",
    3: "no active Pokémon",
    4: "card effect",
}


class CardRef(BaseModel):
    model_config = ConfigDict(frozen=True)

    card_id: int
    serial: int | None = None
    name: str | None = None

    def label(self, names: dict[int, str]) -> str:
        name = self.name or names.get(self.card_id)
        if name:
            return name
        return f"card#{self.card_id}"


class BoardSnapshot(BaseModel):
    turn: int
    first_player: int
    players: list[dict[str, Any]] = Field(default_factory=list)


class EpisodeEvent(BaseModel):
    model_config = ConfigDict(frozen=True)

    kind: str
    player_index: int | None = None
    text: str = ""


class EpisodeFrame(BaseModel):
    model_config = ConfigDict(frozen=True)

    index: int
    turn: int
    acting_player: int | None
    select_type: str | None
    select_context: str | None
    events: list[EpisodeEvent]
    board: BoardSnapshot | None = None


class EpisodeSummary(BaseModel):
    episode_path: Path
    player_names: tuple[str, str]
    rewards: list[int | None]
    winner: int | None
    frames: list[EpisodeFrame]
    card_names: dict[int, str]

    @property
    def winner_name(self) -> str | None:
        if self.winner is None:
            return None
        return self.player_names[self.winner]
