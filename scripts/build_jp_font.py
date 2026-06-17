from __future__ import annotations

import csv
import re
import urllib.parse
import urllib.request
from pathlib import Path

from ptcg.cabt.renderer.assets import JP_FONT_PATH, JP_UI_TEXT
from ptcg.config import settings

GOOGLE_FONTS_CSS = "https://fonts.googleapis.com/css2?family=Noto+Sans+JP&text={text}"


def collect_jp_chars(
    csv_path: Path = settings.data_dir / "raw" / "JP_Card_Data.csv",
) -> str:
    chars = set(JP_UI_TEXT)
    with csv_path.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            chars.update(row["カード名"])
    return "".join(sorted(chars))


def download_subset_font(text: str, output_path: Path) -> None:
    css_url = GOOGLE_FONTS_CSS.format(text=urllib.parse.quote(text))
    request = urllib.request.Request(css_url, headers={"User-Agent": "Mozilla/5.0"})
    css = urllib.request.urlopen(request).read().decode("utf-8")

    match = re.search(r"url\((https://[^)]+)\)", css)
    if match is None:
        raise RuntimeError("Could not find font URL in Google Fonts CSS response")

    font_data = urllib.request.urlopen(match.group(1)).read()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(font_data)


def main() -> None:
    text = collect_jp_chars()
    print(f"unique characters: {len(text)}")
    download_subset_font(text, JP_FONT_PATH)
    print(f"saved: {JP_FONT_PATH} ({JP_FONT_PATH.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
