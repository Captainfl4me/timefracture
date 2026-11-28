# Pixel Art Asset Workflow — TIMEFRACTURE

2D top-down co-op game (Godot 4 + Rust). This document defines how we generate,
clean up, and import pixel art so every asset looks coherent and renders crisp.

Research basis: current (2025–2026) gamedev guides on AI pixel art tools
(PixelLab, Retro Diffusion, SDXL + Pixel Art XL LoRA via ComfyUI, Leonardo,
starryai), classic pixel art technique references (Derek Yu, PICO-8-style
palette discipline), and Godot 4 pixel-perfect setup guides (GDQuest et al.).

---

## 0. Core principle

> AI generates "pixel-*ish*" art, not true pixel art. Real pixel art lives on a
> fixed grid with hard edges and a deliberate palette. AI is a **sketch layer**;
> a pixel editor is the **authority** on game-ready pixels.

So the pipeline is always: **define constraints → AI/manual exploration →
downscale + re-index + hand cleanup → in-engine acceptance test.** Never ship a
raw AI output.

---

## 1. Art direction foundation (do this FIRST, before generating anything)

Write a one-page **style spec** every prompt and asset must reference:

| Decision | Recommendation for TIMEFRACTURE | Why |
|---|---|---|
| Base unit | 16 px tiles; characters ~16–24 px wide, ~24–32 px tall | Top-down readability at 1080p |
| Palette | Locked micro-palette, 16–32 colors (PICO-8 style) | Cohesion across hundreds of assets; indexed textures are cheap |
| Light direction | Fixed (e.g. top-left rim light) | AI invents new lighting per image otherwise |
| Outline policy | 1-px dark outline, or selective outline | Consistent silhouettes |
| Dithering policy | Allowed on terrain/backgrounds, banned on characters/UI | Avoids noise at small scale |
| Alpha rules | Hard edges for sprites; semi-transparency only for smoke/effects | Clean sorting |
| Animation | Frame-by-frame, 8–12 FPS (idle 4–6, attacks 10–15) | Classic feel, cheap to produce |
| Camera scale | Player occupies ~2 vertical tiles | Decides canvas density |

Store the palette as a `.gpl` (GIMP/Aseprite palette) + a PNG swatch strip in
`assets/style/`.

---

## 2. Toolchain

| Layer | Tool | Role | Cost/license |
|---|---|---|---|
| AI sprites (production) | **PixelLab** | Sprites, rotations, animation, tilesets; has an Aseprite plugin | Trial, then paid; **commercial use allowed** — verify plan terms |
| AI pixel models (dedicated) | **Retro Diffusion** | Dedicated pixel-art diffusion models, animation options | Pay per generation (~$0.015/img); commercial use allowed |
| AI local/offline | **Stable Diffusion SDXL + Pixel Art XL LoRA + ControlNet (canny/depth), via ComfyUI** | Full control, no per-image fee, reproducible via saved seeds | Free; hardware + model licenses on you |
| AI concepts (free) | **Leonardo** (150 tokens/day) or **starryai** (20–25/day) | Mood boards, silhouettes — never shipped | Free tier makes creations public → concepts only |
| Manual editor (authority) | **Aseprite** (paid) or **Pixelorama** (free, OSS) | Cleanup, palette locking, animation, sprite sheets | Aseprite one-time; Pixelorama free |
| Browser quick edits | **Piskel** | Fast touch-ups, no install | Free |
| Procedural/code | Scripts (Python/Node, or **Rust** — fits our stack) | Tiles, effects, variant generation from math (see §6) | Free |

**License rule:** record model, LoRA, seed, prompt, dimensions, sampler and
settings for every AI-assisted asset in an `assets/<category>/<name>.meta.json`.
Free tiers often make outputs public — do not use them for shipped art.

---

## 3. The workflow, step by step

### Phase A — Spec & references
1. Fill the style spec (§1). Pick base resolution: **640×360 (16:9)** viewport,
   stretch `canvas_items` + `integer` scaling (see §5).
2. Generate 10–20 **mood boards / color comps** (Leonardo/starryai/Midjourney
   `--v 4` for pixel look) — never shipped, only direction.

### Phase B — Master assets by hand
3. Hand-draw **one master sprite** (player character) in Aseprite/Pixelorama at
   native size on a visible grid: sketch → flat colors → shade (hue-shifted
   shadows, not just darker) → outline → polish.
4. From it, build a **model sheet**: character in 4 directions × key poses.
   This is the consistency anchor for everything else.

