from __future__ import annotations

import typer
from rich.console import Console

from ptcg.battle.debug import print_player_summary
from ptcg.battle.player import list_players, load_player
from ptcg.battle.replay import create_match_replay
from ptcg.battle.runner import run_battle
from ptcg.cabt.platform import ensure_cabt_native_lib
from ptcg.cabt.renderer import VIEWER_MODES
from ptcg.config import settings
from ptcg.log import setup_logging

app = typer.Typer(add_completion=False, help="Run a CABT battle simulation")
console = Console()


def _validate_player(name: str, flag: str) -> None:
    available = list_players()
    if name not in available:
        raise typer.BadParameter(
            f"Unknown player {name!r} for --{flag}. "
            f"Available: {', '.join(available) or '(none)'}"
        )


@app.callback(invoke_without_command=True)
def battle(
    ctx: typer.Context,
    player_a: str = typer.Option(
        settings.default_player,
        "--player-a",
        metavar="PLAYER",
        help=f"First player name (default: {settings.default_player})",
    ),
    player_b: str = typer.Option(
        settings.default_player,
        "--player-b",
        metavar="PLAYER",
        help=f"Second player name (default: {settings.default_player})",
    ),
    verbose: bool = typer.Option(False, "--verbose", help="Print debug output"),
    viewer_mode: str = typer.Option(
        "spectator",
        "--viewer-mode",
        metavar="MODE",
        help="Replay visibility mode: spectator, player-0, or player-1",
    ),
) -> None:
    if ctx.invoked_subcommand is not None:
        return

    _validate_player(player_a, "player-a")
    _validate_player(player_b, "player-b")
    if viewer_mode not in VIEWER_MODES:
        expected = ", ".join(sorted(VIEWER_MODES))
        raise typer.BadParameter(
            f"Invalid viewer mode {viewer_mode!r}. Expected one of: {expected}",
            param_hint="--viewer-mode",
        )

    setup_logging(verbose=verbose)
    ensure_cabt_native_lib()

    players = [load_player(player_a), load_player(player_b)]

    if verbose:
        for player in players:
            print_player_summary(player)

    settings.output_dir.mkdir(parents=True, exist_ok=True)
    replay = create_match_replay(player_a, player_b)

    run_battle(players, replay, verbose=verbose, viewer_mode=viewer_mode)

    console.print(f"[bold]match[/bold]: {replay.match_id}")
    console.print(f"[bold]saved[/bold]: {replay.dir}/")
    console.print("Simulation finished.")


def main() -> None:
    app()


if __name__ == "__main__":
    main()
