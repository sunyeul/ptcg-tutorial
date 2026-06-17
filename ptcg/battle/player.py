from __future__ import annotations

import importlib.util
from collections.abc import Callable
from typing import Any, cast

from pydantic import BaseModel, ConfigDict

from ptcg.battle.deck import load_deck
from ptcg.config import settings

AgentFn = Callable[[dict[str, Any]], list[int]]


class Player(BaseModel):
    model_config = ConfigDict(frozen=True, arbitrary_types_allowed=True)

    name: str
    deck: list[int]
    agent: AgentFn


def load_player(name: str) -> Player:
    player_dir = settings.players_dir / name

    if not player_dir.is_dir():
        raise FileNotFoundError(f"Player not found: {name} (expected {player_dir})")

    deck_path = player_dir / "deck.csv"
    agent_path = player_dir / "agent.py"

    if not deck_path.is_file():
        raise FileNotFoundError(f"Deck not found for player {name!r}: {deck_path}")
    if not agent_path.is_file():
        raise FileNotFoundError(f"Agent not found for player {name!r}: {agent_path}")

    deck = load_deck(deck_path)

    module_name = f"ptcg_player_{name}"
    spec = importlib.util.spec_from_file_location(module_name, agent_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Could not load agent module for player {name!r}")

    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    agent_fn = getattr(module, "agent", None)
    if not callable(agent_fn):
        raise TypeError(f"Player {name!r} agent.py must define a callable `agent`")

    return Player(name=name, deck=deck, agent=cast(AgentFn, agent_fn))


def list_players() -> list[str]:
    players_dir = settings.players_dir
    if not players_dir.is_dir():
        return []

    return sorted(
        path.name
        for path in players_dir.iterdir()
        if path.is_dir()
        and (path / "deck.csv").is_file()
        and (path / "agent.py").is_file()
    )
