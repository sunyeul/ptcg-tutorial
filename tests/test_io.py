from __future__ import annotations

from pathlib import Path

from ptcg.io import dump_json, load_json


def test_json_roundtrip(tmp_path: Path) -> None:
    path = tmp_path / "data.json"
    payload = {"rewards": [1, -1], "names": ["a", "b"]}
    dump_json(path, payload, indent=True)
    loaded = load_json(path)
    assert loaded == payload
