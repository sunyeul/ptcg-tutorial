from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

from typer.testing import CliRunner

from ptcg.battle import cli as battle_cli


def test_battle_cli_passes_viewer_mode(
    tmp_path: Path,
    monkeypatch: Any,
) -> None:
    captured: dict[str, Any] = {}
    runner = CliRunner()

    monkeypatch.setattr(battle_cli, "list_players", lambda: ["random"])
    monkeypatch.setattr(battle_cli, "load_player", lambda name: name)
    monkeypatch.setattr(battle_cli, "ensure_cabt_native_lib", lambda: None)
    monkeypatch.setattr(
        battle_cli,
        "create_match_replay",
        lambda player_a, player_b: SimpleNamespace(
            match_id="random-vs-random",
            dir=tmp_path / "match",
        ),
    )
    monkeypatch.setattr(
        battle_cli,
        "run_battle",
        lambda players, replay, **kwargs: captured.update(kwargs) or ([], ""),
    )
    monkeypatch.setattr(
        battle_cli,
        "settings",
        SimpleNamespace(default_player="random", output_dir=tmp_path),
    )

    result = runner.invoke(
        battle_cli.app,
        ["--player-a", "random", "--player-b", "random", "--viewer-mode", "player-0"],
    )

    assert result.exit_code == 0
    assert captured["viewer_mode"] == "player-0"
    assert captured["verbose"] is False


def test_battle_cli_rejects_invalid_viewer_mode(monkeypatch: Any) -> None:
    runner = CliRunner()

    monkeypatch.setattr(battle_cli, "list_players", lambda: ["random"])

    result = runner.invoke(
        battle_cli.app,
        [
            "--player-a",
            "random",
            "--player-b",
            "random",
            "--viewer-mode",
            "table-judge",
        ],
    )

    assert result.exit_code != 0
    assert "Invalid viewer mode" in result.output
