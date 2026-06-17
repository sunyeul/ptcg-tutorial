from __future__ import annotations

from pathlib import Path
from typing import Literal

import typer
from rich.console import Console
from rich.markdown import Markdown

from ptcg.battle.replay import list_match_replays
from ptcg.config import settings
from ptcg.episode.format import format_episode_summary
from ptcg.episode.parser import load_episode, parse_episode
from ptcg.io import dumps_json

app = typer.Typer(add_completion=False, help="Summarize CABT episode.json replay files")
console = Console()


def resolve_episode_path(
    episode: Path | None,
    *,
    match: str | None,
    latest: bool,
) -> Path:
    if episode is not None:
        if episode.is_dir():
            return episode / "episode.json"
        return episode

    if match:
        return settings.output_dir / match / "episode.json"

    if latest:
        replays = list_match_replays()
        if not replays:
            raise SystemExit("No matches found in output/")
        return replays[0].episode_path

    raise SystemExit("Provide episode path, --match, or --latest")


@app.command("summary")
def summary(
    episode: Path | None = typer.Argument(
        None,
        help="Path to episode.json (or match output directory)",
    ),
    match: str | None = typer.Option(
        None,
        "--match",
        help="Match id under output/",
    ),
    latest: bool = typer.Option(False, "--latest", help="Use the most recent match"),
    max_turn: int | None = typer.Option(
        None,
        "--max-turn",
        help="Only show events up to this turn number",
    ),
    no_board: bool = typer.Option(False, "--no-board", help="Hide board snapshots"),
    board_on: Literal["turn_start", "turn_end", "every"] = typer.Option(
        "turn_start",
        "--board-on",
        help="When to print board snapshots",
    ),
    as_json: bool = typer.Option(False, "--json", help="Emit structured JSON"),
    plain: bool = typer.Option(
        False,
        "--plain",
        help="Plain text output instead of rich formatting",
    ),
) -> None:
    episode_path = resolve_episode_path(episode, match=match, latest=latest)
    if not episode_path.is_file():
        raise SystemExit(f"Episode file not found: {episode_path}")

    data = load_episode(episode_path)
    summary_data = parse_episode(data, episode_path=episode_path)

    if as_json:
        payload = {
            "episode": str(episode_path),
            "player_names": list(summary_data.player_names),
            "rewards": summary_data.rewards,
            "winner": summary_data.winner_name,
            "frames": [
                {
                    "index": frame.index,
                    "turn": frame.turn,
                    "acting_player": frame.acting_player,
                    "select_type": frame.select_type,
                    "select_context": frame.select_context,
                    "events": [
                        {
                            "kind": event.kind,
                            "player_index": event.player_index,
                            "text": event.text,
                        }
                        for event in frame.events
                    ],
                }
                for frame in summary_data.frames
                if max_turn is None or frame.turn <= max_turn
            ],
        }
        console.print(dumps_json(payload, indent=True))
        return

    text = format_episode_summary(
        summary_data,
        max_turn=max_turn,
        show_board=not no_board,
        board_on=board_on,
    )

    if plain:
        console.print(text, end="")
        return

    console.print(Markdown(f"```\n{text}```"))


@app.command("list")
def list_cmd() -> None:
    replays = list_match_replays()
    if not replays:
        console.print("No matches found.")
        return
    for replay in replays:
        console.print(f"{replay.match_id}\t{replay.player_a} vs {replay.player_b}")


def main() -> None:
    app()


if __name__ == "__main__":
    main()
