# Mega Lucario Strategy Notes

The strategy logic in `strategy.py` was preserved while making the player load and run in this repository. The notes below separate tactical policy concerns from implementation and runtime-robustness concerns.

## Strategy logic review

- The final policy returns the top `select.maxCount` options even when some scores are negative and `select.minCount` would allow fewer choices. This may over-select optional cards or effects.
- Attack planning stops scanning bench candidates when a bench attacker is encountered but switching is not currently available. This preserves the copied logic, but it may miss later candidates in unusual board states.
- The plan scores future attacks before all sub-selections are resolved, so it is a greedy approximation rather than a full turn simulation.

## Implementation / efficiency review

- `ability_used` is module-global turn state and is set when the top main option is Lunatone ability. It is reset by turn number, so unexpected turn-state transitions could affect ability sequencing.
