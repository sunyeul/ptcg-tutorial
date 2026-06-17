from __future__ import annotations

import base64
import csv
import mimetypes
from pathlib import Path

from ptcg.config import settings
from ptcg.log import get_logger

logger = get_logger("cabt.renderer.assets")

_ASSETS_DIR = Path(__file__).resolve().parents[1] / "assets"
JP_FONT_PATH = _ASSETS_DIR / "NotoSansJP-subset.ttf"
JP_UI_TEXT = (
    "CABT 対戦リプレイフレームターン手番山札手札サイドトラッシュバトル場ベンチ"
    "エネルギー最近のログ選択選択済み種類位置ワザ数値カード裏面プレイヤー"
    "可視化データがありません現在の状態がありませんシャッフルたねポケモンあり"
    "ターン開始ターン終了ドロー非公開カード移動プレイつけるHP変化…"
)
JP_FONT_FAMILY = "CABT Noto Sans JP"


def image_to_data_url(path: Path) -> str:
    mime, _ = mimetypes.guess_type(str(path))
    if mime is None:
        mime = "image/png"

    data = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{data}"


def load_card_images(
    image_dir: str | Path = "card_images",
) -> tuple[dict[int, str], str | None]:
    image_dir = Path(image_dir)

    if not image_dir.exists():
        logger.warning("card image dir not found: %s", image_dir)
        return {}, None

    image_map: dict[int, str] = {}
    supported_exts = [".png", ".jpg", ".jpeg", ".webp"]

    for path in image_dir.iterdir():
        if not path.is_file():
            continue

        if path.suffix.lower() not in supported_exts:
            continue

        stem = path.stem

        if stem == "card_back":
            continue

        try:
            card_id = int(stem)
        except ValueError:
            continue

        image_map[card_id] = image_to_data_url(path)

    card_back_url = None
    for ext in supported_exts:
        candidate = image_dir / f"card_back{ext}"
        if candidate.exists():
            card_back_url = image_to_data_url(candidate)
            break

    return image_map, card_back_url


def load_jp_card_names(
    csv_path: str | Path = settings.data_dir / "raw" / "JP_Card_Data.csv",
) -> dict[int, str]:
    csv_path = Path(csv_path)
    if not csv_path.exists():
        logger.warning("JP card data not found: %s", csv_path)
        return {}

    names: dict[int, str] = {}
    with csv_path.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            card_id = int(row["カード ID"])
            if card_id not in names:
                names[card_id] = row["カード名"]

    return names


def font_to_data_url(path: Path) -> str:
    data = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:font/ttf;base64,{data}"


def load_jp_font_data_url(
    font_path: str | Path = JP_FONT_PATH,
) -> str | None:
    font_path = Path(font_path)
    if not font_path.exists():
        logger.warning("JP font not found: %s", font_path)
        return None

    return font_to_data_url(font_path)


def build_font_face_css(
    font_path: str | Path = JP_FONT_PATH,
) -> str | None:
    data_url = load_jp_font_data_url(font_path)
    if data_url is None:
        return None

    return (
        f"@font-face {{"
        f'font-family: "{JP_FONT_FAMILY}";'
        f"src: url({data_url}) format('truetype');"
        f"font-display: swap;"
        f"}}"
    )
