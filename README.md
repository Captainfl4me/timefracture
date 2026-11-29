# TIMEFRACTURE : Les éclats du Temps

A 2D top-down co-op game for 4+ players — see [documentation/specs.md](documentation/specs.md).

## Tech stack

- **Godot 4.7.2** — engine & editor (version pinned in `.godot-version`)
- **Rust** — all game logic, via a [godot-rust](https://godot-rust.github.io/book/) GDExtension in `rust/` (crate `godot` 0.5.5, feature `api-4-7`)

## Quick start

Prerequisites: [rustup](https://rustup.rs) with stable Rust (MSRV 1.94, see `rust/rust-toolchain.toml`) and Godot 4.7.2 stable available as `godot` in your `PATH`.

```bash
# 1. Build the Rust extension
cargo build --manifest-path rust/Cargo.toml

# 2. Open the editor (the repo root is the Godot project root)
godot --path .

# 3. Headless smoke test — expect "Hello from Rust! Player ready ..."
godot --headless --path . --import
godot --headless --path . --quit-after 30
```

The extension is built with `reloadable = true`: while the editor is open, re-running `cargo build` hot-reloads the library.

## Repository structure

```
├── project.godot, icon.svg, timefracture.gdextension   # Godot project + Rust extension config
├── scenes/       # all scenes (.tscn) — levels/  characters/
├── assets/       # imported resources: ui/  props/  objects/  characters/
├── tools/        # procedural asset generators (generate_art.py: first level + player sprites)
├── rust/         # Rust GDExtension crate — all game code lives here
└── documentation/  # specs.md, contributing.md, art_direction.md
```

## Docs

- [Contributing guide](documentation/contributing.md)
- [Specification document](documentation/specs.md)
- [Art direction (first level + player visuals)](documentation/art_direction.md)
