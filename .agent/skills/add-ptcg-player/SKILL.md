---
name: add-ptcg-player
description: >-
  Add, scaffold, port, normalize, validate, or smoke-test PTCG simulation
  players under the players directory. Use when creating a new CABT agent from
  scratch, adapting copied Kaggle/user agent.py code, fixing player deck loading,
  or preparing a player for Docker-based battle runs in this repository.
---

# Add PTCG Player

## Core Rules

- Treat `players/<name>/agent.py`, optional sibling strategy modules such as
  `players/<name>/strategy.py`, and `players/<name>/deck.csv` as the player unit.
- Keep `agent.py` as the CABT entrypoint. For long rule-based agents, prefer a
  thin `agent.py` wrapper that loads a sibling `strategy.py` where the deck,
  typed observation helpers, and heuristics live.
- Load decks relative to the agent file, not the current working directory:

```python
from pathlib import Path
from ptcg.battle.deck import load_deck

_DECK = load_deck(
    Path(__file__).parent / "deck.csv",
    fallbacks=(Path("/kaggle_simulations/agent/deck.csv"),),
)
```

- Return the deck when `obs_dict["select"] is None`.
- Return option indices after setup; each index must refer to `select["option"]`.
- For rule-based agents that use `cg.api.to_observation_class`, narrow nullable
  CABT fields through explicit helpers instead of sprinkling `# type: ignore`.
  At minimum, define helpers equivalent to `require`, `current_state`,
  `select_data`, `player_hand`, `active_pokemon`, `hand_card`, `option_card`,
  and `option_target_pokemon` before writing card-specific heuristics.
- Do not use local macOS import failures from `cg.api` as proof that a copied agent is broken. CABT's native `libcg.so` is Linux amd64; validate real agent execution through Docker.
- Prefer Taskfile commands over hand-written Docker commands.

## Scratch Workflow

Use this for a brand-new player:

```bash
task player:scaffold NAME=<player>
task player:validate NAME=<player>
task player:smoke NAME=<player>
```

Then edit `players/<player>/agent.py` and `players/<player>/deck.csv`.

The scratch scaffold uses a simple legal random-style agent and copies the
existing random deck as a valid starter. Replace the deck and strategy before
considering the player complete.

## Ported Workflow

Use this when adapting copied Kaggle/user code:

```bash
task player:scaffold NAME=<player> MODE=ported
```

The ported scaffold creates a thin `players/<player>/agent.py` wrapper plus
`players/<player>/strategy.py`. Paste or copy the external logic into
`strategy.py`, then normalize:

- Replace `open("deck.csv")`, `file_path = "deck.csv"`, `os.getcwd()`, and similar current-working-directory logic with `load_deck(Path(__file__).parent / "deck.csv", fallbacks=(...))`.
- Keep `/kaggle_simulations/agent/deck.csv` only as a fallback.
- Keep copied `cg.api` strategy imports if the agent needs them; do not try to make those imports work natively on macOS.
- Convert direct nullable accesses like `obs.current`, `obs.select`,
  `player.hand`, `option.index`, `option.area`, and `option.inPlayIndex` to the
  scaffolded helper functions. This keeps Pyright useful for long rule-based
  strategy code without hiding errors globally.
- Avoid importing the agent in local unit tests when it transitively loads `cg.api`; use static validation plus Docker smoke tests.

Validate and smoke-test:

```bash
task player:validate NAME=<player>
task typecheck
task player:smoke NAME=<player>
```

## Scripts

- `scripts/scaffold_player.py`: create `players/<name>` for scratch or ported work.
- `scripts/validate_player.py`: check deck size, `agent.py` entrypoint syntax,
  sibling Python module syntax, `agent()` presence, and common copied-code
  deck-loading mistakes without importing `cg.api`.

Useful direct commands:

```bash
uv run python scripts/scaffold_player.py <player> --mode scratch
uv run python scripts/scaffold_player.py <player> --mode ported
uv run python scripts/scaffold_player.py <player> --from-player mega_lucario
uv run python scripts/validate_player.py <player>
uv run python scripts/validate_player.py --all
```

## Testing

Run fast static tests first:

```bash
task player:validate NAME=<player>
task typecheck
task test
```

Run Docker smoke tests before declaring copied or strategic agents working:

```bash
task player:smoke NAME=<player>
task battle:docker PLAYER_A=<player> PLAYER_B=random
task battle:docker PLAYER_A=random PLAYER_B=<player>
```

For macOS, `task battle:run` dispatches to Docker. For Linux, it may run native.

## Subagent Guidance

Use a subagent for an independent review when a ported agent is large, has many
card-specific heuristics, or still fails Docker smoke after deck-loading fixes.

Good subagent prompt:

```text
Use the project skill .agent/skills/add-ptcg-player to review players/<name>.
Check whether it follows the repository player conventions and identify any
likely Docker smoke-test blockers. Do not rewrite strategy logic unless needed
for integration.
```

Keep the main agent responsible for edits. Use the subagent output as review
evidence, then run `task player:validate NAME=<player>` and a Docker smoke test.
