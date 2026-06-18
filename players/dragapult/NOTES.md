# Dragapult Strategy Notes

The strategy logic in `strategy.py` was preserved while making the player load and run in this repository. The notes below separate tactical policy concerns from implementation and runtime-robustness concerns.

## Strategy logic review

- Final selection skips negative-scored options only for bench/setup bench contexts when skipping is legal. Other contexts may still choose negative-scored options because the original policy treats them as forced or safer than skipping.
- Attack options are scored by `attackId`, so attack preference depends on engine/card ID ordering unless earlier planning logic constrains the choice.

## Implementation / efficiency review

- The agent keeps turn and prize-tracking data in module globals. This matches the copied strategy, but it makes behavior depend on a single long-lived Python process.
- The output loop indexes up to `select.maxCount`. CABT usually keeps `maxCount <= len(option)`, but this strategy assumes that invariant.
