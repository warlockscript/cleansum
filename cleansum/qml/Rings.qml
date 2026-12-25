import QtQuick
import CleanSum

ShaderEffect {
    id: root
    property real travel
    property real metre: 1
    readonly property real spacing: 2 * Math.PI / Planner.r.wavenumber
    readonly property vector2d area: Qt.vector2d(width, height)
    readonly property color color: Theme.wave
    readonly property var list: Planner.r.sources ?? []
    readonly property vector4d s0: at(0)
    readonly property vector4d s1: at(1)
    readonly property vector4d s2: at(2)
    readonly property vector4d s3: at(3)
    readonly property vector4d s4: at(4)
    readonly property vector4d s5: at(5)
    readonly property vector4d s6: at(6)
    readonly property vector4d s7: at(7)

    function at(i: int): vector4d {
        const q = list[i];
        return q ? Qt.vector4d(q[0] * metre, q[1] * metre, q[2], 1) : Qt.vector4d(0, 0, 0, 0);
    }
    fragmentShader: "../shaders/rings.frag.qsb"
}
