from __future__ import annotations

from pathlib import Path

from ptcg import config
from ptcg.battle import replay as replay_mod
from ptcg.battle.replay import match_slug


def test_match_slug() -> None:
    assert match_slug("random", "mega_lucario") == "random-vs-mega_lucario"


def test_create_and_list_match_replays(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("PTCG_PROJECT_ROOT", str(tmp_path))
    config.get_settings.cache_clear()
    new_settings = config.get_settings()
    monkeypatch.setattr(replay_mod, "settings", new_settings)

    output_dir = new_settings.output_dir
    output_dir.mkdir(parents=True)

    created = replay_mod.create_match_replay("random", "random")
    assert created.match_path.is_file()
    assert created.episode_path.parent == created.dir

    replays = replay_mod.list_match_replays()
    assert len(replays) == 1
    assert replays[0].player_a == "random"
    assert replays[0].player_b == "random"

    config.get_settings.cache_clear()
