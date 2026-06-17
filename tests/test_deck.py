from __future__ import annotations

from pathlib import Path

import pytest

from ptcg.battle.deck import load_deck


def test_load_deck_from_random_player() -> None:
    deck = load_deck(Path("players/random/deck.csv"))
    assert len(deck) == 60
    assert all(isinstance(card_id, int) for card_id in deck)


def test_load_deck_rejects_invalid_size(tmp_path: Path) -> None:
    deck_path = tmp_path / "deck.csv"
    deck_path.write_text("1\n2\n3\n", encoding="utf-8")
    with pytest.raises(ValueError, match="60 cards"):
        load_deck(deck_path)


def test_load_deck_fallback(tmp_path: Path) -> None:
    primary = tmp_path / "missing.csv"
    fallback = tmp_path / "deck.csv"
    fallback.write_text("\n".join(str(i) for i in range(60)), encoding="utf-8")

    deck = load_deck(primary, fallbacks=(fallback,))
    assert len(deck) == 60
