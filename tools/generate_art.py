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
    cv.ellipse(16, 27, 9, 3, C("#000000", 70))            # shadow
    cv.ellipse(16, 20, 8, 7, cloak)                        # cloak body
    cv.ellipse(16, 15, 7, 4, cloak_d)                      # shoulders
    cv.line(9, 19, 23, 19, cloak_d)                        # belt line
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
    for ry in range(4):
        cv.line(0, ry * 8 + 7, 31, ry * 8 + 7, C("#3d4450"))
        off = 8 if ry % 2 else 0
        for x in range(off, 32, 16):
            cv.line(x, ry * 8, x, ry * 8 + 6, C("#3d4450"))
    cv.rect(0, 0, 31, 1, STONE_L)                          # top highlight
    cv.line(0, 0, 0, 31, C("#3d4450"))
    cv.line(31, 0, 31, 31, C("#3d4450"))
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
    cv.ellipse(17, 24, 9, 4, C("#000000", 60))             # shadow
    cv.ellipse(16, 15, 11, 10, C("#2f6b2a"))               # canopy base
    cv.ellipse(12, 11, 5, 4, GRASS)                        # highlights
    cv.ellipse(19, 13, 4, 3, GRASS)
    cv.set(10, 9, GRASS_L)
    cv.set(15, 7, GRASS_L)
    cv.set(21, 10, GRASS_L)
    cv.set(16, 17, WOOD_D)                                 # trunk hint
    cv.outline(INK, 1)
    return cv


def house():
    cv = Canvas(32, 32)
    cv.rect(4, 4, 27, 27, C("#b5533c"))                    # roof
    cv.rect(4, 4, 27, 15, C("#c96a4f"))                    # lit slope
    cv.rect(4, 16, 27, 27, C("#a3452f"))                   # shaded slope
    cv.line(4, 15, 27, 15, C("#6e2f1e"))                   # ridge
    cv.line(4, 16, 27, 16, C("#6e2f1e"))
    cv.rect(21, 6, 25, 10, COBBLE)                         # chimney
    cv.outline(INK, 1)
    return cv


def pillar():
    cv = Canvas(32, 32)
    cv.ellipse(17, 19, 12, 11, C("#000000", 50))           # shadow
    cv.ellipse(16, 16, 11, 11, STONE)
    cv.ring(16, 16, 11, 11, C("#3d4450"))
    cv.ellipse(16, 16, 8, 8, COBBLE)
    cv.ellipse(14, 14, 4, 3, STONE_L)                      # highlight
    cv.ellipse(16, 16, 3, 3, C("#4a5260"))                 # core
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
    cv.ellipse(50, 52, 45, 44, C("#000000", 70))           # shadow
    cv.ellipse(48, 48, 45, 45, STONE)                      # stone body
    cv.ring(48, 48, 45, 45, C("#3d4450"), 0.92, 1.15)
    for i in range(12):                                    # block joints
        a = i * math.pi / 6
        cv.line(int(48 + 40 * math.cos(a)), int(48 + 40 * math.sin(a)),
                int(48 + 44 * math.cos(a)), int(48 + 44 * math.sin(a)), C("#3d4450"))
    cv.ellipse(48, 48, 38, 38, CREAM)                      # clock face
    cv.ring(48, 48, 38, 38, GOLD_D, 0.90, 1.12)
    cv.ring(48, 48, 33, 33, GOLD, 0.95, 1.10)
    for i in range(12):                                    # hour ticks
        a = i * math.pi / 6
        cv.line(int(48 + 28 * math.cos(a)), int(48 + 28 * math.sin(a)),
                int(48 + 32 * math.cos(a)), int(48 + 32 * math.sin(a)), C("#5e3c1c"))
    cv.line(48, 48, 48, 20, GOLD_D)                        # minute hand
    cv.line(48, 48, 48, 22, GOLD)
    cv.line(48, 48, 64, 58, GOLD_D)                        # hour hand
    cv.line(48, 48, 62, 57, GOLD)
    for dx, dy in ((0, 0), (1, 0), (0, 1)):               # cracks (2px thick)
        cv.line(20 + dx, 28 + dy, 36 + dx, 42 + dy, C("#3a2a18"))
        cv.line(36 + dx, 42 + dy, 43 + dx, 38 + dy, C("#3a2a18"))
        cv.line(76 + dx, 70 + dy, 60 + dx, 56 + dy, C("#3a2a18"))
        cv.line(72 + dx, 24 + dy, 58 + dx, 38 + dy, C("#3a2a18"))
    cv.poly([(48, 38), (55, 46), (52, 57), (48, 61), (43, 55), (41, 45)], CYAN)  # rift core
    cv.poly([(48, 43), (51, 47), (49, 55), (46, 53), (45, 47)], C("#eaffff"))
    cv.ellipse(48, 48, 4, 4, GOLD)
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
SPRITES = [
    ("clock_tower", 432, 222),
    ("shard_rift", 192, 128),
    ("shard_rift", 736, 128),
    ("shard_rift", 192, 384),
    ("shard_rift", 736, 384),
    ("tree", 80, 80),
    ("tree", 848, 80),
    ("tree", 80, 440),
    ("tree", 848, 440),
    ("tree", 296, 72),
    ("tree", 632, 72),
    ("house", 104, 224),
    ("house", 824, 224),
    ("pillar", 336, 176),
    ("pillar", 592, 176),
    ("pillar", 336, 336),
    ("pillar", 592, 336),
    ("chest", 848, 256),
    ("item_time_shard", 856, 296),
    ("item_hourglass", 408, 480),
    ("door_wood", 464, 508),
    ("player_ancient", 416, 456),
    ("player_nature", 448, 456),
    ("player_future", 480, 456),
    ("player_void", 512, 456),
]

# TextureRect areas: (asset key, x, y, w, h)
AREAS = [
    ("ground_grass", 0, 0, LEVEL_W, LEVEL_H),
    ("ground_cobble", 160, 104, 640, 336),          # plaza around the clock tower
    ("wall_stone", 0, 0, LEVEL_W, WALL),            # north wall
    ("wall_stone", 0, LEVEL_H - WALL, 464, WALL),   # south wall, left of door
    ("wall_stone", 496, LEVEL_H - WALL, 464, WALL), # south wall, right of door
    ("wall_stone", 0, 0, WALL, LEVEL_H),            # west wall
    ("wall_stone", LEVEL_W - WALL, 0, WALL, LEVEL_H),  # east wall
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
    for key, x, y, w, h in AREAS:
        base = "Ground" if key == "ground_grass" and w == LEVEL_W else (
            "Plaza" if key == "ground_cobble" else "Wall"
        )
        counts[base] = counts.get(base, 0) + 1
        name = base if counts[base] == 1 else f"{base}{counts[base]}"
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
    for key, x, y, w, h in AREAS:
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