### Phase C — AI-assisted production
5. Prompt with **constraints**, never generic prompts:
   > bad: "pixel art knight"
   > good: "16-bit knight sprite, top-down, 32×32, transparent background,
   > PICO-8 palette (hex list attached), top-left light, 1px outline,
   > no dithering, clean pixel art"
6. Generate in **small batches** with a shared prefix block restating palette,
   light, scale; re-attach the model sheet thumbnails every few generations
   (models drift). Budget 5–10 generations per concept; tweak one keyword at a
   time and cherry-pick.
7. **Strong fits for AI:** mood boards, silhouette exploration, texture hints,
   variants of non-critical props. **Weak fits (do by hand):** faces/hands at
   16 px, perfect tile seams, animation arcs, UI glyphs.

### Phase D — Cleanup (mandatory, in Aseprite/Pixelorama)
8. **Downscale with intent:** generate large (e.g. 512) → nearest-neighbor
   downscale in whole-number steps (512→128→32), fixing the silhouette at each
   step. Whole-number scaling keeps pixels square.
9. **Re-index to the locked palette** (Image → Mode → Indexed, custom palette);
   manually fix merged color clusters, banding → add dithering only where allowed.
10. Fix edges: hard 1-px outline, remove stray semi-transparent pixels, check
    silhouette on a busy background at 1080p — if nudging one pixel wobbles the
    read, fix it now.

### Phase E — Tilesets & backgrounds
11. After any AI-assisted texture: **offset test** — tile it 5×5, fix edge
    pixels (not center detail) if seams glow/darken.
12. Plan a **Wang/autotile set**: decide how many tiles you truly need before
    painting corners. Keep backgrounds softer (more colors OK) if parallax
    separates them from the play layer.

### Phase F — Animation
13. Frame-by-frame in the editor; export **sprite sheets** (grid of frames,
    fixed cell size). Typical: idle 4–6 FPS, walk 8–12, attack 10–15.
    Keep volume consistent frame to frame — AI struggles here, animate by hand.

### Phase G — Export & import into Godot
14. Export PNGs at **native size** (never pre-scaled), sheets as grid PNGs.
    Layout: `assets/<category>/<name>.png` + editable source in
    `assets/src/` (`<name>.aseprite` / `<name>.px` / `<name>.svg`) + optional
    `.meta.json`. Categories: `characters/`, `props/`, `objects/`, `tilesets/`,
    `effects/`, `ui/`, `style/`; sources in `assets/src/px/`, `assets/src/svg/`.
15. Import with the pixel-perfect settings in §5 and attach frames to
    `SpriteFrames` (AnimatedSprite2D) — from individual PNGs or a sheet grid.
16. **Acceptance test in-engine:** place the asset in `scenes/` test scene at
    1080p scaled, integer camera zoom; check crispness, seams, silhouette.
    Only then mark the asset done.

---

## 4. Godot 4 pixel-perfect settings (apply once, project-wide)

In `project.godot` / Project Settings:

- **Rendering → Textures → Default Texture Filter = Nearest** (kills blurry
  sprites globally; override per-node if ever needed).
- **Display → Window → Viewport Width/Height = 640×360**, Stretch Mode =
  `canvas_items`, Stretch Aspect = `keep`, and enable integer scaling so
  pixels stay square on any monitor.
- Per-texture import: Filter = Nearest, no mipmaps for 2D sprites.
- Camera2D zoom only at **whole numbers** (1×, 2×, 3×) — fractional zoom causes
  uneven pixels.
- `SpriteFrames` FPS per animation as in §1; loop on for idle/walk, off for
  one-shots.
- Performance: pack sprites into atlases/sheets (fewer draw calls), use
  `TileSet` autotiling for terrain (auto-batches).

---

## 5. Code-generated pixel art (two recommended approaches)

Everything generated by code stays subject to the same rules: locked palette,
fixed grid, native-size export, Godot nearest filter.

### 5.1 Char-grid DSL → PNG (recommended for TIMEFRACTURE)

The sprite **is a text file**: one character = one pixel, mapped to the locked
palette. Diffable in git, reviewable in PRs, trivially generated by hand or LLM.

```
assets/src/px/player_idle.px
---------------------------------
# chars -> colors come from assets/style/palette.txt
..KKKK..
.KSSSSK.
.KSEESK.    K = #1a1c2c   S = #f4f4f4
.KSSSSK.    E = #ff004d   . = transparent
.KK..KK.
```

A tiny Rust tool (`tools/pixelgen/`, standalone cargo bin — keeps the gdext
crate clean) reads every `.px` file + `assets/style/palette.txt` and writes
PNGs into `assets/<category>/`:

