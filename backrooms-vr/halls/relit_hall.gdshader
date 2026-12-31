shader_type spatial;
// A baked surface whose lamps can be dimmed, and that Godot's lights can also shine on.
// The maps come from lamp_shares.py and relight_hall.py.

const int MAX_SPOTS = 16;

// Light that stays baked. Tinted by the ambient light, like every other baked surface.
uniform sampler2D static_light : source_color, filter_linear_mipmap_anisotropic, hint_default_white;
uniform vec4 tint : source_color = vec4(1.0);
// Unlit surface colors, for Godot's lights. Black ignores them.
uniform sampler2D surface_color : source_color, filter_linear_mipmap_anisotropic, hint_default_black;
// sqrt(1 - share of the baked light) for up to three lamps or groups of lamps.
uniform sampler2D lamp_shares : filter_linear_mipmap_anisotropic, hint_default_white;
uniform vec3 lamp_levels = vec3(1.0);
// World positions of the lamps themselves, to dim their glowing panels or bulbs.
uniform int spot_count = 0;
uniform vec3 spots[MAX_SPOTS];
uniform float spot_levels[MAX_SPOTS];
uniform vec3 spot_size = vec3(0.36, 0.05, 0.36);

varying vec3 world_position;
varying vec3 surface;

void vertex() {
	world_position = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec3 keep = texture(lamp_shares, UV).rgb;
	float light = clamp(1.0 - dot(1.0 - keep * keep, 1.0 - lamp_levels), 0.0, 1.0);
	for (int i = 0; i < spot_count; i++) {
		if (all(lessThan(abs(world_position - spots[i]), spot_size))) {
			light = max(spot_levels[i], 0.08);
		}
	}
	ALBEDO = texture(static_light, UV).rgb * tint.rgb * light;
	surface = texture(surface_color, UV).rgb;
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
}

void light() {
	// DIFFUSE_LIGHT would be multiplied by the baked light in ALBEDO; SPECULAR_LIGHT is added as is.
	SPECULAR_LIGHT += surface * clamp(dot(NORMAL, LIGHT), 0.0, 1.0) * ATTENUATION * LIGHT_COLOR / PI;
}
