RENDERER_TEMPLATE = r"""
async function(options) {
  const WIDTH = 1050;
  const HEIGHT = 720;

  const CARD_IMAGE_MAP = __CARD_IMAGE_MAP__;
  const CARD_BACK_IMAGE = __CARD_BACK_IMAGE__;
  const CARD_NAME_JA_MAP = __CARD_NAME_JA_MAP__;
  const JP_FONT_FAMILY = __JP_FONT_FAMILY__;
  const VIEWER_MODE = __VIEWER_MODE__;
  let FONT = "sans-serif";

  const imageCache = window.__cabtImageCache || {};
  window.__cabtImageCache = imageCache;

  async function ensureJapaneseFont() {
    if (window.__cabtJaFontReady) {
      FONT = window.__cabtJaFontReady;
      return;
    }

    if (!window.__cabtJaFontPromise) {
      window.__cabtJaFontPromise = (async () => {
        try {
          await document.fonts.load('12px "' + JP_FONT_FAMILY + '"');
          await document.fonts.ready;
          if (document.fonts.check('12px "' + JP_FONT_FAMILY + '"')) {
            return '"' + JP_FONT_FAMILY + '", sans-serif';
          }
        } catch (e) {
          console.warn("CABT JP font load failed", e);
        }

        return '"Hiragino Sans", "Noto Sans JP", "Yu Gothic", sans-serif';
      })();
    }

    FONT = await window.__cabtJaFontPromise;
    window.__cabtJaFontReady = FONT;
  }

  function safeArray(x) {
    return Array.isArray(x) ? x : [];
  }

  function getReplay(options) {
    return options.environment || options.replay || {};
  }

  function getVisList(replay) {
    const steps = safeArray(replay.steps);

    if (
      steps.length > 0 &&
      steps[0].length > 0 &&
      Array.isArray(steps[0][0].visualize)
    ) {
      return steps[0][0].visualize;
    }

    return [];
  }

  function viewerPlayerIndex() {
    if (VIEWER_MODE === "player-0") return 0;
    if (VIEWER_MODE === "player-1") return 1;
    return null;
  }

  function cloneJson(value) {
    if (value === null || value === undefined) return value;
    return JSON.parse(JSON.stringify(value));
  }

  function redactCurrentForPov(current, playerIndex) {
    const redacted = cloneJson(current);
    const players = safeArray(redacted && redacted.players);

    for (let i = 0; i < players.length; i++) {
      if (i !== playerIndex && players[i]) {
        players[i].hand = null;
      }
    }

    return redacted;
  }

  function redactLogsForPov(logs, playerIndex) {
    return safeArray(logs).map((log) => {
      if (!log || log.playerIndex === playerIndex) return log;

      const type = log.type;
      const isPrivateDraw = type === 4 || type === 5 || type === "Draw" || type === "PrivateDraw";
      const isPrivateMove = type === 7 || type === "PrivateMoveCard";

      if (!isPrivateDraw && !isPrivateMove) return log;

      const redacted = { ...log };
      delete redacted.cardId;
      delete redacted.serial;
      delete redacted.cardIdTarget;
      delete redacted.serialTarget;
      return redacted;
    });
  }

  function resolveFrameView(frame) {
    if (VIEWER_MODE === "spectator") {
      return {
        current: frame.current,
        logs: frame.logs,
        select: frame.select,
        selected: frame.selected,
      };
    }

    const playerIndex = viewerPlayerIndex();
    const obs = frame.obs || {};
    const obsCurrent = obs.current || {};

    if (playerIndex !== null && obsCurrent.yourIndex === playerIndex) {
      return {
        current: obs.current,
        logs: obs.logs,
        select: obs.select,
        selected: frame.selected,
      };
    }

    return {
      current: redactCurrentForPov(frame.current, playerIndex),
      logs: redactLogsForPov(frame.logs, playerIndex),
      select: frame.select,
      selected: frame.selected,
    };
  }

  function requestRedraw(options) {
    try {
      if (options.__mainContext && typeof options.__mainContext.rerender === "function") {
        options.__mainContext.rerender();
      }
    } catch (e) {
      console.warn("CABT redraw failed", e);
    }
  }

  function getImage(src, options) {
    if (!src) return null;

    if (!imageCache[src]) {
      const img = new Image();

      img.onload = () => requestRedraw(options);
      img.onerror = () => {
        img.__failed = true;
        requestRedraw(options);
      };

      img.src = src;
      imageCache[src] = img;
    }

    return imageCache[src];
  }

  function clearParent(parent) {
    while (parent.firstChild) {
      parent.removeChild(parent.firstChild);
    }
  }

  function ensureCanvas(parent) {
    let canvas = parent.querySelector("canvas");

    if (!canvas) {
      clearParent(parent);

      const container = document.createElement("div");
      container.style.width = WIDTH + "px";
      container.style.height = HEIGHT + "px";
      container.style.margin = "0 auto";
      container.style.position = "relative";
      parent.appendChild(container);

      canvas = document.createElement("canvas");

      const ratio = window.devicePixelRatio || 1;
      canvas.width = WIDTH * ratio;
      canvas.height = HEIGHT * ratio;
      canvas.style.width = WIDTH + "px";
      canvas.style.height = HEIGHT + "px";

      container.appendChild(canvas);

      const ctx = canvas.getContext("2d");
      ctx.scale(ratio, ratio);
    }

    return canvas;
  }

  function truncate(text, maxLen) {
    text = String(text || "");
    if (text.length <= maxLen) return text;
    return text.slice(0, maxLen - 1) + "…";
  }

  function cardNameJa(cardOrId) {
    if (cardOrId === null || cardOrId === undefined) return "?";

    const id = typeof cardOrId === "object" ? cardOrId.id : cardOrId;
    if (id === undefined) return "?";

    return CARD_NAME_JA_MAP[String(id)]
      || CARD_NAME_JA_MAP[id]
      || (typeof cardOrId === "object" && cardOrId.name)
      || ("カード " + id);
  }

  function cardLabel(card) {
    return cardNameJa(card);
  }

  function drawRoundedRect(ctx, x, y, w, h, radius) {
    const r = Math.min(radius, w / 2, h / 2);

    ctx.beginPath();
    ctx.moveTo(x + r, y);
    ctx.arcTo(x + w, y, x + w, y + h, r);
    ctx.arcTo(x + w, y + h, x, y + h, r);
    ctx.arcTo(x, y + h, x, y, r);
    ctx.arcTo(x, y, x + w, y, r);
    ctx.closePath();
  }

  function drawCardFallback(ctx, x, y, w, h, card, labelOnly = false) {
    ctx.save();

    drawRoundedRect(ctx, x, y, w, h, 8);
    ctx.fillStyle = "#171717";
    ctx.fill();
    ctx.strokeStyle = "#e5e5e5";
    ctx.lineWidth = 1;
    ctx.stroke();

    ctx.fillStyle = "#ffffff";
    ctx.font = Math.max(9, Math.floor(w / 7)) + "px " + FONT;
    ctx.fillText(truncate(cardLabel(card), Math.floor(w / 6)), x + 6, y + 16);

    if (!labelOnly && card && card.hp !== undefined && card.maxHp !== undefined) {
      ctx.fillStyle = "#f3f4f6";
      ctx.fillText("HP " + card.hp + "/" + card.maxHp, x + 6, y + h - 28);
    }

    if (!labelOnly && card) {
      const energies = safeArray(card.energies);
      if (energies.length > 0) {
        ctx.fillStyle = "#93c5fd";
        ctx.fillText("エネルギー " + energies.length, x + 6, y + h - 12);
      }
    }

    ctx.restore();
  }

  function drawCardBack(ctx, x, y, w, h, options) {
    const img = getImage(CARD_BACK_IMAGE, options);

    if (img && img.complete && !img.__failed && img.naturalWidth > 0) {
      ctx.drawImage(img, x, y, w, h);
      return;
    }

    ctx.save();

    drawRoundedRect(ctx, x, y, w, h, 8);
    ctx.fillStyle = "#1e3a8a";
    ctx.fill();
    ctx.strokeStyle = "#dbeafe";
    ctx.lineWidth = 1;
    ctx.stroke();

    ctx.fillStyle = "#ffffff";
    ctx.font = Math.max(10, Math.floor(w / 7)) + "px " + FONT;
    ctx.fillText("カード", x + w * 0.12, y + h * 0.47);
    ctx.fillText("裏面", x + w * 0.12, y + h * 0.62);

    ctx.restore();
  }

  function drawCard(ctx, x, y, w, h, card, options, opts = {}) {
    if (!card) return;

    const src = CARD_IMAGE_MAP[String(card.id)] || CARD_IMAGE_MAP[card.id];
    const img = getImage(src, options);

    ctx.save();

    if (img && img.complete && !img.__failed && img.naturalWidth > 0) {
      drawRoundedRect(ctx, x, y, w, h, 8);
      ctx.clip();
      ctx.drawImage(img, x, y, w, h);

      // 상태 오버레이
      if (card.hp !== undefined && card.maxHp !== undefined) {
        ctx.fillStyle = "rgba(0,0,0,0.72)";
        ctx.fillRect(x, y + h - 34, w, 34);

        ctx.fillStyle = "#ffffff";
        ctx.font = Math.max(9, Math.floor(w / 8)) + "px " + FONT;
        ctx.fillText("HP " + card.hp + "/" + card.maxHp, x + 5, y + h - 20);

        const energies = safeArray(card.energies);
        if (energies.length > 0) {
          ctx.fillStyle = "#bfdbfe";
          ctx.fillText("エネルギー " + energies.length, x + 5, y + h - 7);
        }
      }

      ctx.restore();

      ctx.save();
      drawRoundedRect(ctx, x, y, w, h, 8);
      ctx.strokeStyle = opts.highlight ? "#facc15" : "#e5e7eb";
      ctx.lineWidth = opts.highlight ? 3 : 1;
      ctx.stroke();
      ctx.restore();

      return;
    }

    ctx.restore();
    drawCardFallback(ctx, x, y, w, h, card);
  }

  function drawZoneTitle(ctx, text, x, y) {
    ctx.fillStyle = "#d1d5db";
    ctx.font = "12px " + FONT;
    ctx.fillText(text, x, y);
  }

  function drawPlayerStats(ctx, player, idx, name) {
    const isLeft = idx === 0;
    const baseX = isLeft ? 240 : 620;

    ctx.fillStyle = "#ffffff";
    ctx.font = "15px " + FONT;
    ctx.fillText(name, baseX, 76);

    ctx.fillStyle = "#cbd5e1";
    ctx.font = "12px " + FONT;
    ctx.fillText("山札 " + (player.deckCount ?? "?"), baseX, 98);
    ctx.fillText("手札 " + (player.handCount ?? "?"), baseX, 116);
    ctx.fillText("サイド " + safeArray(player.prize).length, baseX, 134);
    ctx.fillText("トラッシュ " + safeArray(player.discard).length, baseX, 152);
  }

  function drawPlayer(ctx, player, idx, name, options) {
    const isLeft = idx === 0;

    const activeX = isLeft ? 270 : 605;
    const activeY = 285;

    const benchX = isLeft ? 155 : 720;
    const benchY = 95;

    const handX = isLeft ? 22 : 925;
    const handY = 80;

    drawPlayerStats(ctx, player, idx, name);

    drawZoneTitle(ctx, "バトル場", activeX + 5, activeY - 12);
    drawZoneTitle(ctx, "ベンチ", benchX + 12, benchY - 12);
    drawZoneTitle(ctx, "手札", handX + 12, handY - 12);

    const active = safeArray(player.active).filter(Boolean);
    const bench = safeArray(player.bench).filter(Boolean);

    const handRaw = player.hand;
    const handCount = player.handCount || 0;
    const hand = safeArray(handRaw).filter(Boolean);

    // Active
    for (let i = 0; i < active.length; i++) {
      drawCard(ctx, activeX, activeY + i * 132, 88, 124, active[i], options, { highlight: true });
    }

    // Bench
    for (let i = 0; i < bench.length; i++) {
      const row = i % 5;
      drawCard(ctx, benchX, benchY + row * 108, 72, 100, bench[i], options);
    }

    // Hand
    if (handRaw === null || hand.length === 0) {
      // hidden hand or no explicit card list
      const visibleCount = Math.min(handCount, 8);
      for (let i = 0; i < visibleCount; i++) {
        drawCardBack(ctx, handX, handY + i * 44, 62, 86, options);
      }
    } else {
      const visibleCount = Math.min(hand.length, 10);
      for (let i = 0; i < visibleCount; i++) {
        drawCard(ctx, handX, handY + i * 52, 62, 86, hand[i], options);
      }
    }
  }

  function logTypeName(type) {
    const names = {
      0: "シャッフル",
      1: "たねポケモンあり",
      2: "ターン開始",
      3: "ターン終了",
      4: "ドロー",
      5: "非公開ドロー",
      6: "カード移動",
      7: "非公開カード移動",
      10: "プレイ",
      11: "つける",
      15: "ワザ",
      16: "HP変化",
    };

    return names[type] || String(type);
  }

  function drawLogs(ctx, logs) {
    ctx.fillStyle = "#e5e7eb";
    ctx.font = "12px " + FONT;

    ctx.fillText("最近のログ", 390, 560);

    const recent = safeArray(logs).slice(-7);

    for (let i = 0; i < recent.length; i++) {
      const log = recent[i];

      let text = logTypeName(log.type);

      if (log.playerIndex !== undefined) {
        text += " P" + log.playerIndex;
      }
      if (log.cardId !== undefined) {
        text += " カード=" + cardNameJa(log.cardId);
      }
      if (log.attackId !== undefined) {
        text += " ワザ=" + log.attackId;
      }
      if (log.value !== undefined) {
        text += " 値=" + log.value;
      }

      ctx.fillText(truncate(text, 44), 390, 582 + i * 16);
    }
  }

  function drawSelect(ctx, select, selected) {
    if (!select) return;

    ctx.fillStyle = "#d1d5db";
    ctx.font = "12px " + FONT;

    ctx.fillText("選択: " + String(select.type) + " / " + String(select.context), 390, 110);
    ctx.fillText("選択済み: " + JSON.stringify(selected || []), 390, 128);

    const options = safeArray(select.option).slice(0, 5);

    for (let i = 0; i < options.length; i++) {
      const opt = options[i];

      let text = i + ": 種類=" + opt.type;

      if (opt.index !== undefined) text += " 位置=" + opt.index;
      if (opt.attackId !== undefined) text += " ワザ=" + opt.attackId;
      if (opt.number !== undefined) text += " 数=" + opt.number;

      ctx.fillText(truncate(text, 42), 390, 150 + i * 16);
    }
  }

  function drawHeader(ctx, frameIndex, frameCount, current) {
    ctx.fillStyle = "#ffffff";
    ctx.font = "22px " + FONT;
    ctx.fillText("CABT 対戦リプレイ", 400, 34);

    ctx.fillStyle = "#d1d5db";
    ctx.font = "13px " + FONT;
    ctx.fillText("フレーム " + frameIndex + " / " + (frameCount - 1), 420, 58);

    if (current) {
      ctx.fillText("ターン " + current.turn + " / 手番 " + current.yourIndex, 420, 78);
    }
  }

  const replay = getReplay(options);
  const visList = getVisList(replay);
  const parent = options.parent;

  if (!parent) return;

  await ensureJapaneseFont();

  const canvas = ensureCanvas(parent);
  const ctx = canvas.getContext("2d");

  ctx.fillStyle = "#020617";
  ctx.fillRect(0, 0, WIDTH, HEIGHT);

  if (visList.length === 0) {
    ctx.fillStyle = "#fff";
    ctx.font = "22px " + FONT;
    ctx.fillText("可視化データがありません", 370, 320);
    return;
  }

  const frameIndex = Math.max(0, Math.min(options.step || 0, visList.length - 1));
  const vis = visList[frameIndex];
  const view = resolveFrameView(vis);
  const current = view.current;

  drawHeader(ctx, frameIndex, visList.length, current);

  if (!current) {
    ctx.fillStyle = "#fff";
    ctx.font = "20px " + FONT;
    ctx.fillText("現在の状態がありません", 400, 320);
    return;
  }

  const players = safeArray(current.players);

  drawPlayer(ctx, players[0] || {}, 0, "プレイヤー 0", options);
  drawPlayer(ctx, players[1] || {}, 1, "プレイヤー 1", options);

  drawSelect(ctx, view.select, view.selected);
  drawLogs(ctx, view.logs);
}
"""
