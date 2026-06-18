from __future__ import annotations

from pathlib import Path

import kaggle_environments.core as core

from ptcg.cabt.renderer.assets import (
    JP_FONT_FAMILY,
    JP_FONT_PATH,
    build_font_face_css,
    load_card_images,
    load_jp_card_names,
)
from ptcg.cabt.renderer.template import RENDERER_TEMPLATE
from ptcg.config import settings
from ptcg.io import dumps_json

VIEWER_MODES = {"spectator", "player-0", "player-1"}


def _get_cabt_mod():
    import kaggle_environments.envs.cabt.cabt as cabt_mod

    return cabt_mod


def validate_viewer_mode(viewer_mode: str) -> str:
    if viewer_mode not in VIEWER_MODES:
        expected = ", ".join(sorted(VIEWER_MODES))
        raise ValueError(
            f"invalid viewer_mode {viewer_mode!r}; expected one of: {expected}"
        )
    return viewer_mode


def patch_result_html(
    html: str,
    font_path: str | Path = JP_FONT_PATH,
) -> str:
    if '<meta charset="utf-8"' not in html.lower():
        html = html.replace(
            "<head>",
            '<head>\n    <meta charset="UTF-8" />',
            1,
        )

    font_css = build_font_face_css(font_path)
    if font_css and f'font-family: "{JP_FONT_FAMILY}"' not in html:
        html = html.replace("</head>", f"    <style>{font_css}</style>\n  </head>", 1)

    return html


def build_renderer_js(
    image_dir: str | Path = "card_images",
    jp_card_data: str | Path = settings.data_dir / "raw" / "JP_Card_Data.csv",
    viewer_mode: str = "spectator",
) -> str:
    viewer_mode = validate_viewer_mode(viewer_mode)
    image_map, card_back = load_card_images(image_dir)
    name_ja_map = load_jp_card_names(jp_card_data)

    renderer = RENDERER_TEMPLATE
    renderer = renderer.replace("__CARD_IMAGE_MAP__", dumps_json(image_map))
    renderer = renderer.replace("__CARD_BACK_IMAGE__", dumps_json(card_back))
    renderer = renderer.replace("__CARD_NAME_JA_MAP__", dumps_json(name_ja_map))
    renderer = renderer.replace("__JP_FONT_FAMILY__", dumps_json(JP_FONT_FAMILY))
    renderer = renderer.replace("__VIEWER_MODE__", dumps_json(viewer_mode))

    return renderer


def patch_cabt_renderer(
    image_dir: str | Path = "card_images",
    viewer_mode: str = "spectator",
) -> None:
    cabt_mod = _get_cabt_mod()
    renderer_js = build_renderer_js(image_dir, viewer_mode=viewer_mode)

    def patched_html_renderer():
        return renderer_js

    cabt_mod.html_renderer = patched_html_renderer
    core.environments["cabt"]["html_renderer"] = patched_html_renderer
