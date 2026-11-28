# Implementation plan — TimeFracture

Based on `documentation/specs.md` and the current stack: **Godot 4.7.2** (project at repo root) + **all gameplay code in Rust** via the `godot-rust` GDExtension in `rust/`.

## Guiding decisions

- **All gameplay logic in Rust** (`rust/src/…`), Godot scenes/assets only for presentation. Pure-logic parts (math, item rules) stay engine-free so they can be unit-tested with `cargo test`.
- **Server-authoritative online co-op** for SPEC 2.1: listen-server (one player hosts) is enough for 4 players. ENet transport, `MultiplayerSpawner`/`MultiplayerSynchronizer` for replication, `#[rpc]` for events.
- **Data-driven content**: items and interactables are Godot Resources defined in Rust, so adding content doesn't require code changes to the player.
- **CI smoke test**: `cargo build` + `godot --headless --path . --quit-after 30` on every PR.

## Phases

### Phase 0 — Foundations (SPEC 1.1) — done
- ✅ Godot project at repo root, Rust crate wired (`timefracture.gdextension`), folder structure, README, contributing guide.
- ✅ Reword SPEC 1.1 ("unity" → engine-agnostic).
- ✅ Input map in `project.godot`: `move_left/right/up/down`, `interact`, `use_item`, `swap_item` (keyboard + gamepads).
- ✅ Main menu scene `scenes/main_menu.tscn` (Play/Settings/Quit, Rust `MainMenu` class; game scene moved to `scenes/game.tscn`).
- ✅ GitHub Actions workflow: `cargo build --manifest-path rust/Cargo.toml` + headless Godot run.

### Phase 1 — Player & movement (SPEC 2.2)
- `rust/src/player.rs`: `#[derive(GodotClass)]` on `CharacterBody2D`, `#[var] speed`.
  `_physics_process`: `Input::get_vector("move_left", "move_right", "move_up", "move_down")` → normalized 8-direction vector → `velocity = dir * speed` → `move_and_slide()`. This covers the 4 directions and all combinations.
- `scenes/game.tscn`: TileMapLayer placeholder level + `Player` + `Camera2D` follow.
- Placeholder sprite + 4-direction animation (AnimatedSprite2D).
- Input per device so 4 players can each use their own gamepad/keyboard.

### Phase 2 — Co-op networking (SPEC 2.1)
- `rust/src/network.rs`: `NetworkManager` node — `ENetMultiplayerPeer` `create_server(port)` / `create_client(ip, port)`; lobby UI `scenes/lobby.tscn` (host / join by address, player list, ready).
- Server spawns one `Player` per peer via `MultiplayerSpawner`; transform synced via `MultiplayerSynchronizer`; game events via `#[rpc]`.
- Clients send their input state to the server (server-authoritative simulation).
- Relay decision (do this **before** Phase 3): Steam lobbies via GodotSteam if we target Steam, otherwise a small dedicated relay/server build.
- **Acceptance**: 4 clients join one session and see each other move.

### Phase 3 — Map & generic interactions (SPEC 2.3)
- TileMapLayer level with tileset + collision (`assets/` tileset, `scenes/level_01.tscn`).
- `rust/src/interaction/`: base `Interactable` class (Area2D + `#[func] fn interact(&mut self, player: Gd<Player>)`), plus concrete `Door`, `Chest`.
- Player keeps a list of interactables in range (Area2D `body_entered/exited`), picks the nearest, shows a prompt label, triggers on `interact` input.
- **Genericity**: a new interaction = one new Rust class + one scene; no change to `Player`.

### Phase 4 — Items (SPEC 2.4)
- `Item` resource class (id, name, icon, `use(player)` behavior) — e.g. Key (opens `Door`), Bomb, Torch.
- `Inventory` component on Player: `current_item` + list; `use_item` activates it, `swap_item` cycles to the next.
- HUD `CanvasLayer`: current item icon + interaction prompt.

### Phase 5 — Menus, settings & polish
- Main menu / settings (volume, fullscreen, key remap) / pause — ported from `menu_dev`.
- "Éclats du Temps" theme: time-fracture mechanic as the game's differentiator (needs its own spec section).
- Juice: particles, screen shake, sound. Export templates (Windows/Linux), then itch/Steam.

## Milestones

| Milestone | Content | Specs covered |
|---|---|---|
| M1 | Foundations + menu + 8-direction movement, local | 1.1, 2.2 |
| M2 | 4-player online co-op session | 2.1 |
| M3 | Level + door/chest via generic interaction system | 2.3 |
| M4 | Main item use + swap | 2.4 |
| M5 | Menus, settings, polish, first playable build | — |

## Risks

- **godot-rust is 0.5.x (pre-1.0)**: `Cargo.lock` is committed — upgrade deliberately, expect small migrations.
- **Networking is the hard part** (SPEC 2.1): prototype Phase 2 early, before any art, and keep the simulation server-side.
- **4-player input**: validate gamepad mapping early; local split-screen is out of scope unless spec'd.
- **Testing**: `cargo test` for pure logic, headless Godot run for smoke, manual 4-client test for co-op.