```rust
// tools/pixelgen/src/main.rs (sketch)
use image::{ImageBuffer, Rgba};
use std::{collections::HashMap, fs, path::Path};

fn main() {
    let palette = load_palette("assets/style/palette.txt"); // lines: "K #1a1c2c"
    for entry in fs::read_dir("assets/src/px").unwrap() {
        let src = Path::new(&entry.path());
        if src.extension() == Some("px".as_ref()) {
            let grid = fs::read_to_string(src).unwrap();
            let img: ImageBuffer<Rgba<u8>, _> = render(&grid, &palette); // '.' => transparent
            let out = format!("assets/{}/{}.png", category_of(src), src.file_stem());
            img.save(&out).unwrap(); // Godot re-imports automatically
        }
    }
}
// regenerate all:  cargo run --manifest-path tools/pixelgen/Cargo.toml
```

Rules: generated PNGs are **never hand-edited** (they'd be overwritten) —
edit the `.px` source; commit both source and output; the palette file is the
single source of truth shared with Aseprite/Pixelorama (import the same
`.gpl`/swatch strip).

### 5.2 Pixelated SVG (recommended for UI icons & logos)

SVG *is* the "vector format for pixel art": one `<rect>` per pixel with
`shape-rendering="crispEdges"`. Godot imports SVG natively, so these drop
straight into `assets/ui/`.

```svg
<!-- assets/src/svg/heart_icon.svg -->
<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8" viewBox="0 0 8 8"
     shape-rendering="crispEdges">
  <rect width="8" height="8" fill="none"/>
  <rect x="1" y="1" width="2" height="2" fill="#ff004d"/>
  <rect x="5" y="1" width="2" height="2" fill="#ff004d"/>
  <rect x="0" y="2" width="8" height="2" fill="#ff004d"/>
  <rect x="1" y="4" width="6" height="1" fill="#ff004d"/>
  <rect x="2" y="5" width="4" height="1" fill="#ff004d"/>
  <rect x="3" y="6" width="2" height="1" fill="#ff004d"/>
</svg>
```

- Hand-write for icons/UI (crisp at any scale, tiny file, git-friendly).
- Convert existing raster art to pixel SVG with
  [`px2svg`](https://github.com/meyerweb/px2svg),
  [`pixel-to-svg`](https://github.com/59naga/pixel-to-svg) (npm), or
  [`pixelated-svg`](https://github.com/retorillo/pixelated-svg) (CLI) — then
  commit the SVG as the editable source.

### 5.3 Other code paths (keep in back pocket)

- **Fantasy consoles / art languages:** [Pixilang](https://github.com/clahens/pixilang)
  (pixel-oriented language, programs are `.txt`), [Pyxel](https://github.com/kitao/pyxel)
  (Python, `pyxel.pset`), PICO-8/TIC-80 (Lua) — generate sprites programmatically.
- **Editor scripting:** Aseprite headless (`aseprite -b --script gen.lua`),
  Pixelorama/GIMP scripts — batch-generate, then hand-polish.
- **In-engine:** GDScript `Image.set_pixel` + `ImageTexture.create_from_image`,
  or `godot::engine::Image` in the Rust extension; pixelation shaders to
  quantize any texture; tilemaps generated as Tiled `.tmx` / LDtk `.json`.
- **Agent pipelines:** `pixling`, `sprite-gen`, `pixel-asset-gen` — code-driven
  sprite generation with atlas/frame extraction.

---

## 6. Per-asset acceptance checklist

- [ ] Native-size PNG, hard edges, transparent background where relevant
- [ ] Colors ⊆ locked palette (16–32)
- [ ] Silhouette readable on busy background at 1080p
- [ ] Tiles: 5×5 offset test passes (no seams)
- [ ] Animation: correct FPS, loops set, volume consistent
- [ ] Godot: renders crisp (nearest), integer scale, no blur at zoom 1–3×
- [ ] `.meta.json` records AI model/seed/prompt/settings + license check
- [ ] Source file (`.aseprite` / `.px` / `.svg`) committed under `assets/src/`;
      generated PNGs are never hand-edited (regenerate via
      `cargo run --manifest-path tools/pixelgen/Cargo.toml`)

---

## 7. Suggested first sprint

1. Write the style spec + PICO-8-ish 16-color palette (`assets/style/`).
2. Apply Godot pixel-perfect settings (§4) and verify with the existing logo.
3. Hand-make the player master sprite + 4-direction model sheet in
   Pixelorama (free) or Aseprite.
4. Try PixelLab trial / Retro Diffusion / local ComfyUI (SDXL + Pixel Art XL)
   on 3 props using the constrained-prompt pattern; run them through Phase D.
5. Import, acceptance-test in a test scene, iterate.
