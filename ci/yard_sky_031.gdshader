shader_type sky;
uniform sampler2D panorama_031 : filter_linear, repeat_enable;
uniform float azimuth_shift = 0.0;
uniform float exposure = 0.34;
void sky() {
    vec3 dir = normalize(EYEDIR);
    float theta = atan(dir.x, -dir.z);
    float pitch = atan(dir.y, length(dir.xz));
    // Keep the photographic clouds but avoid displaying the lower mirror hemisphere.
    float sunward = max(0.0, dot(dir.xz / max(length(dir.xz), 0.001), vec2(-0.914,-0.406)));
    float sampled_pitch = max(0.012, pitch * 0.93 - 0.16 * sunward * sunward * sunward);
    vec2 uv = vec2(fract(0.5 + theta / 6.28318531 + azimuth_shift),0.5 - sampled_pitch / 3.14159265);
    vec3 sky_rgb = min(texture(panorama_031, uv).rgb * exposure, vec3(15.0));
    vec3 horizon = vec3(0.54, 0.48, 0.39);
    float over_ground = smoothstep(-0.15, 0.025, pitch);
    COLOR = mix(horizon, sky_rgb, over_ground);
}
