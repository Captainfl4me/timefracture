shader_type canvas_item;

// Fullscreen vertical gradient background.
// UV-based, so it stretches with the window automatically.
uniform vec4 top_color : source_color = vec4(0.1, 0.1, 0.17, 1.0);
uniform vec4 bottom_color : source_color = vec4(0.03, 0.03, 0.06, 1.0);

void fragment() {
	COLOR = mix(top_color, bottom_color, UV.y);
}
