from __future__ import annotations

import subprocess
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SCAFFOLD = PROJECT_ROOT / "scripts" / "scaffold_player.py"
VALIDATE = PROJECT_ROOT / "scripts" / "validate_player.py"


def run_tool(*args: str, cwd: Path = PROJECT_ROOT) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, *args],
        cwd=cwd,
        check=False,
        text=True,
        capture_output=True,
    )


def test_scaffold_scratch_player_and_validate(tmp_path: Path) -> None:
    players_dir = tmp_path / "players"

    scaffold = run_tool(
        str(SCAFFOLD),
        "new_player",
        "--players-dir",
        str(players_dir),
    )
    assert scaffold.returncode == 0, scaffold.stderr

    player_dir = players_dir / "new_player"
    assert (player_dir / "agent.py").is_file()
    assert (player_dir / "deck.csv").is_file()

    validate = run_tool(
        str(VALIDATE),
        "new_player",
        "--players-dir",
        str(players_dir),
    )
    assert validate.returncode == 0, validate.stdout + validate.stderr
    assert "OK: new_player" in validate.stdout


def test_scaffold_ported_player_template_uses_kaggle_fallback(tmp_path: Path) -> None:
    players_dir = tmp_path / "players"

    scaffold = run_tool(
        str(SCAFFOLD),
        "ported_player",
        "--mode",
        "ported",
        "--players-dir",
        str(players_dir),
    )
    assert scaffold.returncode == 0, scaffold.stderr

    player_dir = players_dir / "ported_player"
    agent_text = (player_dir / "agent.py").read_text(encoding="utf-8")
    strategy_text = (player_dir / "strategy.py").read_text(encoding="utf-8")

    assert 'with_name("strategy.py")' in agent_text
    assert "/kaggle_simulations/agent/deck.csv" in strategy_text
    assert "fallbacks=" in strategy_text
    assert "def current_state(obs: Observation) -> State:" in strategy_text


def test_validate_detects_cwd_deck_loading(tmp_path: Path) -> None:
    player_dir = tmp_path / "players" / "bad_port"
    player_dir.mkdir(parents=True)
    (player_dir / "deck.csv").write_text(
        "\n".join(str(index) for index in range(60)),
        encoding="utf-8",
    )
    (player_dir / "agent.py").write_text(
        "\n".join(
            [
                "def agent(obs_dict):",
                "    if obs_dict.get('select') is None:",
                "        with open('deck.csv') as file:",
                "            return [int(line) for line in file]",
                "    return []",
            ]
        ),
        encoding="utf-8",
    )

    validate = run_tool(
        str(VALIDATE),
        "bad_port",
        "--players-dir",
        str(tmp_path / "players"),
    )
    assert validate.returncode == 1
    assert "current working directory" in validate.stdout
    assert "load_deck" in validate.stdout
