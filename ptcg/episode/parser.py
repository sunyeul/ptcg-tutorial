from __future__ import annotations

from pathlib import Path
from typing import Any

from ptcg.episode.format import format_logs
from ptcg.episode.models import BoardSnapshot, EpisodeFrame, EpisodeSummary
from ptcg.io import load_json


def load_episode(path: Path | str) -> dict[str, Any]:
    return load_json(path)


def resolve_player_names(episode_path: Path, data: dict[str, Any]) -> tuple[str, str]:
    match_path = episode_path.parent / "match.json"
    if match_path.is_file():
        match = load_json(match_path)
        player_a = match.get("player_a", match.get("entry_a"))
        player_b = match.get("player_b", match.get("entry_b"))
        if player_a and player_b:
            return str(player_a), str(player_b)
    return "player_0", "player_1"


def parse_episode(
    data: dict[str, Any],
    *,
    episode_path: Path | None = None,
    player_names: tuple[str, str] | None = None,
) -> EpisodeSummary:
    path = episode_path or Path("episode.json")
    names = player_names or resolve_player_names(path, data)
    card_names = _collect_card_names(data)
    frames = _parse_visualize_frames(data, card_names, names)
    rewards_raw = data.get("rewards") or [None, None]
    rewards: list[int | None] = (
        list(rewards_raw) if isinstance(rewards_raw, list) else [None, None]
    )
    winner = _winner_from_rewards(rewards)
    return EpisodeSummary(
        episode_path=path,
        player_names=names,
        rewards=rewards,
        winner=winner,
        frames=frames,
        card_names=card_names,
    )


def _parse_visualize_frames(
    data: dict[str, Any],
    card_names: dict[int, str],
    player_names: tuple[str, str],
) -> list[EpisodeFrame]:
    steps = data.get("steps") or []
    if not steps:
        return []

    visualize = (steps[0][0] or {}).get("visualize") or []
    frames: list[EpisodeFrame] = []
    for index, frame_data in enumerate(visualize):
        current = frame_data.get("current") or {}
        events = format_logs(
            frame_data.get("logs") or [],
            card_names,
            player_names,
        )
        board = None
        if current.get("players"):
            board = BoardSnapshot(
                turn=current.get("turn", 0),
                first_player=current.get("firstPlayer", 0),
                players=current["players"],
            )
        frames.append(
            EpisodeFrame(
                index=index,
                turn=current.get("turn", 0),
                acting_player=current.get("yourIndex"),
                select_type=(frame_data.get("select") or {}).get("type"),
                select_context=(frame_data.get("select") or {}).get("context"),
                events=events,
                board=board,
            )
        )
    return frames


def _collect_card_names(data: dict[str, Any]) -> dict[int, str]:
    names: dict[int, str] = {}

    def remember(card: Any) -> None:
        if not isinstance(card, dict):
            return
        card_id = card.get("id")
        name = card.get("name")
        if card_id is not None and name:
            names[int(card_id)] = str(name)

    for deck in (data.get("configuration") or {}).get("decks") or []:
        for card_id in deck:
            names.setdefault(int(card_id), f"card#{card_id}")

    steps = data.get("steps") or []
    if steps:
        visualize = (steps[0][0] or {}).get("visualize") or []
        for frame in visualize:
            current = frame.get("current") or {}
            for player in current.get("players") or []:
                for key in (
                    "active",
                    "bench",
                    "hand",
                    "discard",
                    "prize",
                    "deck",
                    "stadium",
                    "looking",
                ):
                    value = player.get(key)
                    if isinstance(value, list):
                        for card in value:
                            remember(card)
            select = frame.get("select") or {}
            for card in select.get("deck") or []:
                remember(card)
            remember(select.get("contextCard"))
            remember(select.get("effect"))

    return names


def _winner_from_rewards(rewards: list[Any]) -> int | None:
    if len(rewards) < 2:
        return None
    try:
        r0, r1 = int(rewards[0]), int(rewards[1])
    except (TypeError, ValueError):
        return None
    if r0 > r1:
        return 0
    if r1 > r0:
        return 1
    return None
