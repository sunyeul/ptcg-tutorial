from __future__ import annotations

import argparse
import re
import shutil
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PLAYERS_DIR = PROJECT_ROOT / "players"
VALID_PLAYER_NAME = re.compile(r"^[A-Za-z0-9_-]+$")


SCRATCH_AGENT_TEMPLATE = '''from __future__ import annotations

import random
from pathlib import Path
from typing import Any

from ptcg.battle.deck import load_deck

_DECK = load_deck(Path(__file__).parent / "deck.csv")


def agent(obs_dict: dict[str, Any]) -> list[int]:
    """CABT agent entrypoint."""
    select = obs_dict.get("select")

    if select is None:
        return _DECK

    options = select.get("option", [])
    max_count = int(select.get("maxCount", 0))

    if not options or max_count <= 0:
        return []

    k = min(max_count, len(options))
    return random.sample(list(range(len(options))), k)
'''


AGENT_WRAPPER_TEMPLATE = """from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType
from typing import Any, Callable, cast

AgentFn = Callable[[dict[str, Any]], list[int]]


def _load_strategy_module() -> ModuleType:
    strategy_path = Path(__file__).with_name("strategy.py")
    spec = importlib.util.spec_from_file_location(
        f"{__name__}_strategy", strategy_path
    )
    if spec is None or spec.loader is None:
        raise ImportError(f"Could not load strategy module: {strategy_path}")

    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _load_strategy_agent() -> AgentFn:
    strategy_agent = getattr(_load_strategy_module(), "agent", None)
    if not callable(strategy_agent):
        raise TypeError("strategy.py must define a callable `agent`")
    return cast(AgentFn, strategy_agent)


_strategy_agent = _load_strategy_agent()


def agent(obs_dict: dict[str, Any]) -> list[int]:
    return _strategy_agent(obs_dict)
"""


PORTED_STRATEGY_TEMPLATE = '''from __future__ import annotations

from pathlib import Path
from typing import Any, TypeVar, cast

from cg.api import (
    AreaType,
    Card,
    Observation,
    Option,
    PlayerState,
    Pokemon,
    SelectData,
    State,
    to_observation_class,
)

from ptcg.battle.deck import load_deck

# Port copied logic below this point.
# Keep deck loading relative to this file so Docker, tests, and Kaggle fallback
# layouts do not depend on the current working directory.
_DECK = load_deck(
    Path(__file__).parent / "deck.csv",
    fallbacks=(Path("/kaggle_simulations/agent/deck.csv"),),
)

T = TypeVar("T")


def require(value: T | None, name: str) -> T:
    if value is None:
        raise ValueError(f"Expected {name}")
    return value


def current_state(obs: Observation) -> State:
    return require(obs.current, "observation.current")


def select_data(obs: Observation) -> SelectData:
    return require(obs.select, "observation.select")


def option_index(index: int | None) -> int:
    return require(index, "option.index")


def option_area(area: AreaType | None) -> AreaType:
    return require(area, "option.area")


def option_player_index(player_index: int | None, default: int) -> int:
    return default if player_index is None else player_index


def option_pokemon_area(area: AreaType | None) -> AreaType:
    return require(area, "option.inPlayArea")


def option_pokemon_index(index: int | None) -> int:
    return require(index, "option.inPlayIndex")


def active_pokemon(player_state: PlayerState) -> Pokemon:
    return require(player_state.active[0], "active pokemon")


def player_hand(player_state: PlayerState) -> list[Card]:
    return require(player_state.hand, "player hand")


def as_card(value: Card | Pokemon | None, name: str = "card") -> Card:
    card = require(value, name)
    return cast(Card, card)


def as_pokemon(value: Card | Pokemon | None, name: str = "pokemon") -> Pokemon:
    card = require(value, name)
    if not isinstance(card, Pokemon):
        raise TypeError(f"Expected {name} to be a Pokemon")
    return card


def get_card(
    obs: Observation, area: AreaType, index: int, player_index: int
) -> Pokemon | Card | None:
    state = current_state(obs)
    select = select_data(obs)
    player_state = state.players[player_index]
    match area:
        case AreaType.DECK:
            return require(select.deck, "select.deck")[index]
        case AreaType.HAND:
            return player_hand(player_state)[index]
        case AreaType.DISCARD:
            return player_state.discard[index]
        case AreaType.ACTIVE:
            return player_state.active[index]
        case AreaType.BENCH:
            return player_state.bench[index]
        case AreaType.PRIZE:
            return player_state.prize[index]
        case AreaType.STADIUM:
            return state.stadium[index]
        case AreaType.LOOKING:
            return require(state.looking, "state.looking")[index]
        case _:
            return None


def hand_card(obs: Observation, index: int | None, player_index: int) -> Card:
    return as_card(get_card(obs, AreaType.HAND, option_index(index), player_index))


def maybe_option_card(
    obs: Observation, option: Option, default_player_index: int
) -> Card | Pokemon | None:
    return get_card(
        obs,
        option_area(option.area),
        option_index(option.index),
        option_player_index(option.playerIndex, default_player_index),
    )


def option_card(obs: Observation, option: Option, default_player_index: int) -> Card | Pokemon:
    return require(
        maybe_option_card(obs, option, default_player_index),
        "option card",
    )


def option_target_pokemon(
    obs: Observation, option: Option, player_index: int
) -> Pokemon:
    return as_pokemon(
        get_card(
            obs,
            option_pokemon_area(option.inPlayArea),
            option_pokemon_index(option.inPlayIndex),
            player_index,
        ),
        "target pokemon",
    )


def agent(obs_dict: dict[str, Any]) -> list[int]:
    """CABT agent entrypoint."""
    obs = to_observation_class(obs_dict)

    if obs.select is None:
        return _DECK

    select = select_data(obs)
    options = select.option
    max_count = select.maxCount

    if not options or max_count <= 0:
        return []

    return list(range(min(max_count, len(options))))
'''


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Scaffold a players/<name> CABT agent directory."
    )
    parser.add_argument("name", help="New player directory name.")
    parser.add_argument(
        "--mode",
        choices=("scratch", "ported"),
        default="scratch",
        help="Create a scratch starter or a porting-friendly starter.",
    )
    parser.add_argument(
        "--from-player",
        help="Copy agent.py and deck.csv from an existing players/<name> directory.",
    )
    parser.add_argument("--agent-source", type=Path, help="Copy agent.py from a file.")
    parser.add_argument("--deck-source", type=Path, help="Copy deck.csv from a file.")
    parser.add_argument(
        "--players-dir",
        type=Path,
        default=DEFAULT_PLAYERS_DIR,
        help="Players root directory.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Overwrite an existing player directory.",
    )
    return parser.parse_args()


