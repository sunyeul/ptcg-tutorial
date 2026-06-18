#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def player_names(episode_path: Path) -> list[str]:
    match_path = episode_path.parent / "match.json"
    if match_path.is_file():
        match = load_json(match_path)
        first = match.get("player_a") or match.get("entry_a")
        second = match.get("player_b") or match.get("entry_b")
        if first and second:
            return [str(first), str(second)]
    return ["player_0", "player_1"]


def timeline_frames(data: dict[str, Any]) -> list[dict[str, Any]]:
    steps = data.get("steps") or []
    if not steps or not steps[0]:
        return []
    return (steps[0][0] or {}).get("visualize") or []


def remember_names(frames: list[dict[str, Any]]) -> dict[int, str]:
    names: dict[int, str] = {}

    def remember(card: Any) -> None:
        if not isinstance(card, dict):
            return
        card_id = card.get("id")
        name = card.get("name")
        if card_id is not None and name:
            names[int(card_id)] = str(name)

    for frame in frames:
        current = frame.get("current") or {}
        for player in current.get("players") or []:
            for key in (
                "active",
                "bench",
                "hand",
                "discard",
                "deck",
                "prize",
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


def card_label(card_id: Any, names: dict[int, str]) -> str:
    try:
        return names.get(int(card_id), f"card#{card_id}")
    except (TypeError, ValueError):
        return "unknown"


def active_summary(player: dict[str, Any]) -> dict[str, Any] | None:
    active = (player.get("active") or [None])[0]
    if not isinstance(active, dict):
        return None
    return {
        "name": active.get("name") or f"card#{active.get('id')}",
        "hp": active.get("hp"),
        "max_hp": active.get("maxHp"),
        "energy_count": len(active.get("energies") or []),
    }


def bench_summary(player: dict[str, Any]) -> list[dict[str, Any]]:
    bench = []
    for pokemon in player.get("bench") or []:
        if not isinstance(pokemon, dict):
            continue
        bench.append(
            {
                "name": pokemon.get("name") or f"card#{pokemon.get('id')}",
                "hp": pokemon.get("hp"),
                "max_hp": pokemon.get("maxHp"),
                "energy_count": len(pokemon.get("energies") or []),
            }
        )
    return bench


def board_summary(frame: dict[str, Any], names: list[str]) -> list[dict[str, Any]]:
    current = frame.get("current") or {}
    players = current.get("players") or []
    board = []
    for index, player in enumerate(players[:2]):
        board.append(
            {
                "player": names[index] if index < len(names) else f"player_{index}",
                "active": active_summary(player),
                "bench": bench_summary(player),
                "hand_count": player.get("handCount"),
                "deck_count": player.get("deckCount"),
                "prize_count": len(player.get("prize") or []),
            }
        )
    return board


def extract(episode_path: Path) -> dict[str, Any]:
    data = load_json(episode_path)
    names = player_names(episode_path)
    frames = timeline_frames(data)
    card_names = remember_names(frames)

    attacks: list[dict[str, Any]] = []
    turn_starts: list[dict[str, Any]] = []
    results: list[dict[str, Any]] = []

    pending_attack: dict[str, Any] | None = None
    for index, frame in enumerate(frames):
        current = frame.get("current") or {}
        select = frame.get("select") or {}
        base = {
            "frame": index,
            "turn": current.get("turn"),
            "acting_player_index": current.get("yourIndex"),
            "context": select.get("context"),
        }

        for log in frame.get("logs") or []:
            if not isinstance(log, dict):
                continue
            log_type = log.get("type")
            if log_type == "TurnStart":
                player_index = log.get("playerIndex")
                turn_starts.append(
                    {
                        **base,
                        "player_index": player_index,
                        "player": names[player_index]
                        if isinstance(player_index, int) and player_index < len(names)
                        else player_index,
                        "board": board_summary(frame, names),
                    }
                )
            elif log_type == "Attack":
                player_index = log.get("playerIndex")
                pending_attack = {
                    **base,
                    "player_index": player_index,
                    "player": names[player_index]
                    if isinstance(player_index, int) and player_index < len(names)
                    else player_index,
                    "attacker": card_label(log.get("cardId"), card_names),
                    "attack_id": log.get("attackId"),
                    "hp_changes": [],
                    "board_before_resolution": board_summary(frame, names),
                }
                attacks.append(pending_attack)
            elif log_type == "HpChange":
                change = {
                    "player_index": log.get("playerIndex"),
                    "target": card_label(log.get("cardId"), card_names),
                    "value": log.get("value"),
                    "put_damage_counter": log.get("putDamageCounter"),
                }
                if pending_attack is not None:
                    pending_attack["hp_changes"].append(change)
            elif log_type == "Result":
                results.append(
                    {
                        **base,
                        "result": log.get("result"),
                        "reason": log.get("reason"),
                        "board": board_summary(frame, names),
                    }
                )
                pending_attack = None

    rewards = data.get("rewards") or []
    winner_index = None
    if len(rewards) >= 2 and rewards[0] != rewards[1]:
        winner_index = 0 if rewards[0] > rewards[1] else 1

    return {
        "episode": str(episode_path),
        "players": names,
        "rewards": rewards,
        "winner": names[winner_index] if winner_index is not None else None,
        "frame_count": len(frames),
        "turn_starts": turn_starts,
        "attacks": attacks,
        "results": results,
        "final_board": board_summary(frames[-1], names) if frames else [],
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Extract compact analysis facts from CABT episode.json."
    )
    parser.add_argument(
        "episode", type=Path, help="Path to output/<match_id>/episode.json"
    )
    parser.add_argument("--pretty", action="store_true", help="Pretty-print JSON")
    args = parser.parse_args()

    result = extract(args.episode)
    indent = 2 if args.pretty else None
    print(json.dumps(result, ensure_ascii=False, indent=indent))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
