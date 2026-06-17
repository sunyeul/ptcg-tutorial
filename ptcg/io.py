from __future__ import annotations

from pathlib import Path
from typing import Any

import orjson


def load_json(path: Path | str) -> Any:
    return orjson.loads(Path(path).read_bytes())


def dump_json(path: Path | str, data: Any, *, indent: bool = False) -> None:
    option = orjson.OPT_INDENT_2 if indent else 0
    Path(path).write_bytes(orjson.dumps(data, option=option))


def dumps_json(data: Any, *, indent: bool = False) -> str:
    option = orjson.OPT_NON_STR_KEYS
    if indent:
        option |= orjson.OPT_INDENT_2
    return orjson.dumps(data, option=option).decode()
