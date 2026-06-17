from __future__ import annotations

from pathlib import Path

from ptcg import config


def test_settings_output_dir_default() -> None:
    settings = config.Settings()
    assert settings.output_dir == settings.project_root / "output"


def test_settings_output_dir_env_override(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("PTCG_PROJECT_ROOT", str(tmp_path))
    config.get_settings.cache_clear()

    settings = config.get_settings()
    assert settings.output_dir == tmp_path / "output"

    config.get_settings.cache_clear()
