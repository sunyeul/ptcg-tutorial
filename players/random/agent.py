from __future__ import annotations

import random
from pathlib import Path
from typing import Any

from ptcg.battle.deck import load_deck

_DECK = load_deck(
    Path(__file__).parent / "deck.csv",
    fallbacks=(Path("/kaggle_simulations/agent/deck.csv"),),
)


def agent(obs_dict: dict[str, Any]) -> list[int]:
    """CABT agent entrypoint."""
    select = obs_dict.get("select")

    if select is None:
        return _DECK

    options = select.get("option", [])
    max_count = int(select.get("maxCount", 0))

    if not options or max_count <= 0:
        return []

    count = min(max_count, len(options))
    return random.sample(list(range(len(options))), count)
