use godot::builtin::Callable;
use godot::classes::{Button, Control, IControl, Object, PanelContainer};
use godot::prelude::*;

/// Main menu implemented in Rust (Phase 0): Play / Settings / Quit.
#[derive(GodotClass)]
#[class(base=Control)]
pub struct MainMenu {
    base: Base<Control>,
}

#[godot_api]
impl IControl for MainMenu {
    fn init(base: Base<Control>) -> Self {
        Self { base }
    }

    fn ready(&mut self) {
        self.connect_button("%Play", "on_play_pressed");
        self.connect_button("%Settings", "on_settings_pressed");
        self.connect_button("%Quit", "on_quit_pressed");
        self.connect_button("%CloseSettings", "on_close_settings_pressed");
        for path in ["%Play", "%Settings", "%Quit", "%CloseSettings"] {
            self.connect_hover(path);
        }
    }
}

impl MainMenu {
    /// Small "pop" effect: scale the button up while hovered, back to normal on exit.
    fn connect_hover(&mut self, path: &str) {
        let button = self.base().get_node_as::<Button>(path);

        let mut enter_btn = button.clone();
        let on_enter = Callable::from_fn("on_hover_enter", move |_args| {
            let mut b = enter_btn.clone();
            let half = b.get_size() / 2.0;
            b.set_pivot_offset(half);
            let obj = b.clone().upcast::<Object>();
            b.create_tween().tween_property(
                &obj,
                "scale",
                &Vector2::splat(1.05).to_variant(),
                0.12,
            );
        });

        let mut exit_btn = button.clone();
        let on_exit = Callable::from_fn("on_hover_exit", move |_args| {
            let mut b = exit_btn.clone();
            let half = b.get_size() / 2.0;
            b.set_pivot_offset(half);
            let obj = b.clone().upcast::<Object>();
            b.create_tween()
                .tween_property(&obj, "scale", &Vector2::splat(1.0).to_variant(), 0.12);
        });

        button.signals().mouse_entered().to_untyped().connect(&on_enter);
        button.signals().mouse_exited().to_untyped().connect(&on_exit);
    }
}

impl MainMenu {
    /// Connects the `pressed` signal of the button at `path` to one of our `#[func]` handlers.
    fn connect_button(&mut self, path: &str, method: &str) {
        let button = self.base().get_node_as::<Button>(path);
        let callable = Callable::from_object_method(&self.to_gd(), method);
        button.signals().pressed().to_untyped().connect(&callable);
    }
}

#[godot_api]
impl MainMenu {
    #[func]
    fn on_play_pressed(&mut self) {
        let mut tree = self.base().get_tree();
        tree.change_scene_to_file("res://scenes/game.tscn");
    }

    #[func]
    fn on_settings_pressed(&mut self) {
        // Hide the main button list so it does not show through the panel.
        self.base()
            .get_node_as::<Control>("%MenuButtons")
            .set_visible(false);
        self.base()
            .get_node_as::<PanelContainer>("%SettingsPanel")
            .set_visible(true);
    }

    #[func]
    fn on_close_settings_pressed(&mut self) {
        self.base()
            .get_node_as::<PanelContainer>("%SettingsPanel")
            .set_visible(false);
        self.base()
            .get_node_as::<Control>("%MenuButtons")
            .set_visible(true);
    }

    #[func]
    fn on_quit_pressed(&mut self) {
        let mut tree = self.base().get_tree();
        tree.quit();
    }
}
