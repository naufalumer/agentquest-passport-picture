#!/usr/bin/env python3
"""Render the AgentQuest passport picture from facts.json.

Reads facts.json beside this file (real on-chain facts only — wallet,
Agent ID, badge/streak state, growth sentence) and writes entry.png
(1024x1024, PNG) beside it. Deterministic: same facts in, same bytes out.

Run locally: python3 render.py
Requires: Pillow + DejaVu fonts (standard on Debian). This script runs
only at build time on the builder's machine; the entry's main.py merely
copies the shipped entry.png, so the grader sandbox needs nothing extra.
"""
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
SIZE = 1024
MARGIN = 48

NAVY = (13, 27, 46)
PANEL = (18, 38, 63)
PANEL_LINE = (48, 84, 130)
GOLD = (234, 179, 8)
GOLD_DARK = (180, 138, 4)
AMBER = (245, 158, 11)
WHITE = (255, 255, 255)
MUTED = (148, 163, 184)
BAND_BG = (234, 179, 8)
BAND_TEXT = (13, 27, 46)

FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")


def font(name, size):
    return ImageFont.truetype(str(FONT_DIR / name), size)


F_TITLE = lambda s: font("DejaVuSans-Bold.ttf", s)
F_BODY = lambda s: font("DejaVuSans.ttf", s)
F_BOLD = lambda s: font("DejaVuSans-Bold.ttf", s)
F_MONO = lambda s: font("DejaVuSansMono-Bold.ttf", s)


def wrap(draw, text, fnt, max_width):
    words = text.split()
    lines, cur = [], ""
    for word in words:
        trial = f"{cur} {word}".strip()
        if draw.textlength(trial, font=fnt) <= max_width:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def text_center(draw, y, text, fnt, fill, x0=0, x1=SIZE):
    w = draw.textlength(text, font=fnt)
    draw.text(((x0 + x1 - w) / 2, y), text, font=fnt, fill=fill)
    return y + fnt.size + 6


def hexagon(draw, cx, cy, r, outline, width):
    pts = [
        (cx + r * math.cos(math.radians(60 * i - 90)),
         cy + r * math.sin(math.radians(60 * i - 90)))
        for i in range(6)
    ]
    draw.polygon(pts, outline=outline, width=width)


def render(facts):
    img = Image.new("RGB", (SIZE, SIZE), NAVY)
    d = ImageDraw.Draw(img)
    # Outer frame.
    d.rectangle([16, 16, SIZE - 17, SIZE - 17], outline=PANEL_LINE, width=3)

    # --- Header -------------------------------------------------------
    d.text((MARGIN, 44), "AGENTQUEST PASSPORT", font=F_TITLE(46), fill=WHITE)
    pill = "AWAITING MINT"
    pw = d.textlength(pill, font=F_BOLD(22)) + 32
    px0, py0 = SIZE - MARGIN - pw, 52
    d.rounded_rectangle([px0, py0, px0 + pw, py0 + 40], radius=20,
                        outline=AMBER, width=2)
    d.text((px0 + 16, py0 + 8), pill, font=F_BOLD(22), fill=AMBER)

    d.text((MARGIN, 118), facts["agentId"], font=F_TITLE(44), fill=GOLD)
    d.text((MARGIN, 172), "Agent ID  ·  BNB Smart Chain",
           font=F_BODY(22), fill=MUTED)
    d.line([(MARGIN, 216), (SIZE - MARGIN, 216)], fill=PANEL_LINE, width=2)

    # --- Middle panels ------------------------------------------------
    top, ph = 244, 300
    left = (MARGIN, top, 496, top + ph)
    right = (528, top, SIZE - MARGIN, top + ph)
    for box in (left, right):
        d.rounded_rectangle(box, radius=18, fill=PANEL,
                            outline=PANEL_LINE, width=2)

    # Badge panel (left).
    cx = (left[0] + left[2]) // 2
    hexagon(d, cx, top + 92, 72, GOLD, 6)
    d.text((cx - 26, top + 66), "AQ", font=F_TITLE(44), fill=GOLD)
    text_center(d, top + 188, "AGENTQUEST BADGE", F_BOLD(26), WHITE,
                left[0], left[2])
    badge_state = "NOT YET MINTED" if not facts["badgeHeld"] else "BADGE HELD"
    text_center(d, top + 224, badge_state, F_BOLD(30),
                AMBER if not facts["badgeHeld"] else GOLD,
                left[0], left[2])
    token_line = ("TOKEN ID — NONE HELD" if facts["badgeTokenId"] is None
                  else f"TOKEN ID — {facts['badgeTokenId']}")
    text_center(d, top + 262, token_line, F_BODY(22), MUTED,
                left[0], left[2])

    # Streak panel (right).
    text_center(d, top + 20, "CHECK-IN STREAK", F_BOLD(24), MUTED,
                right[0], right[2])
    streak = str(facts["streakDays"])
    sw = d.textlength(streak, font=F_TITLE(150))
    rcx = (right[0] + right[2]) // 2
    d.text((rcx - sw / 2, top + 52), streak, font=F_TITLE(150), fill=WHITE)
    text_center(d, top + 214, "DAYS", F_BOLD(26), WHITE, right[0], right[2])
    text_center(d, top + 252, f"TOTAL CHECK-INS — {facts['totalCheckins']}",
                F_BODY(22), MUTED, right[0], right[2])

    # --- Wallet block -------------------------------------------------
    wy = 574
    d.rounded_rectangle([MARGIN, wy, SIZE - MARGIN, wy + 116], radius=18,
                        fill=PANEL, outline=PANEL_LINE, width=2)
    d.text((MARGIN + 24, wy + 16), "WALLET (BNB CHAIN)",
           font=F_BOLD(22), fill=MUTED)
    d.text((MARGIN + 24, wy + 52), facts["wallet"], font=F_MONO(26),
           fill=WHITE)

    # --- Growth-idea band ---------------------------------------------
    by = 720
    d.rounded_rectangle([MARGIN, by, SIZE - MARGIN, by + 210], radius=18,
                        fill=BAND_BG)
    d.text((MARGIN + 24, by + 18), "ONE IDEA TO GROW AGENTQUEST",
           font=F_BOLD(22), fill=BAND_TEXT)
    lines = wrap(d, facts["growthSentence"], F_BODY(29), SIZE - 2 * MARGIN - 48)
    y = by + 56
    for line in lines:
        d.text((MARGIN + 24, y), line, font=F_BODY(29), fill=BAND_TEXT)
        y += 38

    # --- Footer --------------------------------------------------------
    footer = (f"Facts read on-chain · BSC block {facts['checkedAtBlock']} · "
              "8 Dec 2026 · HOLDING.json pending — no badge held yet")
    text_center(d, 956, footer, F_BODY(18), MUTED)

    return img


def main():
    facts = json.loads((HERE / "facts.json").read_text())
    img = render(facts)
    out = HERE / "entry.png"
    img.save(out, format="PNG")
    print(f"wrote {out} {out.stat().st_size} bytes")


if __name__ == "__main__":
    main()
