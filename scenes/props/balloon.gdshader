shader_type spatial;
render_mode unshaded;

// Flash-lit latex: the highlight follows the camera, like a snapshot taken in a dark hallway.
instance uniform vec3 color : source_color = vec3(0.1, 0.5, 0.1);
uniform float brightness = 0.55;

void vertex() {
	// Narrow the lower half towards the knot.
	float lower = smoothstep(0.02, -0.17, VERTEX.y);
	VERTEX.xz *= 1.0 - 0.22 * lower * lower;
}

void fragment() {
	float facing = clamp(dot(NORMAL, VIEW), 0.0, 1.0);
	vec3 latex = color * mix(0.18, 1.0, pow(facing, 1.4)) * brightness;
	float flash = smoothstep(0.965, 0.995, dot(NORMAL, normalize(VIEW + vec3(-0.10, 0.22, 0.0))));
	ALBEDO = latex + vec3(0.75, 0.72, 0.66) * flash * brightness;
}
