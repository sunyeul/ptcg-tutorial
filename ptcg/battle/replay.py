from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

from pydantic import BaseModel, ConfigDict

from ptcg.config import settings
from ptcg.io import dump_json, load_json


class MatchReplay(BaseModel):
    model_config = ConfigDict(frozen=True)

    match_id: str
    player_a: str
    player_b: str
    dir: Path

    @property
    def match_path(self) -> Path:
        return self.dir / "match.json"

    @property
    def episode_path(self) -> Path:
        return self.dir / "episode.json"

    @property
    def result_path(self) -> Path:
        return self.dir / "result.html"


def match_slug(player_a: str, player_b: str) -> str:
    return f"{player_a}-vs-{player_b}"


def create_match_replay(player_a: str, player_b: str) -> MatchReplay:
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    match_id = f"{stamp}_{match_slug(player_a, player_b)}"
    match_dir = settings.output_dir / match_id
    match_dir.mkdir(parents=True, exist_ok=False)

    replay = MatchReplay(
        match_id=match_id, player_a=player_a, player_b=player_b, dir=match_dir
    )
    dump_json(
        replay.match_path,
        {
            "match_id": match_id,
            "player_a": player_a,
            "player_b": player_b,
            "created_at": datetime.now(UTC).isoformat(),
        },
        indent=True,
    )
    return replay


def _read_player_pair(data: dict) -> tuple[str, str] | None:
    player_a = data.get("player_a", data.get("entry_a", data.get("p0")))
    player_b = data.get("player_b", data.get("entry_b", data.get("p1")))
    if player_a is None or player_b is None:
        return None
    return str(player_a), str(player_b)


def list_match_replays() -> list[MatchReplay]:
    output_dir = settings.output_dir
    if not output_dir.is_dir():
        return []

    replays: list[MatchReplay] = []
    for match_dir in sorted(output_dir.iterdir(), reverse=True):
        if not match_dir.is_dir():
            continue

        match_path = match_dir / "match.json"
        if not match_path.is_file():
            continue

        data = load_json(match_path)
        players = _read_player_pair(data)
        if players is None:
            continue

        player_a, player_b = players
        replays.append(
            MatchReplay(
                match_id=data["match_id"],
                player_a=player_a,
                player_b=player_b,
                dir=match_dir,
            )
        )

    return replays
