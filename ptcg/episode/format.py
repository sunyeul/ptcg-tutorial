from __future__ import annotations

from typing import Any

from ptcg.episode.models import (
    AREA_NAMES,
    RESULT_REASONS,
    BoardSnapshot,
    CardRef,
    EpisodeEvent,
    EpisodeSummary,
)


def format_board_snapshot(
    board: BoardSnapshot,
    player_names: tuple[str, str],
) -> list[str]:
    lines: list[str] = []
    for index, player in enumerate(board.players):
        label = player_names[index] if index < len(player_names) else f"P{index}"
        active = _format_pokemon_list(player.get("active"))
        bench = _format_pokemon_list(player.get("bench"))
        stadium = _format_card_list(player.get("stadium") or [])
        lines.append(
            f"  {label}: active={', '.join(active) or '-'} "
            f"| bench=[{', '.join(bench) or '-'}] "
            f"| hand={player.get('handCount', '?')} deck={player.get('deckCount', '?')} "
            f"| prize={_prize_remaining(player.get('prize'))}"
        )
        if stadium:
            lines.append(f"    stadium: {', '.join(stadium)}")
    return lines


def format_episode_summary(
    summary: EpisodeSummary,
    *,
    max_turn: int | None = None,
    show_board: bool = True,
    board_on: str = "turn_start",
) -> str:
    lines: list[str] = []
    lines.append(f"Episode: {summary.episode_path}")
    lines.append(f"Match: {summary.player_names[0]} vs {summary.player_names[1]}")
    if summary.winner_name is not None:
        lines.append(f"Winner: {summary.winner_name} (rewards={summary.rewards})")
    else:
        lines.append(f"Rewards: {summary.rewards}")
    lines.append("")

    seen_turn_starts: set[tuple[int, int]] = set()
    for frame in summary.frames:
        if max_turn is not None and frame.turn > max_turn:
            break

        header_bits = [f"frame {frame.index:02d}", f"turn {frame.turn}"]
        if frame.acting_player is not None:
            header_bits.append(f"actor={summary.player_names[frame.acting_player]}")
        if frame.select_context:
            header_bits.append(f"ctx={frame.select_context}")
        elif frame.select_type:
            header_bits.append(f"select={frame.select_type}")

        event_lines = [event.text for event in frame.events if event.text]
        if (
            not event_lines
            and frame.select_context in {None, "Main"}
            and not frame.board
        ):
            continue

        lines.append(" | ".join(header_bits))
        for event_line in event_lines:
            lines.append(f"  - {event_line}")

        if show_board and frame.board:
            should_show = False
            if board_on == "every":
                should_show = True
            elif board_on == "turn_start":
                key = (frame.turn, frame.acting_player or -1)
                if any(event.kind == "TurnStart" for event in frame.events):
                    should_show = key not in seen_turn_starts
                    seen_turn_starts.add(key)
            elif board_on == "turn_end" and any(
                event.kind == "TurnEnd" for event in frame.events
            ):
                should_show = True

            if should_show:
                lines.extend(format_board_snapshot(frame.board, summary.player_names))
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def format_logs(
    logs: list[dict[str, Any]],
    card_names: dict[int, str],
    player_names: tuple[str, str],
) -> list[EpisodeEvent]:
    if not logs:
        return []

    draw_logs = [log for log in logs if log.get("type") == "Draw"]
    other_logs = [log for log in logs if log.get("type") != "Draw"]
    events: list[EpisodeEvent] = []

    if draw_logs:
        events.extend(_summarize_draw_logs(draw_logs, card_names, player_names))
    for log in other_logs:
        event = _format_single_log(log, card_names, player_names)
        if event is not None:
            events.append(event)
    return events


def _summarize_draw_logs(
    logs: list[dict[str, Any]],
    card_names: dict[int, str],
    player_names: tuple[str, str],
) -> list[EpisodeEvent]:
    by_player: dict[int, list[dict[str, Any]]] = {}
    for log in logs:
        player_index = int(log["playerIndex"])
        by_player.setdefault(player_index, []).append(log)

    events: list[EpisodeEvent] = []
    for player_index, player_logs in sorted(by_player.items()):
        player = player_names[player_index]
        if len(player_logs) == 1:
            card = _card_label(player_logs[0], card_names)
            events.append(
                EpisodeEvent(
                    kind="Draw",
                    player_index=player_index,
                    text=f"{player}: draw {card}",
                )
            )
            continue

        cards = [_card_label(log, card_names) for log in player_logs]
        if len(player_logs) >= 5 and all("Energy" in card for card in cards[:3]):
            events.append(
                EpisodeEvent(
                    kind="Draw",
                    player_index=player_index,
                    text=f"{player}: draw {len(player_logs)} cards (setup)",
                )
            )
        elif len(player_logs) <= 4:
            events.append(
                EpisodeEvent(
                    kind="Draw",
                    player_index=player_index,
                    text=f"{player}: draw {', '.join(cards)}",
                )
            )
        else:
            preview = ", ".join(cards[:3])
            events.append(
                EpisodeEvent(
                    kind="Draw",
                    player_index=player_index,
                    text=(f"{player}: draw {len(player_logs)} cards ({preview}, ...)"),
                )
            )
    return events


