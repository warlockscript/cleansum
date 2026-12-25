#version 440
// Ripple-tank water. The texture holds the summed wave as two numbers per
// pixel; one rotation of that pair is one moment in time.
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float phase;
    float texel;
};
layout(binding = 1) uniform sampler2D source;

float height(vec2 p) {
    vec2 f = (texture(source, p).rg * 255.0 - 128.0) / 57.0;
    return f.x * cos(phase) - f.y * sin(phase);
}

void main() {
    const vec3 deep = vec3(6.0, 32.0, 92.0), calm = vec3(38.0, 112.0, 196.0), crest = vec3(214.0, 240.0, 255.0);
    float v = height(qt_TexCoord0);
    float u = tanh(0.85 * v);
    float slope = (v - height(qt_TexCoord0 - vec2(texel, 0.0))) * 110.0; // light from the left
    vec3 c = mix(calm, u > 0.0 ? crest : deep, abs(u)) + clamp(slope, -30.0, 30.0);
    fragColor = vec4(clamp(c / 255.0, 0.0, 1.0), 1.0) * qt_Opacity;
}
