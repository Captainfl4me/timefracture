#!/usr/bin/env python3
"""Procedural pixel-art generator for TimeFracture (pure stdlib, no deps).

Generates, from a single source of truth:
  - assets/characters/*.png   4 co-op player sprites (one per time era)
  - assets/props/*.png        first-level props (tiles, walls, clock tower, rift shards...)
  - assets/objects/*.png      pick-up items (SPEC 2.4: main item + switchable item)
  - scenes/levels/level_1_mockup.tscn   top-down mockup of the first level
  - documentation/level_1_preview.png   rendered preview of that mockup

Usage:  python3 tools/generate_art.py
"""

import math
import os
import struct
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ---------------------------------------------------------------- png writer


def write_png(path, w, h, px):
    raw = b"".join(
        b"\x00" + b"".join(struct.pack("4B", *p) for p in row) for row in px
    )

    def chunk(tag, data):
        return (
            struct.pack(">I", len(data))
            + tag
            + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        )

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
    blob = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(raw, 9))
        + chunk(b"IEND", b"")
    )
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(blob)


# ---------------------------------------------------------------- canvas


def C(hexs, a=255):
    hexs = hexs.lstrip("#")
    return (
        int(hexs[0:2], 16),
        int(hexs[2:4], 16),
        int(hexs[4:6], 16),
        a,
    )


T = (0, 0, 0, 0)


