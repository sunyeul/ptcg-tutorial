---
name: parse-episode-json
description: >-
  Summarize CABT episode.json battle replays into readable timelines without
  loading the full file manually. Use when analyzing output/*/episode.json,
  explaining match flow, debugging agents, or when the user asks to parse or
  summarize replay JSON.
---

# Parse Episode JSON

## Quick start

Prefer the project CLI over hand-reading `episode.json`:

```bash
# Latest match
uv run ptcg-episode summary --latest

# Specific match directory or file
uv run ptcg-episode summary output/20260616T182032Z_mega_lucario-vs-random
uv run ptcg-episode summary output/.../episode.json

# First N turns only
uv run ptcg-episode summary --latest --max-turn 3

# Structured output for further processing
uv run ptcg-episode summary --latest --json

# Plain text (no rich formatting; best for piping or logs)
uv run ptcg-episode summary --latest --plain

# Same commands via the unified module entry point
uv run python -m ptcg episode summary --latest
uv run python -m ptcg episode list

# List saved matches
uv run ptcg-episode list
```

Taskfile shortcuts:

```bash
task episode:list
task episode:summary MATCH=20260616T182032Z_mega_lucario-vs-random MAX_TURN=3
task episode:summary  # latest match
```

## File layout

| File | Role |
|------|------|
| `output/<match_id>/episode.json` | Full CABT env dump (compact JSON; older matches may be large) |
| `output/<match_id>/match.json` | `player_a` / `player_b` names |
| `ptcg/episode/models.py` | Pydantic models (`EpisodeSummary`, `EpisodeFrame`, …) |
| `ptcg/episode/parser.py` | Parse logic (`load_episode`, `parse_episode`) |
| `ptcg/episode/format.py` | Timeline formatting |
| `ptcg/episode/cli.py` | CLI (`ptcg-episode`, `python -m ptcg episode`) |

## Where the timeline lives

Do **not** scan all `steps`. The readable timeline is in:

```text
episode["steps"][0][0]["visualize"]  # list of frames
```

Each frame has:

- `logs` — events that happened since the previous frame
- `current` — turn, acting player (`yourIndex`), board (`players`)
- `select` — what decision was requested (`type`, `context`)
- `action` — agents' chosen option indices

Match result: `episode["rewards"]` (`1` win / `-1` loss / `0` draw per player).

## Agent workflow

When the user asks about match flow:

1. Run `ptcg-episode summary` with `--max-turn` if they only care about the opening.
2. Read the CLI output first; only open `episode.json` for details the summary omits.
3. For programmatic use, call `parse_episode()` from `ptcg.episode` or use `--json`.

```python
from pathlib import Path
from ptcg.episode import load_episode, parse_episode, format_episode_summary

data = load_episode(Path("output/.../episode.json"))
summary = parse_episode(data, episode_path=Path("output/.../episode.json"))
print(format_episode_summary(summary, max_turn=3))
```

## Interpreting output

- Player names come from adjacent `match.json` when present.
- Card names are resolved from `visualize` snapshots; unknown ids appear as `card#<id>`.
- Bulk setup draws are collapsed (e.g. `draw 7 cards (setup)`).
- Prize setup `MoveCard` noise is hidden; meaningful moves (active/bench/discard) are kept.
- Board snapshots print at each `TurnStart` by default (`--board-on turn_end|every` to change).
- Default summary uses rich formatting; add `--plain` for plain text (scripts, piping).

## When raw JSON is still needed

Use raw `episode.json` only for:

- Exact agent `action` indices and available `select.option` lists
- HP/energy attachment details not shown in the summary line
- `search_begin_input` or other debug fields on the final step

For those, grep within `visualize` frames instead of reading the entire file.
