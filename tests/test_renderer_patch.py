from __future__ import annotations

import pytest

from ptcg.cabt.renderer import patch as renderer_patch


def test_build_renderer_js_defaults_to_spectator(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        renderer_patch, "load_card_images", lambda image_dir: ({}, None)
    )
    monkeypatch.setattr(renderer_patch, "load_jp_card_names", lambda jp_card_data: {})

    js = renderer_patch.build_renderer_js()

    assert 'const VIEWER_MODE = "spectator";' in js
    assert "__VIEWER_MODE__" not in js


@pytest.mark.parametrize("viewer_mode", ["player-0", "player-1"])
def test_build_renderer_js_injects_player_viewer_mode(
    monkeypatch: pytest.MonkeyPatch,
    viewer_mode: str,
) -> None:
    monkeypatch.setattr(
        renderer_patch, "load_card_images", lambda image_dir: ({}, None)
    )
    monkeypatch.setattr(renderer_patch, "load_jp_card_names", lambda jp_card_data: {})

    js = renderer_patch.build_renderer_js(viewer_mode=viewer_mode)

    assert f'const VIEWER_MODE = "{viewer_mode}";' in js
    assert "__VIEWER_MODE__" not in js


def test_build_renderer_js_rejects_invalid_viewer_mode() -> None:
    with pytest.raises(ValueError, match="invalid viewer_mode"):
        renderer_patch.build_renderer_js(viewer_mode="table-judge")


def test_renderer_template_contains_pov_resolution_helpers(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        renderer_patch, "load_card_images", lambda image_dir: ({}, None)
    )
    monkeypatch.setattr(renderer_patch, "load_jp_card_names", lambda jp_card_data: {})

    js = renderer_patch.build_renderer_js(viewer_mode="player-0")

    assert "function resolveFrameView(frame)" in js
    assert "function redactCurrentForPov(current, playerIndex)" in js
    assert "function redactLogsForPov(logs, playerIndex)" in js
    assert "obsCurrent.yourIndex === playerIndex" in js
    assert 'type === 4 || type === 5 || type === "Draw" || type === "PrivateDraw"' in js
