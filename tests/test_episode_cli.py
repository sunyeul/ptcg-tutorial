from __future__ import annotations

from pathlib import Path

from ptcg import config
from ptcg.episode import cli as episode_cli


def test_resolve_episode_path_match(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("PTCG_PROJECT_ROOT", str(tmp_path))
    config.get_settings.cache_clear()
    monkeypatch.setattr(episode_cli, "settings", config.get_settings())

    output_dir = config.get_settings().output_dir
    match_dir = output_dir / "test_match"
    match_dir.mkdir(parents=True)
    (match_dir / "episode.json").write_text("{}", encoding="utf-8")

    path = episode_cli.resolve_episode_path(None, match="test_match", latest=False)
    assert path == match_dir / "episode.json"

    config.get_settings.cache_clear()


def test_resolve_episode_path_directory(tmp_path: Path) -> None:
    match_dir = tmp_path / "match"
    match_dir.mkdir()
    (match_dir / "episode.json").write_text("{}", encoding="utf-8")
    path = episode_cli.resolve_episode_path(match_dir, match=None, latest=False)
    assert path == match_dir / "episode.json"
