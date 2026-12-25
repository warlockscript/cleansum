#version 440
// Wave crests leaving up to eight sources. xy: pixels, z: height gap in m, w: on.
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float travel;
    float spacing;
    float metre;
    vec2 area;
    vec4 color;
    vec4 s0; vec4 s1; vec4 s2; vec4 s3; vec4 s4; vec4 s5; vec4 s6; vec4 s7;
};

float ring(vec4 s) {
    if (s.w < 0.5) return 0.0;
    float rho = distance(qt_TexCoord0 * area, s.xy) / metre;
    float d = sqrt(rho * rho + s.z * s.z);
    float e = mod(d - travel, spacing);
    e = min(e, spacing - e) * metre / max(rho / max(d, 0.001), 0.05);
    return (1.0 - smoothstep(0.8, 2.0, e)) * 0.85 / (1.0 + 0.3 * d);
}

void main() {
    float a = max(max(max(ring(s0), ring(s1)), max(ring(s2), ring(s3))), max(max(ring(s4), ring(s5)), max(ring(s6), ring(s7))));
    fragColor = vec4(color.rgb, 1.0) * a * qt_Opacity;
}
