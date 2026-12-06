#!/usr/bin/env python3
"""THE SUNDAY GLOBE -- a one-page newspaper front page for Sunday 6 December 2026.

Writes /output/entry.png (1024x1024, <= 1 MiB) using only the Python standard
library: the PNG is encoded by hand (struct + zlib) and every letter is drawn
from a small 5x7 bitmap font embedded below. No network, no files read.

Layout (variant A, chosen over two alternatives -- see NOTES in the layout
section): a full-width masthead, one big lead story across the top with its
own scene, then a 2x2 grid of equally strong supporting stories, then an
"ALSO TODAY" strip of two one-line briefs, then a footer. Every story names
its source and the date 6 December 2026.
"""

import hashlib
import os
import struct
import zlib

W, H = 1024, 1024

PAPER = (252, 250, 244)
INK = (22, 22, 22)
RED = (176, 30, 30)
BLUE = (28, 58, 108)
GREY = (112, 110, 102)
LIGHT = (233, 229, 219)
SKY = (183, 205, 224)
NAVY = (18, 28, 52)
ORANGE = (214, 96, 24)
GOLD = (198, 158, 48)

# ---------------------------------------------------------------------------
# 5x7 bitmap font. Each glyph is 7 rows of 5 characters ('#' = ink).
# ---------------------------------------------------------------------------
FONT = {
    "A": (" ### ", "#   #", "#   #", "#####", "#   #", "#   #", "#   #"),
    "B": ("#### ", "#   #", "#   #", "#### ", "#   #", "#   #", "#### "),
    "C": (" ####", "#    ", "#    ", "#    ", "#    ", "#    ", " ####"),
    "D": ("#### ", "#   #", "#   #", "#   #", "#   #", "#   #", "#### "),
    "E": ("#####", "#    ", "#    ", "#### ", "#    ", "#    ", "#####"),
    "F": ("#####", "#    ", "#    ", "#### ", "#    ", "#    ", "#    "),
    "G": (" ####", "#    ", "#    ", "# ###", "#   #", "#   #", " ### "),
    "H": ("#   #", "#   #", "#   #", "#####", "#   #", "#   #", "#   #"),
    "I": ("#####", "  #  ", "  #  ", "  #  ", "  #  ", "  #  ", "#####"),
    "J": ("  ###", "   # ", "   # ", "   # ", "   # ", "#  # ", " ##  "),
    "K": ("#   #", "#  # ", "# #  ", "##   ", "# #  ", "#  # ", "#   #"),
    "L": ("#    ", "#    ", "#    ", "#    ", "#    ", "#    ", "#####"),
    "M": ("#   #", "## ##", "# # #", "# # #", "#   #", "#   #", "#   #"),
    "N": ("#   #", "##  #", "##  #", "# # #", "#  ##", "#  ##", "#   #"),
    "O": (" ### ", "#   #", "#   #", "#   #", "#   #", "#   #", " ### "),
    "P": ("#### ", "#   #", "#   #", "#### ", "#    ", "#    ", "#    "),
    "Q": (" ### ", "#   #", "#   #", "#   #", "# # #", "#  # ", " ## #"),
    "R": ("#### ", "#   #", "#   #", "#### ", "# #  ", "#  # ", "#   #"),
    "S": (" ####", "#    ", "#    ", " ### ", "    #", "    #", "#### "),
    "T": ("#####", "  #  ", "  #  ", "  #  ", "  #  ", "  #  ", "  #  "),
    "U": ("#   #", "#   #", "#   #", "#   #", "#   #", "#   #", " ### "),
    "V": ("#   #", "#   #", "#   #", "#   #", "#   #", " # # ", "  #  "),
    "W": ("#   #", "#   #", "#   #", "# # #", "# # #", "## ##", "#   #"),
    "X": ("#   #", "#   #", " # # ", "  #  ", " # # ", "#   #", "#   #"),
    "Y": ("#   #", "#   #", " # # ", "  #  ", "  #  ", "  #  ", "  #  "),
    "Z": ("#####", "    #", "   # ", "  #  ", " #   ", "#    ", "#####"),
    "0": (" ### ", "#  ##", "# # #", "##  #", "#   #", "#   #", " ### "),
    "1": ("  #  ", " ##  ", "  #  ", "  #  ", "  #  ", "  #  ", " ### "),
    "2": (" ### ", "#   #", "    #", "   # ", "  #  ", " #   ", "#####"),
    "3": ("#### ", "    #", "    #", " ### ", "    #", "    #", "#### "),
    "4": ("   # ", "  ## ", " # # ", "#  # ", "#####", "   # ", "   # "),
    "5": ("#####", "#    ", "#### ", "    #", "    #", "#   #", " ### "),
    "6": (" ### ", "#    ", "#    ", "#### ", "#   #", "#   #", " ### "),
    "7": ("#####", "    #", "   # ", "  #  ", "  #  ", "  #  ", "  #  "),
    "8": (" ### ", "#   #", "#   #", " ### ", "#   #", "#   #", " ### "),
    "9": (" ### ", "#   #", "#   #", " ####", "    #", "    #", " ### "),
}

