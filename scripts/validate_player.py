from __future__ import annotations

import argparse
import ast
import py_compile
import re
from dataclasses import dataclass, field
from pathlib import Path

from ptcg.battle.deck import load_deck


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PLAYERS_DIR = PROJECT_ROOT / "players"
VALID_PLAYER_NAME = re.compile(r"^[A-Za-z0-9_-]+$")


@dataclass
class ValidationResult:
    player: str
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Validate a players/<name> CABT agent without importing cg.api."
    )
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("name", nargs="?", help="Player directory name.")
    target.add_argument("--all", action="store_true", help="Validate all players.")
    parser.add_argument(
        "--players-dir",
        type=Path,
        default=DEFAULT_PLAYERS_DIR,
        help="Players root directory.",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Treat warnings as errors.",
    )
    return parser.parse_args()


def player_names(players_dir: Path, args: argparse.Namespace) -> list[str]:
    if args.all:
        if not players_dir.is_dir():
            return []
        return sorted(path.name for path in players_dir.iterdir() if path.is_dir())
    return [args.name]


def validate_deck(path: Path, result: ValidationResult) -> None:
    if not path.is_file():
        result.errors.append("missing deck.csv")
        return
    try:
        deck = load_deck(path)
    except Exception as exc:
        result.errors.append(f"invalid deck.csv: {exc}")
        return
    if len(deck) != 60:
        result.errors.append(f"deck.csv must contain 60 cards, got {len(deck)}")


def defines_agent_function(agent_path: Path) -> bool:
    tree = ast.parse(agent_path.read_text(encoding="utf-8"), filename=str(agent_path))
    return any(
        isinstance(node, ast.FunctionDef) and node.name == "agent" for node in tree.body
    )


def validate_agent(path: Path, result: ValidationResult) -> None:
    if not path.is_file():
        result.errors.append("missing agent.py")
        return

    player_dir = path.parent
    python_files = sorted(player_dir.glob("*.py"))
    for python_file in python_files:
        try:
            py_compile.compile(str(python_file), doraise=True)
        except py_compile.PyCompileError as exc:
            result.errors.append(f"{python_file.name} does not compile: {exc.msg}")
            return

    try:
        has_agent = defines_agent_function(path)
    except SyntaxError as exc:
        result.errors.append(f"agent.py syntax error: {exc}")
        return

    if not has_agent:
        result.errors.append("agent.py must define def agent(obs_dict)")

    texts = {
        python_file.name: python_file.read_text(encoding="utf-8")
        for python_file in python_files
    }
    combined_text = "\n".join(texts.values())
    if "load_deck" not in combined_text:
        result.errors.append(
            "player Python files should use ptcg.battle.deck.load_deck"
        )
    if "__file__" not in combined_text or "deck.csv" not in combined_text:
        result.errors.append("deck loading should be relative to Path(__file__).parent")

    cwd_patterns = (
        'open("deck.csv"',
        "open('deck.csv'",
        'file_path = "deck.csv"',
        "file_path = 'deck.csv'",
        "os.getcwd()",
    )
    found = [pattern for pattern in cwd_patterns if pattern in combined_text]
    if found:
        result.errors.append(
            "player Python files appear to load deck.csv from the current working directory: "
            + ", ".join(found)
        )

    if (
        "/kaggle_simulations/agent/deck.csv" in combined_text
        and "fallback" not in combined_text.lower()
    ):
        result.warnings.append(
            "Kaggle deck path should be a fallback, not the only deck path"
        )


def validate_player(players_dir: Path, name: str) -> ValidationResult:
    result = ValidationResult(player=name)

    if not VALID_PLAYER_NAME.fullmatch(name):
        result.errors.append(
            "player name must contain only letters, digits, underscores, or hyphens"
        )
        return result

    player_dir = players_dir / name
    if not player_dir.is_dir():
        result.errors.append(f"missing player directory: {player_dir}")
        return result

    validate_deck(player_dir / "deck.csv", result)
    validate_agent(player_dir / "agent.py", result)
    return result


def print_result(result: ValidationResult, strict: bool) -> None:
    status = "OK" if result.ok and not (strict and result.warnings) else "FAIL"
    print(f"{status}: {result.player}")
    for error in result.errors:
        print(f"  error: {error}")
    for warning in result.warnings:
        print(f"  warning: {warning}")


def main() -> None:
    args = parse_args()
    players_dir = args.players_dir
    results = [
        validate_player(players_dir, name) for name in player_names(players_dir, args)
    ]

    failed = False
    for result in results:
        print_result(result, args.strict)
        if not result.ok or (args.strict and result.warnings):
            failed = True

    if failed:
        print("next: fix validation errors, then run task player:smoke NAME=<player>")
        raise SystemExit(1)

    print("next: task player:smoke NAME=<player>")


if __name__ == "__main__":
    main()
