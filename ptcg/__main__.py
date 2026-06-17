import typer

from ptcg.battle.cli import app as battle_app
from ptcg.episode.cli import app as episode_app

app = typer.Typer(add_completion=False, help="PTCG CABT battle simulation")
app.add_typer(battle_app, name="battle")
app.add_typer(episode_app, name="episode")


def main() -> None:
    app()


if __name__ == "__main__":
    main()
