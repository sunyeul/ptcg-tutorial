---
name: analyze-ptcg-episode
description: >-
  Use when analyzing CABT/PTCG output/*/episode.json battle replays to explain
  match flow, turning points, prize race, KO sequence, resource usage, or agent
  behavior after running simulated Pokemon TCG battles.
---

# Analyze PTCG Episode

## Overview

Analyze a CABT replay by separating extraction from interpretation: first parse
the replay into a readable timeline, then derive factual milestones, then write
a concise match analysis grounded in frame numbers, turns, prizes, and attacks.

**REQUIRED SUB-SKILL:** Use `parse-episode-json` first. In this repository, read
`.agent/skills/parse-episode-json/SKILL.md` if the skill is not auto-loaded.

## Workflow

1. Identify the target replay:

```bash
uv run ptcg-episode list
uv run ptcg-episode summary --latest --plain
uv run ptcg-episode summary output/<match_id>/episode.json --plain
```

2. Follow `parse-episode-json` to inspect the readable timeline. Prefer the
CLI summary before opening raw JSON.

3. Extract structured facts for analysis:

```bash
python3 .agent/skills/analyze-ptcg-episode/scripts/extract_episode_analysis.py \
  output/<match_id>/episode.json
```

4. Use raw `episode.json` only for details missing from the summary or script
output. The frame timeline lives at:

```text
episode["steps"][0][0]["visualize"]
```

## What To Analyze

Cover these points when the data exists:

| Topic | Evidence to cite |
| --- | --- |
| Opening | mulligans, setup active, first bench, first energy, early draw/search |
| Tempo | first meaningful attack, first KO, who forced switches, who spent turns setting up |
| Prize race | prize counts after each KO, especially multi-prize Pokemon |
| Turning points | Boss/Switch plays, ex KOs, missed return KOs, stranded attackers |
| Resource use | supporters, stadiums, energy acceleration, recovery/search cards |
| Agent behavior | target priority, whether choices match board state, risky or conservative lines |
| Caveats | single-game variance, shuffle/mulligan effects, hidden information |

## Report Shape

Lead with the result, then explain why it happened.

```text
Result: <winner> won by <reason> on turn <turn>.

Opening:
...

Key sequence:
- turn X: ...
- turn Y: ...

Why the game swung:
...

Agent notes:
...

Caveat:
This is one game; confirm with repeated matches before changing strategy.
```

Keep the analysis short unless the user asks for a deep dive. Do not paste long
raw timelines; summarize and cite frame/turn references.

## Common Mistakes

- Do not read the whole raw `episode.json` first; use `parse-episode-json`.
- Do not infer a card's name from id alone if the parsed summary already has
names.
- Do not treat an attack frame's displayed prize count as post-KO unless the
next frame confirms prize movement.
- Do not declare a strategy broadly superior from one replay.
- Do not ignore `match.json`; it gives player names for `player_0` and
`player_1`.

## Script Notes

`scripts/extract_episode_analysis.py` reads `episode.json` and adjacent
`match.json`, then emits compact JSON containing player names, rewards, winner,
turn starts, attacks, result frames, and final board state. Use it to avoid
re-writing ad hoc JSON traversal code.