def _format_single_log(
    log: dict[str, Any],
    card_names: dict[int, str],
    player_names: tuple[str, str],
) -> EpisodeEvent | None:
    kind = log.get("type")
    player_index = log.get("playerIndex")
    player = (
        player_names[player_index]
        if player_index is not None and player_index < len(player_names)
        else f"P{player_index}"
    )

    if kind == "HasBasicPokemon":
        has_basic = log.get("hasBasicPokemon")
        if has_basic is False:
            return EpisodeEvent(
                kind=kind,
                player_index=player_index,
                text=f"{player}: no basic Pokémon in opening hand (mulligan)",
            )
        return None

    if kind == "Shuffle":
        return EpisodeEvent(
            kind=kind,
            player_index=player_index,
            text=f"{player}: shuffle deck",
        )

    if kind == "TurnStart":
        return EpisodeEvent(
            kind=kind,
            player_index=player_index,
            text=f"{player}: turn start",
        )

    if kind == "TurnEnd":
        return EpisodeEvent(
            kind=kind,
            player_index=player_index,
            text=f"{player}: turn end",
        )

    if kind == "Play":
        return EpisodeEvent(
            kind=kind,
            player_index=player_index,
            text=f"{player}: play {_card_label(log, card_names)}",
        )

    if kind == "Attach":
        target = _target_card_label(log, card_names, prefix="cardIdTarget")
        return EpisodeEvent(
            kind=kind,
            player_index=player_index,
            text=f"{player}: attach {_card_label(log, card_names)} -> {target}",
        )

    if kind == "Attack":
        attack_id = log.get("attackId")
        return EpisodeEvent(
            kind=kind,
            player_index=player_index,
            text=(
                f"{player}: {_card_label(log, card_names)} attacks "
                f"(attackId={attack_id})"
            ),
        )

    if kind == "HpChange":
        value = int(log.get("value") or 0)
        sign = "+" if value > 0 else ""
        return EpisodeEvent(
            kind=kind,
            player_index=player_index,
            text=(f"{player}: {_card_label(log, card_names)} HP {sign}{value}"),
        )

    if kind == "Evolve":
        return EpisodeEvent(
            kind=kind,
            player_index=player_index,
            text=(
                f"{player}: evolve {_target_card_label(log, card_names)} "
                f"into {_card_label(log, card_names)}"
            ),
        )

    if kind == "Result":
        winner = log.get("result")
        reason = RESULT_REASONS.get(int(log.get("reason") or 0), "unknown")
        if winner in (0, 1):
            winner_name = player_names[winner]
            text = f"Game over: {winner_name} wins ({reason})"
        else:
            text = f"Game over: draw ({reason})"
        return EpisodeEvent(kind=kind, player_index=winner, text=text)

    if kind == "MoveCard":
        to_area = int(log.get("toArea") or 0)
        from_area = int(log.get("fromArea") or 0)
        if to_area == 6 and from_area == 1:
            return None
        if from_area == 2 and to_area in {4, 5}:
            area = AREA_NAMES.get(to_area, str(to_area))
            return EpisodeEvent(
                kind=kind,
                player_index=player_index,
                text=f"{player}: put {_card_label(log, card_names)} on {area}",
            )
        if from_area == 2 and to_area == 3:
            return EpisodeEvent(
                kind=kind,
                player_index=player_index,
                text=f"{player}: discard {_card_label(log, card_names)}",
            )
        return None

    if kind == "Coin":
        side = "heads" if log.get("head") else "tails"
        return EpisodeEvent(
            kind=kind,
            player_index=player_index,
            text=f"{player}: coin flip -> {side}",
        )

    return None


def _card_label(log: dict[str, Any], card_names: dict[int, str]) -> str:
    card_id = log.get("cardId")
    if card_id is None:
        return "?"
    return CardRef(
        card_id=int(card_id),
        serial=log.get("serial"),
        name=card_names.get(int(card_id)),
    ).label(card_names)


def _target_card_label(
    log: dict[str, Any],
    card_names: dict[int, str],
    *,
    prefix: str = "cardIdTarget",
) -> str:
    card_id = log.get(prefix)
    if card_id is None:
        return "?"
    serial_key = "serialTarget" if prefix.endswith("Target") else "serial"
    return CardRef(
        card_id=int(card_id),
        serial=log.get(serial_key),
        name=card_names.get(int(card_id)),
    ).label(card_names)


def _format_pokemon_list(cards: Any) -> list[str]:
    if not isinstance(cards, list) or not cards:
        return []
    parts: list[str] = []
    for card in cards:
        if not card:
            continue
        name = card.get("name") or f"card#{card.get('id', '?')}"
        hp = card.get("hp")
        max_hp = card.get("maxHp")
        energy_count = len(card.get("energyCards") or card.get("energies") or [])
        hp_text = f"{hp}/{max_hp}" if hp is not None and max_hp is not None else "?"
        parts.append(f"{name}({hp_text},e{energy_count})")
    return parts


def _format_card_list(cards: list[Any]) -> list[str]:
    labels: list[str] = []
    for card in cards:
        if not card:
            continue
        labels.append(card.get("name") or f"card#{card.get('id', '?')}")
    return labels


def _prize_remaining(prize_cards: Any) -> str:
    if not isinstance(prize_cards, list):
        return "?"
    remaining = sum(1 for card in prize_cards if card)
    return str(remaining)