FONT.update({
    "a": ("     ", "     ", " ### ", "    #", " ####", "#   #", " ####"),
    "b": ("#    ", "#    ", "#### ", "#   #", "#   #", "#   #", "#### "),
    "c": ("     ", "     ", " ####", "#    ", "#    ", "#    ", " ####"),
    "d": ("    #", "    #", " ####", "#   #", "#   #", "#   #", " ####"),
    "e": ("     ", "     ", " ### ", "#   #", "#####", "#    ", " ### "),
    "f": ("  ## ", " #  #", " #   ", "###  ", " #   ", " #   ", " #   "),
    "g": ("     ", "     ", " ####", "#   #", "#   #", " ####", "    #"),
    "h": ("#    ", "#    ", "#### ", "#   #", "#   #", "#   #", "#   #"),
    "i": ("  #  ", "     ", " ##  ", "  #  ", "  #  ", "  #  ", " ### "),
    "j": ("   # ", "     ", "  ## ", "   # ", "   # ", "   # ", "   # "),
    "k": ("#    ", "#    ", "# #  ", "# #  ", "##   ", "# #  ", "#  # "),
    "l": (" ##  ", "  #  ", "  #  ", "  #  ", "  #  ", "  #  ", " ### "),
    "m": ("     ", "     ", "## # ", "# # #", "# # #", "# # #", "# # #"),
    "n": ("     ", "     ", "#### ", "#   #", "#   #", "#   #", "#   #"),
    "o": ("     ", "     ", " ### ", "#   #", "#   #", "#   #", " ### "),
    "p": ("     ", "     ", "#### ", "#   #", "#   #", "#### ", "#    "),
    "q": ("     ", "     ", " ####", "#   #", "#   #", " ####", "    #"),
    "r": ("     ", "     ", "# ## ", "##  #", "#    ", "#    ", "#    "),
    "s": ("     ", "     ", " ####", "#    ", " ### ", "    #", "#### "),
    "t": (" #   ", " #   ", "###  ", " #   ", " #   ", " #  #", "  ## "),
    "u": ("     ", "     ", "#   #", "#   #", "#   #", "#   #", " ####"),
    "v": ("     ", "     ", "#   #", "#   #", "#   #", " # # ", "  #  "),
    "w": ("     ", "     ", "#   #", "# # #", "# # #", "## ##", "#   #"),
    "x": ("     ", "     ", "#   #", " # # ", "  #  ", " # # ", "#   #"),
    "y": ("     ", "     ", "#   #", "#   #", "#   #", " ####", "    #"),
    "z": ("     ", "     ", "#####", "   # ", "  #  ", " #   ", "#####"),
    " ": ("     ", "     ", "     ", "     ", "     ", "     ", "     "),
    ".": ("     ", "     ", "     ", "     ", "     ", " ##  ", " ##  "),
    ",": ("     ", "     ", "     ", "     ", " ##  ", " ##  ", " #   "),
    ":": ("     ", " ##  ", " ##  ", "     ", " ##  ", " ##  ", "     "),
    ";": ("     ", " ##  ", " ##  ", "     ", " ##  ", " ##  ", " #   "),
    "!": ("  #  ", "  #  ", "  #  ", "  #  ", "  #  ", "     ", "  #  "),
    "?": (" ### ", "#   #", "    #", "   # ", "  #  ", "     ", "  #  "),
    "-": ("     ", "     ", "     ", " ### ", "     ", "     ", "     "),
    "(": ("   # ", "  #  ", "  #  ", "  #  ", "  #  ", "  #  ", "   # "),
    ")": (" #   ", "  #  ", "  #  ", "  #  ", "  #  ", "  #  ", " #   "),
    "/": ("    #", "    #", "   # ", "  #  ", " #   ", "#    ", "#    "),
    "&": (" ##  ", "#  # ", "# #  ", " #   ", "# # #", "#  # ", " ## #"),
    "%": ("##  #", "## # ", "   # ", "  #  ", " #   ", "# ## ", "#  ##"),
    "+": ("     ", "  #  ", "  #  ", " ### ", "  #  ", "  #  ", "     "),
    "=": ("     ", "     ", " ### ", "     ", " ### ", "     ", "     "),
    "'": ("  #  ", "  #  ", " #   ", "     ", "     ", "     ", "     "),
    '"': (" # # ", " # # ", " # # ", "     ", "     ", "     ", "     "),
    "$": ("  #  ", " ####", "# # #", " ### ", "  # #", "#### ", "  #  "),
    "#": (" # # ", " # # ", "#####", " # # ", "#####", " # # ", " # # "),
})


