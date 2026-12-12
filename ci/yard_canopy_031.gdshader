shader_type spatial;
render_mode cull_disabled, unshaded;
uniform sampler2D silhouette : source_color, filter_linear_mipmap, repeat_disable;
varying vec4 crown_tint;
void vertex() { crown_tint = COLOR; }
void fragment() {
    if (UV.y > 1.10) {
        ALBEDO = vec3(0.19,0.15,0.104);
        ALPHA = 1.0;
    } else {
        vec4 leaf = texture(silhouette, UV);
        float pigment = dot(leaf.rgb,vec3(0.24,0.62,0.14));
        ALBEDO = crown_tint.rgb * (0.50 + pigment*1.52) * mix(1.13,0.76,UV.y);
        ALPHA = leaf.a;
    }
    ALPHA_SCISSOR_THRESHOLD = 0.43;
}