class Canvas:
    def __init__(self, w, h, bg=T):
        self.w, self.h = w, h
        self.px = [[bg for _ in range(w)] for _ in range(h)]

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.px[y][x] = c

    def get(self, x, y):
        if 0 <= x < self.w and 0 <= y < self.h:
            return self.px[y][x]
        return T

    def rect(self, x0, y0, x1, y1, c):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.set(x, y, c)

    def ellipse(self, cx, cy, rx, ry, c):
        for y in range(cy - ry, cy + ry + 1):
            for x in range(cx - rx, cx + rx + 1):
                d = ((x - cx) / max(rx, 1)) ** 2 + ((y - cy) / max(ry, 1)) ** 2
                if d <= 1.0:
                    self.set(x, y, c)

    def ring(self, cx, cy, rx, ry, c, lo=0.70, hi=1.25):
        for y in range(cy - ry - 1, cy + ry + 2):
            for x in range(cx - rx - 1, cx + rx + 2):
                d = ((x - cx) / max(rx, 1)) ** 2 + ((y - cy) / max(ry, 1)) ** 2
                if lo <= d <= hi:
                    self.set(x, y, c)

    def line(self, x0, y0, x1, y1, c):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        x, y = x0, y0
        while True:
            self.set(x, y, c)
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x += sx
            if e2 < dx:
                err += dx
                y += sy

    def poly(self, pts, c):
        ys = [p[1] for p in pts]
        for y in range(min(ys), max(ys) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                for x in range(int(round(xs[i])), int(round(xs[i + 1])) + 1):
                    self.set(x, y, c)

    def outline(self, c, th=1):
        for _ in range(th):
            marks = []
            for y in range(self.h):
                for x in range(self.w):
                    if self.px[y][x][3] == 0:
                        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                            if self.get(x + dx, y + dy)[3] > 0:
                                marks.append((x, y))
                                break
            for x, y in marks:
                self.px[y][x] = c

    def paste(self, other, ox, oy):
        for y in range(other.h):
            for x in range(other.w):
                p = other.px[y][x]
                if p[3] > 0:
                    self.set(ox + x, oy + y, p)

    def tile_over(self, other, x0, y0, x1, y1):
        for y in range(y0, y1, other.h):
            for x in range(x0, x1, other.w):
                self.paste(other, x, y)

    def scaled(self, f):
        out = Canvas(self.w * f, self.h * f)
        for y in range(self.h):
            for x in range(self.w):
                p = self.px[y][x]
                if p[3] > 0:
                    out.rect(x * f, y * f, x * f + f - 1, y * f + f - 1, p)
        return out

    def save(self, rel):
        path = os.path.join(ROOT, rel)
        write_png(path, self.w, self.h, self.px)
        print("wrote", rel)


def speckle(cv, x0, y0, x1, y1, colors, density=0.12, seed=7):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            h = (x * 374761393 + y * 668265263 + seed * 2246822519) & 0xFFFFFFFF
            h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
            if (h % 1000) / 1000.0 < density:
                cv.set(x, y, colors[h % len(colors)])


# ---------------------------------------------------------------- palette

INK = C("#241a2e")        # dark outline
GRASS = C("#5da24b")
GRASS_D = C("#4c8a3e")
GRASS_L = C("#6fbf5a")
COBBLE = C("#8d99a8")
COBBLE_D = C("#6b7686")
MORTAR = C("#454c59")
STONE = C("#6b7686")
STONE_L = C("#a7b3c2")
WOOD = C("#8a5a2b")
WOOD_D = C("#5e3c1c")
GOLD = C("#ffd964")
GOLD_D = C("#d9a441")
CREAM = C("#f5e9c8")
SKIN = C("#e8b98a")
CYAN = C("#6ff2ff")
CYAN_D = C("#0e6a78")
MAGENTA = C("#ff5cf0")
VIOLET = C("#8b5cf6")
VIOLET_D = C("#4a1f73")

# ---------------------------------------------------------------- characters (32x32, top-down)


def _player_base(cloak, cloak_d, skin=SKIN):
    cv = Canvas(32, 32)
    cv.ellipse(16, 28, 9, 3, C("#000000", 70))            # shadow
    cv.rect(12, 26, 14, 29, WOOD_D)                        # boot L
    cv.rect(18, 26, 20, 29, WOOD_D)                        # boot R
    cv.poly([(10, 25), (22, 25), (21, 17), (11, 17)], cloak)  # cloak body
    cv.poly([(10, 25), (22, 25), (21, 23), (11, 23)], cloak_d)  # hem shade
    cv.ellipse(16, 16, 7, 4, cloak_d)                      # shoulders
    cv.line(11, 20, 21, 20, cloak_d)                       # belt line
    cv.ellipse(16, 11, 6, 5, skin)                         # head
    cv.outline(INK, 1)
    return cv


def player_ancient():
    cv = _player_base(C("#8a5a2b"), C("#5e3c1c"))
    cv.poly([(16, 2), (9, 13), (23, 13)], C("#6e4520"))     # pointed hood
    cv.poly([(16, 4), (11, 13), (21, 13)], C("#8a5a2b"))
    cv.ellipse(16, 11, 4, 3, SKIN)                         # face opening
    cv.set(13, 11, GOLD)
    cv.set(19, 11, GOLD)                                   # glowing amber eyes
    cv.ellipse(23, 20, 2, 2, GOLD_D)                       # shoulder gear
    cv.set(23, 18, GOLD_D)
    cv.set(25, 20, GOLD_D)
    cv.set(23, 22, GOLD_D)
    cv.set(21, 20, GOLD_D)
    cv.outline(INK, 1)
    return cv


def player_nature():
    cv = _player_base(C("#4e9b3f"), C("#357028"))
    cv.ellipse(16, 11, 5, 4, SKIN)
    cv.set(13, 11, C("#b6f36b"))
    cv.set(19, 11, C("#b6f36b"))                           # leaf-green eyes
    cv.poly([(16, 3), (13, 7), (19, 7)], C("#357028"))     # hood
    cv.poly([(16, 1), (12, 5), (16, 6)], GRASS_L)          # leaf sprout L
    cv.poly([(16, 1), (20, 5), (16, 6)], GRASS_L)          # leaf sprout R
    cv.line(10, 22, 22, 16, C("#2c5c22"))                  # vine strap
    cv.outline(INK, 1)
    return cv


def player_future():
    cv = _player_base(C("#7f8fa6"), C("#55627a"))
    cv.ellipse(16, 11, 6, 5, C("#c9d4e2"))                 # helmet dome
    cv.rect(10, 11, 22, 13, CYAN)                          # visor band
    cv.rect(10, 11, 22, 11, C("#e8f6ff"))
    cv.set(16, 12, C("#ffffff"))
    cv.line(16, 6, 16, 2, C("#55627a"))                   # antenna
    cv.set(16, 1, CYAN)
    cv.rect(14, 18, 18, 20, CYAN)                          # chest core
    cv.outline(INK, 1)
    return cv


def player_void():
    cv = _player_base(VIOLET_D, C("#331254"))
    cv.poly([(16, 2), (9, 14), (23, 14)], C("#3a1a63"))    # hood
    cv.poly([(10, 7), (7, 2), (13, 5)], MAGENTA)           # horn L
    cv.poly([(22, 7), (25, 2), (19, 5)], MAGENTA)          # horn R
    cv.ellipse(16, 11, 4, 3, C("#1c0b33"))                 # shadowed face
    cv.set(13, 11, MAGENTA)
    cv.set(19, 11, MAGENTA)                                # glitch eyes
    cv.set(11, 22, MAGENTA)
    cv.set(21, 17, MAGENTA)                                # glitch pixels
    cv.set(18, 24, CYAN)
    cv.outline(INK, 1)
    return cv


# ---------------------------------------------------------------- props (32x32 unless noted)


def ground_grass():
    cv = Canvas(32, 32, GRASS)
    speckle(cv, 0, 0, 31, 31, [GRASS_D, GRASS_L], 0.18, seed=3)
    for x, y, c in [(6, 7, C("#ffffff")), (24, 18, GOLD), (15, 26, C("#ffffff")),
                    (28, 5, GOLD), (10, 20, C("#ffd2e0"))]:
        cv.set(x, y, c)
    return cv


def ground_cobble():
    cv = Canvas(32, 32, MORTAR)
    for ry in range(4):
        off = 8 if ry % 2 else 0
        for rx in range(4):
            x0 = rx * 8 + off - 8
            y0 = ry * 8
            cv.rect(x0 + 1, y0 + 1, x0 + 6, y0 + 6, COBBLE)
            cv.rect(x0 + 1, y0 + 1, x0 + 6, y0 + 2, STONE_L)
            cv.rect(x0 + 1, y0 + 5, x0 + 6, y0 + 6, COBBLE_D)
    cv.set(12, 20, MORTAR)
    cv.set(13, 21, MORTAR)
    return cv


def wall_stone():
    cv = Canvas(32, 32, STONE)
    cv.rect(0, 0, 31, 11, C("#525a68"))                   # front face (height)
    for ry in range(2):
        cv.line(0, ry * 6 + 5, 31, ry * 6 + 5, C("#3d4450"))
        off = 8 if ry % 2 else 0
        for x in range(off, 32, 16):
            cv.line(x, ry * 6, x, ry * 6 + 5, C("#3d4450"))
    cv.rect(0, 0, 31, 1, C("#3d4450"))                     # face shade under cap
    cv.rect(0, 12, 31, 31, STONE)                          # top cap (seen from above)
    for ry in range(3):
        cv.line(0, 12 + ry * 7 + 6, 31, 12 + ry * 7 + 6, C("#3d4450"))
        off = 8 if ry % 2 else 0
        for x in range(off, 32, 16):
            cv.line(x, 12 + ry * 7, x, 12 + ry * 7 + 5, C("#3d4450"))
    cv.line(0, 11, 31, 11, C("#2c323c"))                  # cap overhang shadow
    cv.rect(0, 12, 31, 13, STONE_L)                         # cap top highlight
    return cv


def door_wood():
    cv = Canvas(32, 32, C("#2a1c10"))
    cv.rect(2, 2, 29, 30, WOOD)
    for x in (8, 15, 22):
        cv.line(x, 3, x, 29, WOOD_D)
    cv.rect(13, 8, 18, 28, C("#140d06"))                  # dark opening
    cv.set(11, 16, GOLD)
    cv.set(20, 16, GOLD)                                   # handles
    cv.rect(2, 2, 29, 3, WOOD_D)                           # lintel shade
    cv.outline(INK, 1)
    return cv


def chest():
    cv = Canvas(32, 32)
    cv.rect(4, 10, 27, 27, C("#7a4a22"))
    cv.rect(4, 6, 27, 13, WOOD)                            # lid
    cv.rect(4, 6, 27, 7, C("#a9743c"))                     # lid highlight
    cv.rect(10, 6, 11, 27, GOLD)
    cv.rect(20, 6, 21, 27, GOLD)                           # gold bands
    cv.rect(14, 12, 17, 17, GOLD_D)                        # lock
    cv.set(16, 15, C("#4a2f14"))
    cv.outline(INK, 1)
    return cv


def tree():
    cv = Canvas(32, 32)
    cv.ellipse(16, 28, 10, 3, C("#000000", 60))            # shadow
    cv.rect(14, 20, 17, 27, WOOD)                           # trunk
    cv.line(15, 20, 15, 27, WOOD_D)
    cv.rect(11, 25, 20, 27, C("#5e3c1c"))                 # root flare
    cv.ellipse(16, 13, 11, 9, C("#2f6b2a"))               # canopy
    cv.ellipse(12, 10, 5, 4, GRASS)                        # highlights
    cv.ellipse(19, 12, 4, 3, GRASS)
    cv.set(10, 8, GRASS_L)
    cv.set(15, 6, GRASS_L)
    cv.set(21, 9, GRASS_L)
    cv.outline(INK, 1)
    return cv


def house():
    cv = Canvas(96, 96)
    cv.ellipse(48, 90, 40, 6, C("#000000", 50))            # shadow
    cv.rect(8, 44, 87, 88, C("#dcc79e"))                   # plaster front wall
    cv.rect(8, 44, 87, 45, C("#b7a37c"))                   # wall top shade
    cv.rect(8, 78, 87, 88, STONE)                          # stone base course
    cv.line(8, 78, 87, 78, C("#3d4450"))
    for sx in range(8, 88, 16):                            # base block joints
        cv.line(sx, 78, sx, 88, C("#3d4450"))
    cv.line(8, 44, 8, 88, C("#5e3c1c"))                    # corner posts
    cv.line(87, 44, 87, 88, C("#5e3c1c"))
    cv.line(8, 64, 87, 64, C("#5e3c1c"))                   # floor divider beam
    cv.poly([(8, 64), (20, 44), (22, 44), (12, 64)], C("#5e3c1c"))  # diagonal braces
    cv.poly([(87, 64), (75, 44), (73, 44), (83, 64)], C("#5e3c1c"))
    cv.poly([(8, 88), (16, 64), (18, 64), (11, 88)], C("#5e3c1c"))
    cv.poly([(87, 88), (79, 64), (77, 64), (84, 88)], C("#5e3c1c"))
    cv.rect(16, 50, 26, 60, C("#3a2a18"))                  # upper windows
    cv.rect(17, 51, 25, 59, C("#ffe9a8"))
    cv.rect(68, 50, 78, 60, C("#3a2a18"))
    cv.rect(69, 51, 77, 59, C("#ffe9a8"))
    cv.rect(38, 66, 58, 88, C("#140d06"))                  # door arch shadow
    cv.rect(40, 68, 56, 88, WOOD_D)                        # door
    for dx in (45, 51):
        cv.line(dx, 68, dx, 88, C("#140d06"))              # planks
    cv.set(53, 79, GOLD)                                   # handle
    cv.rect(16, 68, 26, 78, C("#3a2a18"))                  # ground windows
    cv.rect(17, 69, 25, 77, C("#ffe9a8"))
    cv.rect(68, 68, 78, 78, C("#3a2a18"))
    cv.rect(69, 69, 77, 77, C("#ffe9a8"))
    cv.poly([(0, 46), (95, 46), (83, 36), (83, 2), (12, 2), (12, 36)], C("#8a4a30"))  # roof
    cv.line(12, 2, 12, 46, C("#5e2f1d"))                   # roof edges
    cv.line(83, 2, 83, 46, C("#5e2f1d"))
    cv.line(0, 46, 95, 46, C("#5e2f1d"))                   # eave
    for ry in range(5):                                    # shingle rows
        y = 8 + ry * 8
        cv.line(12, y, 83, y, C("#6e3a24"))
        for x in range(14 + ry * 3, 83, 8):
            cv.set(x, y, C("#6e3a24"))
    cv.rect(20, 0, 26, 8, STONE)                           # chimney
    cv.rect(20, 0, 26, 1, STONE_L)
    cv.rect(64, 0, 70, 8, STONE)                           # second chimney
    cv.rect(64, 0, 70, 1, STONE_L)
    cv.outline(INK, 1)
    return cv

def pillar():
    cv = Canvas(32, 32)
    cv.ellipse(16, 29, 9, 3, C("#000000", 50))             # shadow
    cv.poly([(9, 10), (23, 10), (23, 28), (9, 28)], STONE)  # shaft
    cv.line(11, 10, 11, 28, C("#525a68"))                  # flutes
    cv.line(16, 10, 16, 28, C("#525a68"))
    cv.line(21, 10, 21, 28, C("#525a68"))
    cv.rect(6, 26, 26, 29, C("#525a68"))                   # base
    cv.rect(7, 27, 25, 28, STONE_L)
    cv.ellipse(16, 9, 10, 3, STONE_L)                      # capital (top ellipse)
    cv.ellipse(16, 8, 10, 3, C("#3d4450"))
    cv.ellipse(16, 8, 6, 2, STONE_L)
    cv.outline(INK, 1)
    return cv


def shard_rift():
    cv = Canvas(32, 32)
    cv.ellipse(16, 16, 13, 13, C("#6ff2ff", 60))            # glow
    cv.poly([(16, 3), (22, 14), (19, 28), (13, 28), (10, 14)], CYAN)
    cv.poly([(16, 3), (22, 14), (16, 17)], C("#c9fbff"))   # lit facet
    cv.poly([(6, 10), (10, 15), (5, 19)], MAGENTA)         # side shards
    cv.poly([(24, 17), (28, 21), (23, 25)], CYAN)
    cv.set(16, 22, C("#ffffff"))
    cv.set(8, 8, C("#ffffff"))
    cv.set(24, 10, C("#ffffff"))
    cv.outline(CYAN_D, 1)
    return cv


def clock_tower():
    cv = Canvas(96, 96)
    cv.ellipse(48, 90, 34, 5, C("#000000", 70))            # ground shadow
    cv.poly([(28, 76), (68, 76), (62, 84), (34, 84)], C("#525a68"))  # base plinth
    cv.rect(32, 12, 64, 80, STONE)                         # tower body (front)
    for ry in range(9):                                    # block joints
        cv.line(32, 20 + ry * 7, 63, 20 + ry * 7, C("#3d4450"))
        off = 8 if ry % 2 else 0
        for x in range(32 + off, 64, 16):
            cv.line(x, 20 + ry * 7 - 6, x, 20 + ry * 7 - 1, C("#3d4450"))
    cv.line(33, 12, 33, 80, STONE_L)                        # lit edge
    cv.line(62, 12, 62, 80, C("#4a5260"))                  # shaded edge
    cv.rect(24, 6, 72, 14, STONE_L)                        # battlement cap
    for bx in (26, 40, 54, 62):
        cv.rect(bx, 2, bx + 5, 8, STONE)                   # merlons
        cv.rect(bx, 2, bx + 5, 3, STONE_L)
    cv.line(24, 14, 72, 14, C("#2c323c"))                  # cap shadow line
    cv.ellipse(48, 42, 16, 16, CREAM)                      # clock face
    cv.ring(48, 42, 16, 16, GOLD_D, 0.90, 1.12)
    cv.ring(48, 42, 13, 13, GOLD, 0.95, 1.10)
    for i in range(12):                                    # hour ticks
        a = i * math.pi / 6
        cv.line(int(48 + 10 * math.cos(a)), int(42 + 10 * math.sin(a)),
                int(48 + 12 * math.cos(a)), int(42 + 12 * math.sin(a)), C("#5e3c1c"))
    cv.line(48, 42, 48, 31, GOLD_D)                         # minute hand
    cv.line(48, 42, 57, 47, GOLD_D)                        # hour hand
    cv.set(48, 42, C("#5e3c1c"))                           # pivot
    for dx, dy in ((0, 0), (1, 0)):                        # cracks (2px thick)
        cv.line(34 + dx, 60 + dy, 44 + dx, 66 + dy, C("#3a2a18"))
        cv.line(44 + dx, 66 + dy, 52 + dx, 62 + dy, C("#3a2a18"))
        cv.line(62 + dx, 58 + dy, 54 + dx, 52 + dy, C("#3a2a18"))
        cv.line(38 + dx, 16 + dy, 46 + dx, 24 + dy, C("#3a2a18"))
    cv.poly([(48, 58), (55, 66), (52, 77), (48, 81), (43, 77), (41, 66)], CYAN)  # rift core
    cv.poly([(48, 63), (51, 68), (49, 75), (46, 73), (45, 67)], C("#eaffff"))
    cv.set(48, 70, C("#ffffff"))
    cv.outline(INK, 1)
    return cv


# ---------------------------------------------------------------- objects (16x16)


def item_time_shard():
    cv = Canvas(16, 16)
    cv.ellipse(8, 8, 6, 6, C("#6ff2ff", 70))
    cv.poly([(8, 1), (12, 6), (10, 14), (6, 14), (4, 6)], CYAN)
    cv.poly([(8, 1), (12, 6), (8, 8)], C("#eaffff"))
    cv.set(8, 10, C("#ffffff"))
    cv.outline(CYAN_D, 1)
    return cv


def item_hourglass():
    cv = Canvas(16, 16)
    cv.rect(2, 1, 13, 2, WOOD)
    cv.rect(2, 13, 13, 14, WOOD)
    cv.line(4, 3, 4, 12, C("#cfe8ff"))
    cv.line(11, 3, 11, 12, C("#cfe8ff"))
    cv.line(4, 3, 11, 3, C("#cfe8ff"))
    cv.line(4, 12, 11, 12, C("#cfe8ff"))
    cv.poly([(5, 11), (10, 11), (8, 7)], GOLD)             # sand bottom
    cv.poly([(7, 4), (8, 4), (8, 6)], GOLD)                # sand top
    cv.set(8, 8, GOLD)
    cv.outline(INK, 1)
    return cv


# ---------------------------------------------------------------- level layout + tscn + preview

LEVEL_W, LEVEL_H = 960, 540
TILE = 32
WALL = 32

ASSETS = {
    "player_ancient": "assets/characters/player_ancient.png",
    "player_nature": "assets/characters/player_nature.png",
    "player_future": "assets/characters/player_future.png",
    "player_void": "assets/characters/player_void.png",
    "ground_grass": "assets/props/ground_grass.png",
    "ground_cobble": "assets/props/ground_cobble.png",
    "wall_stone": "assets/props/wall_stone.png",
    "door_wood": "assets/props/door_wood.png",
    "chest": "assets/props/chest.png",
    "tree": "assets/props/tree.png",
    "house": "assets/props/house.png",
    "pillar": "assets/props/pillar.png",
    "shard_rift": "assets/props/shard_rift.png",
    "clock_tower": "assets/props/clock_tower.png",
    "item_time_shard": "assets/objects/item_time_shard.png",
    "item_hourglass": "assets/objects/item_hourglass.png",
}

# (asset key, top-left x, top-left y) — painter order (sorted by y)

def _build_sprites():
    s = []
    # woods all around the village
    for x in range(8, 952, 44):
        s.append(("tree", x, 4))
        s.append(("tree", x + 22, 38))
        s.append(("tree", x, 468))
        s.append(("tree", x + 22, 430))
    for y in range(96, 420, 48):
        s.append(("tree", 6, y))
        s.append(("tree", 40, y + 24))
        s.append(("tree", 896, y))
        s.append(("tree", 920, y + 24))
    # the fractured clock tower at the heart of the village
    s.append(("clock_tower", 432, 174))
    # large medieval houses flanking the streets (96x96, ~3x player height)
    for hx, hy in ((112, 140), (716, 140), (112, 292), (716, 292)):
        s.append(("house", hx, hy))
    # pillars marking the plaza
    for px, py in ((352, 200), (608, 200), (352, 344), (608, 344)):
        s.append(("pillar", px, py))
    # rift shards at the four corners of the woods
    for sx, sy in ((192, 120), (736, 120), (192, 400), (736, 400)):
        s.append(("shard_rift", sx, sy))
    # props & items
    s.append(("chest", 704, 404))
    s.append(("item_time_shard", 712, 444))
    s.append(("item_hourglass", 472, 112))
    # player spawn points at the south end of the main street
    for i, key in enumerate(("player_ancient", "player_nature", "player_future", "player_void")):
        s.append((key, 416 + i * 32, 440))
    return s


SPRITES = _build_sprites()

# TextureRect areas: (asset key, x, y, w, h, node name)
AREAS = [
    ("ground_grass", 0, 0, LEVEL_W, LEVEL_H, "Ground"),
    ("ground_cobble", 96, 256, 768, 32, "StreetMain"),    # main street, east-west
    ("ground_cobble", 464, 96, 32, 384, "StreetNorth"),   # street leading north
    ("ground_cobble", 368, 184, 224, 192, "Plaza"),       # plaza around the clock tower
    ("ground_cobble", 464, 288, 32, 192, "StreetSouth"), # street leading south
]


def emit_tscn(canvases):
    lines = []
    ext = []
    ids = {}
    for i, (key, rel) in enumerate(ASSETS.items(), start=1):
        ids[key] = str(i)
        ext.append(
            f'[ext_resource type="Texture2D" path="res://{rel}" id="{i}"]'
        )
    lines.append(f"[gd_scene load_steps={len(ext) + 1} format=3]")
    lines.append("")
    lines.extend(ext)
    lines.append("")
    lines.append('[node name="Level1Mockup" type="Node2D"]')
    counts = {}
    for key, x, y, w, h, name in AREAS:
        lines.append("")
        lines.append(f'[node name="{name}" type="TextureRect" parent="."]')
        lines.append(f"position = Vector2({x}, {y})")
        lines.append(f"size = Vector2({w}, {h})")
        lines.append("texture = ExtResource(\"%s\")" % ids[key])
        lines.append("stretch_mode = 5")   # TILE
        lines.append("texture_filter = 1")  # NEAREST (crisp pixel art)
    for key, x, y in sorted(SPRITES, key=lambda s: s[2]):
        base = key.capitalize()
        counts[base] = counts.get(base, 0) + 1
        name = base if counts[base] == 1 else f"{base}{counts[base]}"
        lines.append("")
        lines.append(f'[node name="{name}" type="Sprite2D" parent="."]')
        lines.append(f"position = Vector2({x}, {y})")
        lines.append("texture = ExtResource(\"%s\")" % ids[key])
        lines.append("centered = false")
        lines.append("texture_filter = 1")
    out = os.path.join(ROOT, "scenes/levels/level_1_mockup.tscn")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w") as f:
        f.write("\n".join(lines) + "\n")
    print("wrote scenes/levels/level_1_mockup.tscn")


def emit_preview(canvases):
    cv = Canvas(LEVEL_W, LEVEL_H, GRASS)
    for key, x, y, w, h, _name in AREAS:
        cv.tile_over(canvases[key], x, y, x + w, y + h)
    for key, x, y in sorted(SPRITES, key=lambda s: s[2]):
        cv.paste(canvases[key], x, y)
    big = cv.scaled(2)
    big.save("documentation/level_1_preview.png")


def main():
    canvases = {
        "player_ancient": player_ancient(),
        "player_nature": player_nature(),
        "player_future": player_future(),
        "player_void": player_void(),
        "ground_grass": ground_grass(),
        "ground_cobble": ground_cobble(),
        "wall_stone": wall_stone(),
        "door_wood": door_wood(),
        "chest": chest(),
        "tree": tree(),
        "house": house(),
        "pillar": pillar(),
        "shard_rift": shard_rift(),
        "clock_tower": clock_tower(),
        "item_time_shard": item_time_shard(),
        "item_hourglass": item_hourglass(),
    }
    for key, cv in canvases.items():
        cv.save(ASSETS[key])
    emit_tscn(canvases)
    emit_preview(canvases)


if __name__ == "__main__":
    main()
