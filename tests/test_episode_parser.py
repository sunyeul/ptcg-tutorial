from __future__ import annotations

from pathlib import Path

from ptcg.episode.format import format_episode_summary
from ptcg.episode.parser import load_episode, parse_episode


def test_parse_episode_minimal(episode_minimal_path: Path) -> None:
    data = load_episode(episode_minimal_path)
    summary = parse_episode(data, episode_path=episode_minimal_path)

    assert summary.frames
    assert summary.player_names == ("player_0", "player_1")
    assert summary.rewards is not None


def test_format_episode_summary(episode_minimal_path: Path) -> None:
    data = load_episode(episode_minimal_path)
    summary = parse_episode(data, episode_path=episode_minimal_path)
    text = format_episode_summary(summary, max_turn=1)

    assert "Episode:" in text
    assert "frame" in text
    assert "turn" in text
