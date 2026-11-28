use godot::classes::INode2D;
use godot::prelude::*;

mod main_menu;

struct TimeFractureExtension;

#[gdextension]
unsafe impl ExtensionLibrary for TimeFractureExtension {}

/// Player node implemented in Rust. Movement (SPEC 2.2) will live here.
#[derive(GodotClass)]
#[class(base=Node2D)]
pub struct Player {
    base: Base<Node2D>,

    #[var]
    pub speed: f64,
}

#[godot_api]
impl INode2D for Player {
    fn init(base: Base<Node2D>) -> Self {
        Self {
            base,
            speed: 200.0,
        }
    }

    fn ready(&mut self) {
        godot_print!("Hello from Rust! Player ready (speed={} px/s)", self.speed);
    }
}
