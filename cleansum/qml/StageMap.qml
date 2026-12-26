import QtQuick
import QtQuick.Window
import CleanSum

Item {
    id: root
    required property string kind
    required property string label
    property real travel: 0
    readonly property real metres: Planner.r.mapW ?? 12
    readonly property real metre: width / metres
    readonly property real k: Planner.r.wavenumber
    readonly property real cosT: Math.cos(k * travel)
    readonly property real sinT: Math.sin(k * travel)
    readonly property bool wet: kind === "choir" && Planner.r.wet === true
    activeFocusOnTab: true
    Accessible.role: Accessible.Graphic
    Accessible.name: label
    Keys.onPressed: event => {
        const step = event.modifiers & Qt.ShiftModifier ? 0.5 : 0.1;
        const by = ({ [Qt.Key_Left]: [-step, 0], [Qt.Key_Right]: [step, 0], [Qt.Key_Up]: [0, step], [Qt.Key_Down]: [0, -step] })[event.key];
        if (by) {
            Planner.nudge(kind, by[0], by[1]);
            event.accepted = true;
        }
    }

    Connections {
        target: root.Window.window
        ignoreUnknownSignals: true
        function onExportRequested(to, ending) {
            root.focus = false; // no focus ring in the picture
            root.grabToImage(shot => Planner.export(shot.image, to, ending), Qt.size(1480, 1480 * root.height / root.width));
        }
    }
    FrameAnimation {
        running: root.visible && Planner.playing && root.Window.visibility !== Window.Minimized
        onTriggered: root.travel += Math.min(0.05, frameTime) * 0.85
    }
    RippleTank {
        anchors.fill: parent
        visible: root.wet
        phase: (root.k * root.travel) % (2 * Math.PI)
    }
    Plot { anchors.fill: parent; kind: root.kind }
    Rings {
        anchors.fill: parent
        visible: !root.wet
        travel: root.travel % spacing
        metre: root.metre
    }
    Repeater {
        model: (Planner.r.ears ?? []).length
        Rectangle {
            required property int index
            readonly property var ear: Planner.r.ears[index] ?? { x: 0, y: 0, c: 0, s: 0, grow: 1 }
            readonly property real push: Math.max(0, Math.min(1, ear.c * root.cosT + ear.s * root.sinT))
            x: ear.x * root.metre - width / 2
            y: ear.y * root.metre - height / 2
            width: 34 * ear.grow
            height: width
            radius: width / 2
            scale: 0.75 + 0.6 * push
            color: "transparent"
            border.width: 3
            border.color: Qt.alpha(Theme.wave, push)
        }
    }
    MouseArea {
        anchors.fill: parent
        preventStealing: true
        cursorShape: pressed ? Qt.ClosedHandCursor : Qt.ArrowCursor
        // Measured from where the map was when pressed: text above it can wrap
        // differently as results change, and that must not move the mic.
        property point origin
        function held(mouse: var): point {
            const p = mapToItem(null, mouse.x, mouse.y);
            return Qt.point(p.x - origin.x, p.y - origin.y);
        }
        onPressed: mouse => {
            origin = mapToItem(null, 0, 0);
            root.forceActiveFocus(Qt.MouseFocusReason);
            mouse.accepted = Planner.press(root.kind, mouse.x, mouse.y, width);
        }
        onPositionChanged: mouse => {
            const p = held(mouse);
            Planner.drag(p.x, p.y);
        }
        onReleased: Planner.drop()
        onCanceled: Planner.drop()
    }
    Rectangle {
        anchors.fill: parent
        anchors.margins: -3
        visible: root.activeFocus
        color: "transparent"
        radius: 4
        border.width: 2
        border.color: Theme.wave
    }
}
