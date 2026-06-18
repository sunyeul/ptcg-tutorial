from __future__ import annotations

import importlib.util
from pathlib import Path
from typing import Any, Callable, cast

AgentFn = Callable[[dict[str, Any]], list[int]]


def _load_strategy_agent() -> AgentFn:
    strategy_path = Path(__file__).with_name("strategy.py")
    spec = importlib.util.spec_from_file_location(
        f"{__name__}_strategy",
        strategy_path,
    )
    if spec is None or spec.loader is None:
        raise ImportError(f"Could not load strategy module: {strategy_path}")

    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    strategy_agent = getattr(module, "agent", None)
    if not callable(strategy_agent):
        raise TypeError("strategy.py must define a callable `agent`")
    return cast(AgentFn, strategy_agent)


_strategy_agent = _load_strategy_agent()


def agent(obs_dict: dict[str, Any]) -> list[int]:
    return _strategy_agent(obs_dict)