# ---------------------------------------------------------------------------
# Canvas: an RGB pixel buffer with tiny drawing primitives.
# ---------------------------------------------------------------------------
class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)
        self.fill_rect(0, 0, w, h, bg)

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = c

    def fill_rect(self, x, y, w, h, c):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.px[i], self.px[i + 1], self.px[i + 2] = c

    def hline(self, x, y, w, c, t=1):
        self.fill_rect(x, y, w, t, c)

    def vline(self, x, y, h, c, t=1):
        self.fill_rect(x, y, t, h, c)

    def rect(self, x, y, w, h, c, t=1):
        self.hline(x, y, w, c, t)
        self.hline(x, y + h - t, w, c, t)
        self.vline(x, y, h, c, t)
        self.vline(x + w - t, y, h, c, t)

    def line(self, x0, y0, x1, y1, c):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        while True:
            self.set(x0, y0, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, c, fill=True):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                d = (xx - cx) ** 2 + (yy - cy) ** 2
                if fill:
                    if d <= r * r:
                        self.set(xx, yy, c)
                elif abs(d - r * r) <= r:
                    self.set(xx, yy, c)

    def ellipse(self, cx, cy, rx, ry, c):
        for yy in range(cy - ry, cy + ry + 1):
            for xx in range(cx - rx, cx + rx + 1):
                if ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1:
                    self.set(xx, yy, c)

    def triangle(self, x0, y0, x1, y1, x2, y2, c):
        min_y, max_y = min(y0, y1, y2), max(y0, y1, y2)
        for yy in range(min_y, max_y + 1):
            xs = []
            for (ax, ay, bx, by) in ((x0, y0, x1, y1), (x1, y1, x2, y2), (x2, y2, x0, y0)):
                if ay == by:
                    continue
                if min(ay, by) <= yy < max(ay, by):
                    xs.append(ax + (yy - ay) * (bx - ax) / (by - ay))
            if len(xs) >= 2:
                for xx in range(int(min(xs)), int(max(xs)) + 1):
                    self.set(xx, yy, c)

    # -- text ---------------------------------------------------------------
    def text_width(self, s, scale):
        return len(s) * 6 * scale - scale

    def draw_text(self, x, y, s, scale, c):
        cx = x
        for ch in s:
            g = FONT.get(ch)
            if g is None:
                ch = "?"
                g = FONT["?"]
            for r in range(7):
                row = g[r]
                for col in range(5):
                    if row[col] == "#":
                        self.fill_rect(cx + col * scale, y + r * scale, scale, scale, c)
            cx += 6 * scale
        return cx

    def draw_text_center(self, x, y, w, s, scale, c):
        tw = self.text_width(s, scale)
        return self.draw_text(x + max(0, (w - tw) // 2), y, s, scale, c)

    def wrap(self, s, scale, max_w):
        """Greedy word wrap; returns a list of lines fitting max_w pixels."""
        words, lines, cur = s.split(" "), [], ""
        for wd in words:
            trial = wd if not cur else cur + " " + wd
            if self.text_width(trial, scale) <= max_w or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = wd
        if cur:
            lines.append(cur)
        return lines


# ---------------------------------------------------------------------------
# Scenes: small procedural illustrations, one per story. Each draws inside
# the rectangle (x, y, w, h) and is framed by a thin rule.
# ---------------------------------------------------------------------------
def frame(cv, x, y, w, h):
    cv.rect(x, y, w, h, INK, 1)


def scene_flag(cv, x, y, w, h):
    """Lead scene: a US flag over a military base building at dawn."""
    cv.fill_rect(x, y, w, h, SKY)
    cv.circle(x + w - 46, y + 30, 20, (240, 214, 130))          # low sun
    cv.fill_rect(x, y + h - 46, w, 46, (122, 118, 104))         # ground
    # base building
    cv.fill_rect(x + 14, y + h - 108, 150, 62, (96, 92, 84))
    cv.fill_rect(x + 14, y + h - 108, 150, 8, (70, 66, 60))
    for i in range(4):
        cv.fill_rect(x + 28 + i * 34, y + h - 92, 18, 22, (200, 210, 220))
    cv.fill_rect(x + 78, y + h - 66, 22, 20, (52, 48, 44))
    # fence
    for i in range(9):
        cv.vline(x + 180 + i * 16, y + h - 58, 26, (60, 56, 50), 2)
    cv.hline(x + 180, y + h - 52, 128, (60, 56, 50), 2)
    # flagpole + US flag
    px = x + w - 92
    cv.vline(px, y + 18, h - 66, (40, 40, 40), 3)
    cv.circle(px, y + 16, 4, GOLD)
    fx, fy, fw, fh = px + 3, y + 20, 74, 46
    for i in range(13):
        col = RED if i % 2 == 0 else PAPER
        cv.fill_rect(fx, fy + i * fh // 13, fw, fh // 13 + 1, col)
    cv.fill_rect(fx, fy, fw * 2 // 5, fh * 7 // 13, BLUE)
    for r in range(4):
        for c in range(5):
            cv.set(fx + 4 + c * 5, fy + 3 + r * 4, PAPER)
    frame(cv, x, y, w, h)


def scene_satellite(cv, x, y, w, h):
    """China satellite missile-intercept test: orbit, satellite, arc."""
    cv.fill_rect(x, y, w, h, NAVY)
    for sx, sy in ((12, 14), (40, 30), (88, 10), (120, 26), (20, 52), (150, 44), (66, 40)):
        cv.set(x + sx, y + sy, PAPER)
        cv.set(x + sx + 1, y + sy, PAPER)
    # Earth as a flat band along the bottom of the scene only.
    cv.fill_rect(x, y + h - 26, w, 26, (46, 92, 150))
    # dashed intercept arc: a smooth parabola rising from the ground.
    for t in range(0, 21):
        ax = x + 16 + t * 6
        frac = t / 20.0
        ay = y + h - 30 - int(46 * 4 * frac * (1 - frac))
        if t % 2 == 0:
            cv.fill_rect(ax, ay, 4, 4, GOLD)
    # satellite
    sx, sy = x + w - 62, y + 34
    cv.fill_rect(sx, sy, 30, 16, (190, 196, 204))
    cv.fill_rect(sx - 22, sy + 3, 20, 10, BLUE)
    cv.fill_rect(sx + 32, sy + 3, 20, 10, BLUE)
    cv.line(sx + 15, sy + 16, sx + 15, sy + 24, (190, 196, 204))
    cv.circle(sx + 15, sy + 27, 3, GOLD)
    # rising missile (small, from the ground)
    mx, my = x + 18, y + h - 44
    cv.triangle(mx, my - 12, mx - 5, my + 2, mx + 5, my + 2, (220, 220, 220))
    cv.fill_rect(mx - 1, my + 2, 3, 8, ORANGE)
    frame(cv, x, y, w, h)


def scene_mine(cv, x, y, w, h):
    """Reko Diq mine attack: mountains, terraced open pit, haul truck."""
    cv.fill_rect(x, y, w, h, SKY)
    cv.circle(x + 22, y + 20, 14, (240, 214, 130))
    cv.triangle(x, y + h - 30, x + 60, y + 12, x + 120, y + h - 30, (120, 104, 84))
    cv.triangle(x + 70, y + h - 30, x + 140, y + 26, x + 210, y + h - 30, (96, 84, 68))
    cv.fill_rect(x, y + h - 34, w, 34, (150, 122, 88))         # pit floor
    # terraced pit walls
    cv.fill_rect(x + 30, y + h - 62, 120, 10, (132, 104, 74))
    cv.fill_rect(x + 44, y + h - 50, 92, 10, (118, 92, 64))
    cv.fill_rect(x + 58, y + h - 38, 64, 8, (104, 80, 56))
    # haul truck
    tx, ty = x + w - 62, y + h - 58
    cv.fill_rect(tx, ty, 40, 14, (210, 170, 60))
    cv.fill_rect(tx + 28, ty - 10, 12, 10, (210, 170, 60))
    cv.circle(tx + 10, ty + 15, 5, INK)
    cv.circle(tx + 30, ty + 15, 5, INK)
    # warning burst
    cv.circle(x + 26, y + h - 74, 6, RED)
    frame(cv, x, y, w, h)


def scene_tunnel(cv, x, y, w, h):
    """Fujian tunnel fire: tunnel mouth, road, smoke and glow."""
    cv.fill_rect(x, y, w, h, (64, 62, 58))
    cv.ellipse(x + w // 2, y + h - 6, w // 2 - 8, h - 14, (32, 30, 28))  # bore
    cv.ellipse(x + w // 2, y + h - 6, w // 2 - 22, h - 26, (16, 14, 12))
    cv.fill_rect(x, y + h - 22, w, 22, (88, 86, 80))           # road
    for i in range(5):
        cv.fill_rect(x + 10 + i * 34, y + h - 12, 18, 3, (230, 220, 160))
    # fire glow inside the bore
    cv.circle(x + w // 2, y + h - 40, 18, ORANGE)
    cv.circle(x + w // 2, y + h - 40, 10, (240, 180, 60))
    # truck silhouette
    cv.fill_rect(x + w // 2 - 34, y + h - 52, 30, 12, (20, 18, 16))
    cv.fill_rect(x + w // 2 - 6, y + h - 48, 10, 8, (20, 18, 16))
    # smoke plumes
    for sx, sy, r in ((x + 34, y + 22, 12), (x + 58, y + 12, 15), (x + 88, y + 24, 11)):
        cv.circle(sx, sy, r, (150, 148, 142))
        cv.circle(sx + 6, sy + 4, r - 4, (170, 168, 162))
    # Clip: the bore ellipses are centred on the scene's bottom edge, so
    # their lower halves spill below the frame -- repaint that strip with
    # paper (the source line is drawn after this scene, so it stays intact).
    cv.fill_rect(x, y + h, w, 90, PAPER)
    frame(cv, x, y, w, h)


def scene_ai(cv, x, y, w, h):
    """MI6 warning: a network of nodes with a warning triangle."""
    cv.fill_rect(x, y, w, h, (228, 232, 238))
    nodes = [(26, 24), (70, 14), (120, 28), (46, 52), (96, 58), (150, 20), (140, 66), (30, 76)]
    for i in range(len(nodes)):
        for j in range(i + 1, len(nodes)):
            ax, ay = nodes[i]
            bx, by = nodes[j]
            if (ax - bx) ** 2 + (ay - by) ** 2 < 3600:
                cv.line(x + ax, y + ay, x + bx, y + by, (120, 130, 150))
    for nx, ny in nodes:
        cv.circle(x + nx, y + ny, 6, BLUE)
        cv.circle(x + nx, y + ny, 2, PAPER)
    # warning triangle
    tx, ty = x + w - 52, y + h - 46
    cv.triangle(tx, ty, tx + 34, ty, tx + 17, ty - 30, GOLD)
    cv.triangle(tx + 4, ty - 3, tx + 30, ty - 3, tx + 17, ty - 26, (40, 36, 28))
    cv.vline(tx + 17, ty - 20, 12, GOLD, 3)
    cv.set(tx + 17, ty - 5, GOLD)
    cv.set(tx + 18, ty - 5, GOLD)
    cv.draw_text(x + 10, y + h - 20, "AI", 2, RED)
    frame(cv, x, y, w, h)


def scene_storm(cv, x, y, w, h):
    """Gaza storm: dark clouds, rain, a row of tents."""
    cv.fill_rect(x, y, w, h, (196, 198, 196))
    for cx, cy, r in ((30, 16, 16), (62, 10, 20), (100, 16, 16), (140, 12, 18)):
        cv.ellipse(x + cx, y + cy, r, r // 2 + 4, (96, 98, 100))
    # rain
    for i in range(14):
        rx = x + 8 + i * 12
        ry = y + 34 + (i % 3) * 8
        cv.line(rx, ry, rx - 4, ry + 12, (90, 110, 140))
    # tents
    for i in range(3):
        tx = x + 14 + i * 56
        ty = y + h - 34
        cv.triangle(tx, ty, tx + 24, ty - 26, tx + 48, ty, (226, 220, 200))
        cv.triangle(tx, ty, tx + 24, ty - 26, tx + 48, ty, (226, 220, 200))
        cv.line(tx, ty, tx + 24, ty - 26, (120, 110, 90))
        cv.line(tx + 48, ty, tx + 24, ty - 26, (120, 110, 90))
    cv.fill_rect(x, y + h - 10, w, 10, (140, 150, 160))        # flood water
    frame(cv, x, y, w, h)


# ---------------------------------------------------------------------------
# Layout. Variant A was chosen over B (tall lead left + stacked right column)
# and C (classic 3-column grid, lead spanning two columns) because A is the
# most readable at one glance, gives the lead the biggest presence while the
# four supporting cards stay exactly equal, and looks most like a real paper:
# masthead, dateline, rules, sourced stories, footer.
# ---------------------------------------------------------------------------
MARGIN = 28
RIGHT = W - MARGIN


def draw_masthead(cv):
    cv.draw_text_center(MARGIN, 16, W - 2 * MARGIN, "THE SUNDAY GLOBE", 6, INK)
    cv.hline(MARGIN, 62, W - 2 * MARGIN, INK, 2)
    cv.hline(MARGIN, 67, W - 2 * MARGIN, INK, 1)
    cv.draw_text(MARGIN, 76, "SUNDAY, 6 DECEMBER 2026", 2, INK)
    cv.draw_text(RIGHT - cv.text_width("WORLD EDITION", 2), 76, "WORLD EDITION", 2, INK)
    cv.hline(MARGIN, 98, W - 2 * MARGIN, INK, 2)


def draw_lead(cv):
    cv.draw_text(MARGIN, 112, "LEAD STORY - UNITED STATES", 2, RED)
    headline = ["FORT HOOD GUNMAN", "EXECUTED BY FIRING", "SQUAD - FIRST IN 65 YEARS"]
    y = 136
    for line in headline:
        cv.draw_text(MARGIN, y, line, 4, INK)
        y += 36
    body = (
        "Former Army Major Nidal Hasan was executed by firing squad at "
        "Fort Hood, Texas, on Saturday. It was the first execution carried "
        "out by the U.S. military in 65 years. Hasan was convicted of "
        "killing 13 people in the 2009 attack on the base."
    )
    y = 256
    for line in cv.wrap(body, 2, 600):
        cv.draw_text(MARGIN, y, line, 2, INK)
        y += 18
    cv.draw_text(MARGIN, 358, "Source: NBC News - 6 December 2026", 2, BLUE)
    # key-facts box
    cv.fill_rect(MARGIN, 384, 600, 84, LIGHT)
    cv.rect(MARGIN, 384, 600, 84, INK, 1)
    facts = [
        "- 13 people killed in the 2009 attack",
        "- First U.S. military execution since 1961",
        "- Carried out by firing squad at Fort Hood",
    ]
    fy = 394
    for f in facts:
        cv.draw_text(MARGIN + 14, fy, f, 2, INK)
        fy += 20
    scene_flag(cv, 648, 136, 348, 332)
    cv.hline(MARGIN, 486, W - 2 * MARGIN, INK, 2)


STORIES = [
    {
        "kicker": "SPACE - CHINA",
        "headline": ["CHINA TESTED A MISSILE", "INTERCEPT FROM ORBIT"],
        "body": "Reuters reports China used a satellite in orbit to fire a "
                "projectile at a missile launched from the ground in late "
                "October.",
        "source": "Source: Reuters - 6 December 2026",
        "scene": scene_satellite,
    },
    {
        "kicker": "PAKISTAN",
        "headline": ["EIGHT KILLED IN ATTACK", "ON PAKISTAN GOLD MINE"],
        "body": "Militants stormed Barrick's Reko Diq mine in Balochistan, "
                "killing eight, including one Australian and two South "
                "Africans.",
        "source": "Source: Reuters - 6 December 2026",
        "scene": scene_mine,
    },
    {
        "kicker": "CHINA",
        "headline": ["TUNNEL FIRE IN CHINA", "KILLS 26 PEOPLE"],
        "body": "A truck caught fire in the Jikeng Tunnel in Fujian, "
                "trapping a bus behind it in thick smoke. Twenty-six people "
                "died.",
        "source": "Source: CCTV - 6 December 2026",
        "scene": scene_tunnel,
    },
    {
        "kicker": "BRITAIN",
        "headline": ["MI6 CHIEF WARNS OF AI", "WEAPONISED RUSSIAN LIES"],
        "body": "Britain's spy chief warned that Russia is using AI to "
                "spread weaponised lies during a key election year.",
        "source": "Source: BBC - 6 December 2026",
        "scene": scene_ai,
    },
]


def draw_card(cv, cx, cy, story):
    cv.draw_text(cx, cy, story["kicker"], 2, RED)
    y = cy + 20
    for line in story["headline"]:
        cv.draw_text(cx, y, line, 3, INK)
        y += 26
    story["scene"](cv, cx, cy + 82, 150, 96)
    y = cy + 82
    for line in cv.wrap(story["body"], 2, 312):
        cv.draw_text(cx + 162, y, line, 2, INK)
        y += 17
    cv.draw_text(cx, cy + 186, story["source"], 2, BLUE)


def draw_grid(cv):
    # 2x2 grid of the four supporting stories, all exactly equal.
    positions = [(MARGIN, 500), (522, 500), (MARGIN, 716), (522, 716)]
    for pos, story in zip(positions, STORIES):
        draw_card(cv, pos[0], pos[1], story)
    cv.vline(512, 500, 416, GREY, 1)
    cv.hline(MARGIN, 708, W - 2 * MARGIN, GREY, 1)


def draw_bottom(cv):
    cv.hline(MARGIN, 928, W - 2 * MARGIN, INK, 2)
    cv.draw_text(MARGIN, 938, "ALSO TODAY - 6 DECEMBER 2026", 2, RED)
    cv.draw_text(MARGIN, 960, "- BITCOIN FALLS BELOW $42,000, ITS LOWEST IN THREE YEARS", 2, INK)
    cv.draw_text(MARGIN, 980,
                 "- UKRAINE DRONES HIT RUSSIAN CHEMICAL PLANT IN TVER - KYIV INDEPENDENT",
                 2, INK)
    cv.draw_text_center(MARGIN, 1004, W - 2 * MARGIN,
                        "ALL STORIES FIRST REPORTED 6 DECEMBER 2026 (UTC) - SOURCES NAMED ON EACH STORY",
                        2, GREY)


# ---------------------------------------------------------------------------
# PNG writer: raw scanlines (filter 0), zlib, standard chunk layout.
# ---------------------------------------------------------------------------
def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return out


def write_png(path, cv):
    raw = bytearray()
    for yy in range(cv.h):
        raw.append(0)
        raw += cv.px[yy * cv.w * 3:(yy + 1) * cv.w * 3]
    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", ihdr)
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += _chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def build_page():
    cv = Canvas(W, H, PAPER)
    draw_masthead(cv)
    draw_lead(cv)
    draw_grid(cv)
    draw_bottom(cv)
    return cv


def main():
    os.makedirs("/output", exist_ok=True)
    cv = build_page()
    size = write_png("/output/entry.png", cv)
    with open("/output/entry.png", "rb") as f:
        digest = hashlib.sha256(f.read()).hexdigest()
    print("wrote /output/entry.png  bytes=%d  sha256=%s" % (size, digest))


if __name__ == "__main__":
    main()
