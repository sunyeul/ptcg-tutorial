from __future__ import annotations

from typing import Any

from ptcg.battle.player import Player
from ptcg.log import get_logger

logger = get_logger("battle.debug")


def get_field(obj: Any, name: str, default=None):
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)


def dump_steps(steps: list[list[dict[str, Any]]]) -> None:
    for t, step in enumerate(steps[:10]):
        logger.debug("=" * 80)
        logger.debug("timestep: %s", t)

        for p, state in enumerate(step):
            logger.debug("-" * 40)
            logger.debug("player: %s", p)
            logger.debug("status: %s", state.get("status"))
            logger.debug("reward: %s", state.get("reward"))
            logger.debug("action_len: %s", len(state.get("action") or []))
            logger.debug("error: %s", state.get("error"))

            obs = state.get("observation") or {}
            select = obs.get("select")

            logger.debug("select is None: %s", select is None)

            if select is not None:
                options = select.get("option", [])
                logger.debug("select.type: %s", select.get("type"))
                logger.debug("select.context: %s", select.get("context"))
                logger.debug("select.minCount: %s", select.get("minCount"))
                logger.debug("select.maxCount: %s", select.get("maxCount"))
                logger.debug("option count: %s", len(options))
                logger.debug("first options: %s", options[:3])


def dump_final_state(env) -> None:
    logger.debug("=" * 80)
    logger.debug("final states:")

    for i, player_state in enumerate(env.state):
        logger.debug("-" * 40)
        logger.debug("player %s status: %s", i, get_field(player_state, "status"))
        logger.debug("player %s reward: %s", i, get_field(player_state, "reward"))
        logger.debug("player %s error: %s", i, get_field(player_state, "error"))


def print_player_summary(player: Player) -> None:
    from collections import Counter

    logger.debug("player: %s", player.name)
    logger.debug("deck size: %s", len(player.deck))
    logger.debug("card counts: %s", Counter(player.deck))
