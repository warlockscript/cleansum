import QtQuick
import CleanSum

ShaderEffect {
    id: root
    property real phase
    readonly property real texel: 1 / Math.max(2, Planner.fieldWidth)
    property var source: Image {
        source: root.visible ? Planner.fieldSource : ""
        cache: false
        smooth: true
    }
    blending: false
    fragmentShader: "../shaders/ripple.frag.qsb"
}
