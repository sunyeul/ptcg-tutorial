# Iono Strategy Notes

The strategy logic in `strategy.py` was preserved while making the player load and run in this repository. The notes below separate tactical policy concerns from implementation and runtime-robustness concerns.

## Strategy logic review

- The final policy returns the top `select.maxCount` options even when some scores are negative and `select.minCount` would allow fewer choices. This may over-select optional cards or effects.
- Several hand scores are intentionally negative to mark cards as low value, but those cards can still be selected when the engine allows multiple choices.
- Evolution and ability choices use broad fixed scores, so the policy may prefer them even when a narrower tactical condition would be better.

## Implementation / efficiency review

- `can_attack` is a module global that is recalculated only in `SelectContext.MAIN`. Sub-selections rely on the latest value from the main decision.