def fail(message: str) -> None:
    print(f"error: {message}", file=sys.stderr)
    raise SystemExit(1)


def validate_name(name: str) -> None:
    if not VALID_PLAYER_NAME.fullmatch(name):
        fail("player name must contain only letters, digits, underscores, or hyphens")


def copy_file(src: Path, dst: Path) -> None:
    if not src.is_file():
        fail(f"source file not found: {src}")
    shutil.copyfile(src, dst)


def copy_player_python_files(src_dir: Path, dst_dir: Path) -> None:
    if not src_dir.is_dir():
        fail(f"source player not found: {src_dir}")

    python_files = sorted(src_dir.glob("*.py"))
    if not python_files:
        fail(f"source player has no Python files: {src_dir}")

    for src in python_files:
        copy_file(src, dst_dir / src.name)


def main() -> None:
    args = parse_args()
    validate_name(args.name)

    players_dir = args.players_dir
    target_dir = players_dir / args.name
    if target_dir.exists():
        if not args.force:
            fail(f"player already exists: {target_dir} (use --force to overwrite)")
        shutil.rmtree(target_dir)

    if args.from_player and (args.agent_source or args.deck_source):
        fail("--from-player cannot be combined with --agent-source or --deck-source")

    target_dir.mkdir(parents=True, exist_ok=False)
    agent_path = target_dir / "agent.py"
    deck_path = target_dir / "deck.csv"
    strategy_path = target_dir / "strategy.py"

    if args.from_player:
        source_dir = players_dir / args.from_player
        copy_player_python_files(source_dir, target_dir)
        if not agent_path.is_file():
            fail(f"source player is missing agent.py: {source_dir}")
        copy_file(source_dir / "deck.csv", deck_path)
    else:
        if args.agent_source:
            copy_file(args.agent_source, agent_path)
        elif args.mode == "ported":
            agent_path.write_text(AGENT_WRAPPER_TEMPLATE, encoding="utf-8")
            strategy_path.write_text(PORTED_STRATEGY_TEMPLATE, encoding="utf-8")
        else:
            agent_path.write_text(SCRATCH_AGENT_TEMPLATE, encoding="utf-8")

        if args.deck_source:
            copy_file(args.deck_source, deck_path)
        else:
            copy_file(DEFAULT_PLAYERS_DIR / "random" / "deck.csv", deck_path)

    print(f"created: {target_dir}")
    print("next: uv run python scripts/validate_player.py " + args.name)


if __name__ == "__main__":
    main()
