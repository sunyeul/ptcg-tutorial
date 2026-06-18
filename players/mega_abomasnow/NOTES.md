# Mega Abomasnow Strategy Notes

The strategy logic in `strategy.py` was preserved while making the player load and run in this repository. The notes below separate tactical policy concerns from implementation and runtime-robustness concerns.

## Strategy logic review

- The final policy returns the top `select.maxCount` options even when some scores are negative and `select.minCount` would allow fewer choices. This may over-select optional cards or effects.
- `prefer_ky` is based on current opponent Active HP and Water Energy already in discard. It does not model the full result of earlier actions in the same turn.
- Ability choices are mostly rejected except for Surfing Beach during a planned switch, so useful ability timing could be missed.
- The strategy strongly favors playing many non-specific cards with a default high score, which may be intentional tempo play but is worth reviewing against deck-out and resource conservation.

## Implementation / efficiency review

- No specific implementation-only notes yet; current review candidates are mainly tactical policy questions.
