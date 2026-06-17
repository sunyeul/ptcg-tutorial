# PTCG Simulation

English | [日本語](README.ja.md)

Pokemon TCG battle simulation project built on the Kaggle CABT (Card And
Battle Tournament) environment. The repository contains Python player agents,
deck validation tools, battle runners, and replay utilities for developing and
testing CABT strategies locally.

## Important platform note

The CABT native engine (`cg/libcg.so` / `cg/cg.dll`) is distributed as a Linux
x86-64 binary. On macOS, run battles through Docker:

```bash
task battle:docker PLAYER_A=random PLAYER_B=random
```

For day-to-day use, `task battle:run` auto-selects Docker on macOS and native
execution on Linux.

## Requirements

- Python 3.13+
- [uv](https://docs.astral.sh/uv/)
- [Task](https://taskfile.dev/)
- Docker, required for running battles on macOS

## Quick start

Install dependencies:

```bash
task install
```

Install development dependencies:

```bash
task install:dev
```

Run a battle with platform auto-detection:

```bash
task battle:run PLAYER_A=random PLAYER_B=random
```

Run a battle explicitly through Docker:

```bash
task battle:docker PLAYER_A=random PLAYER_B=random
```

Replay output is written under `output/<match-id>/`.

## Initial asset setup

Some files needed for full replay rendering are generated locally and are not
committed to git:

- `data/raw/` - Kaggle competition files, including `JP_Card_Data.csv`
- `data/card_images/` - extracted card images used by the replay viewer
- `ptcg/cabt/assets/NotoSansJP-subset.ttf` - Japanese font subset for replay UI

Copy `.env.example` to `.env` and set the Kaggle competition name plus Kaggle
credentials:

```bash
cp .env.example .env
```

```bash
COMPETITION_NAME=pokemon-tcg-ai-battle
KAGGLE_API_TOKEN='{"username":"<kaggle-username>","key":"<kaggle-api-key>"}'
```

`KAGGLE_API_TOKEN` may contain the downloaded `kaggle.json` content or a path to
that file. You can also use Kaggle's standard `KAGGLE_USERNAME` and
`KAGGLE_KEY` environment variables instead.

Then run the full asset setup:

```bash
task setup:assets
```

This runs the setup steps in order:

```bash
task data:download        # download competition files into data/raw
task data:extract-images  # extract card images into data/card_images
task data:build-jp-font   # build the Japanese font subset for replay HTML
```

Run this again whenever the Kaggle data changes or you need to regenerate local
replay assets.

## Working with replays

Show the latest replay summary:

```bash
task episode:summary
```

List saved replays:

```bash
task episode:list
```

Summarize a specific match:

```bash
task episode:summary MATCH=<match-id>
```

Limit the summary to early turns:

```bash
task episode:summary MAX_TURN=3
```

## Players

Each player lives in `players/<name>/` and must provide:

- `agent.py` - CABT entrypoint exposing `def agent(obs_dict: dict[str, Any]) -> list[int]`
- `deck.csv` - exactly 60 card IDs, one per line
- `strategy.py` - optional, used by more complex or ported players

The repository includes `players/random` as the default sample player.

At the start of a game CABT calls the agent with no selection data. In that
case the agent must return its deck as `list[int]`. During the game the agent
returns option indices into `obs.select.option`; the result length must be
between `select.minCount` and `select.maxCount`, with no duplicate indices.

### Validate a player

Validation does not import the native CABT engine, so it can be run directly on
macOS:

```bash
task player:validate NAME=random
```

Validate every player:

```bash
task player:validate:all
```

### Scaffold a player

Create a scratch player:

```bash
task player:scaffold NAME=<name>
```

Create a porting-friendly player with an `agent.py` wrapper and editable
`strategy.py`:

```bash
task player:scaffold NAME=<name> MODE=ported
```

Copy an existing player:

```bash
task player:scaffold NAME=<name> FROM=random
```

Run a validation plus Docker smoke battle:

```bash
task player:smoke NAME=<name> OPPONENT=random
```

## Deck loading rule

Always load `deck.csv` relative to the player file, not the current working
directory:

```python
from pathlib import Path

from ptcg.battle.deck import load_deck

_DECK = load_deck(
    Path(__file__).parent / "deck.csv",
    fallbacks=(Path("/kaggle_simulations/agent/deck.csv"),),
)
```

The Kaggle fallback path is needed for submitted agents because Kaggle copies
the agent into `/kaggle_simulations/agent/`.

## Project layout

```text
cg/              Native CABT engine bindings and typed API wrappers
players/         Player agents and decks
ptcg/battle/     Battle runner, player loading, replay output
ptcg/cabt/       CABT platform checks and replay renderer patching
ptcg/episode/    Replay parser and CLI summary tools
scripts/         Player scaffolding, validation, Docker, and data utilities
tests/           Unit tests
output/          Generated battle replays
```

## Configuration

Runtime settings use the `PTCG_` environment prefix through
`pydantic-settings`. Defaults are rooted at this repository:

- `PTCG_DEFAULT_PLAYER`
- `PTCG_PROJECT_ROOT`

For Kaggle-related workflows, copy `.env.example` and set:

```bash
COMPETITION_NAME=pokemon-tcg-ai-battle
KAGGLE_API_TOKEN='{"username":"<kaggle-username>","key":"<kaggle-api-key>"}'
```

## Development commands

```bash
task lint       # ruff check
task format     # ruff format + autofix
task typecheck  # pyright
task test       # pytest
```

## Data utilities

Download competition data into `data/raw`:

```bash
task data:download
```

Extract card images into `data/card_images`:

```bash
task data:extract-images
```

Build the Japanese replay font subset:

```bash
task data:build-jp-font
```

## Troubleshooting

- `CabtNativeLibError` on macOS: use `task battle:docker` or `task battle:run`.
- `deck.csv must contain 60 cards`: check that the deck has exactly one card ID
  per non-empty line.
- `player Python files appear to load deck.csv from the current working directory`:
  load the deck with `Path(__file__).parent / "deck.csv"`.
- Docker image looks stale: rebuild it with `task docker:build`.
