from __future__ import annotations

from typing import Any

from kaggle_environments import make

from ptcg.battle.debug import dump_final_state, dump_steps
from ptcg.battle.player import Player
from ptcg.battle.replay import MatchReplay
from ptcg.cabt.renderer.patch import patch_cabt_renderer, patch_result_html
from ptcg.config import settings
from ptcg.io import dump_json
from ptcg.log import get_logger

logger = get_logger("battle.runner")


def run_battle(
    players: list[Player],
    replay: MatchReplay,
    *,
    verbose: bool = False,
    viewer_mode: str = "spectator",
) -> tuple[list[list[dict[str, Any]]], str]:
    patch_cabt_renderer(image_dir=settings.card_images_dir, viewer_mode=viewer_mode)

    env = make(
        "cabt",
        configuration={
            "decks": [players[0].deck, players[1].deck],
        },
        debug=True,
    )

    steps = env.run([players[0].agent, players[1].agent])

    if verbose:
        logger.debug("steps: %s", len(steps))
        dump_steps(steps)
        dump_final_state(env)

    dump_json(replay.episode_path, env.toJSON())

    html = env.render(mode="html")
    if html is None:
        raise RuntimeError("env.render(mode='html') returned None")

    html = patch_result_html(html)
    replay.result_path.write_text(html, encoding="utf-8")

    return steps, html
