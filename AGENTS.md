# AGENTS.md

This file provides shared guidance for AI agents working with code in this repository.

## Project Overview

Pokémon TCG battle simulation using the Kaggle CABT (Card And Battle Tournament) environment. Players are implemented as Python agents that compete in the CABT simulation engine via a native library (`libcg.so` / `cg.dll`).

**Critical constraint**: The CABT native library is Linux x86-64 only. Battles must be run via Docker on macOS.

## Commands

```bash
# Dependencies
task install      # install runtime deps
task install:dev  # install dev deps

# Run a battle (Linux only)
task battle PLAYER_A=random PLAYER_B=random

# Run a battle via Docker (macOS / any platform)
task battle:docker PLAYER_A=random PLAYER_B=random

# Run a battle with platform auto-detection
task battle:run PLAYER_A=random PLAYER_B=random

# Episode replay viewer
task episode:summary  # show latest match summary
task episode:list     # list saved replays

# Lint / format / typecheck
task lint
task format
task typecheck

# Tests
task test

# Validate a player (no Docker needed)
task player:validate NAME=random

# Scaffold a new player
task player:scaffold NAME=<name>                         # scratch template
task player:scaffold NAME=<name> MODE=ported             # strategy.py + agent.py wrapper
task player:scaffold NAME=<name> FROM=random            # copy existing
```

## Architecture

### Battle execution flow

1. `ptcg/battle/runner.py:run_battle()` calls `kaggle_environments.make("cabt")` with two `Player` objects (name + deck + agent function).
2. `env.run([agent_fn_a, agent_fn_b])` drives the simulation. CABT calls each agent with `obs_dict: dict[str, Any]` at each decision point.
3. The agent converts `obs_dict` to a typed `Observation` via `cg.api.to_observation_class()`, then returns `list[int]` -- indices into `obs.select.option`.
4. Replay JSON and HTML are written to `output/`.

### `cg/` -- Native engine bindings

- `cg/libcg.so` / `cg/cg.dll` -- the compiled CABT simulation engine (not Python source).
- `cg/api.py` -- Python dataclass wrappers for all game state types (`Observation`, `State`, `SelectData`, `PlayerState`, `Pokemon`, `Card`, enums `AreaType`, `CardType`, `OptionType`, `SelectContext`, etc.). This is the primary interface for writing strategy logic.
- `cg/sim.py` -- ctypes bridge that loads the native library.

### `ptcg/` -- Application package

- `ptcg/battle/player.py` -- `load_player(name)` dynamically imports `players/<name>/agent.py` via `importlib`, expecting a callable `agent`.
- `ptcg/battle/deck.py` -- Loads a `deck.csv` (one card ID per line) and validates exactly 60 cards.
- `ptcg/cabt/platform.py` -- Detects the CABT environment (local vs. Kaggle) and raises `CabtNativeLibError` if the native lib fails to load.
- `ptcg/episode/` -- Parses saved replay JSON into `EpisodeSummary`/`EpisodeFrame` models for the CLI viewer.
- `ptcg/config.py` -- `Settings` via pydantic-settings, env prefix `PTCG_`. Key paths: `players_dir`, `output_dir`, `card_images_dir`.

### `players/` -- Agent implementations

Each subdirectory is an independent player. The repository includes
`players/random` as the default sample player:

- `agent.py` -- CABT entrypoint; must expose `def agent(obs_dict: dict[str, Any]) -> list[int]`. Complex players use an `agent.py` wrapper that hot-reloads `strategy.py` via `importlib`.
- `strategy.py` -- Actual decision logic; imports typed helpers from `cg.api`.
- `deck.csv` -- 60 card IDs, one per line.

### Agent contract

- When `obs_dict.get("select") is None`, return the deck as `list[int]` (deck submission at game start).
- Otherwise return a list of option indices; length must be between `select.minCount` and `select.maxCount` (inclusive), no duplicates.

### Configuration

Environment variables use `PTCG_` prefix (see `.env.example`). Kaggle data download defaults to `pokemon-tcg-ai-battle`; credentials can be provided with `KAGGLE_API_TOKEN` or Kaggle's standard `KAGGLE_USERNAME` / `KAGGLE_KEY`.

## Gotchas

**Deck must be loaded relative to `__file__`, not CWD.** This is the most common porting mistake. Always use:

```python
load_deck(Path(__file__).parent / "deck.csv", fallbacks=(Path("/kaggle_simulations/agent/deck.csv"),))
```

`scripts/validate_player.py` (and `task player:validate`) statically detects `open('deck.csv')` patterns and fails with a clear error.

**The `/kaggle_simulations/agent/deck.csv` fallback** exists because Kaggle's submission runtime copies the agent to that path -- it is not present in local development but must be in every agent submitted to the competition.

**`--mode ported` scaffold** generates two files: `agent.py` (thin wrapper that hot-reloads `strategy.py` via `importlib` on every call) + `strategy.py` (where the actual logic lives). Edit only `strategy.py`; don't put game logic in `agent.py`.
