import QtQuick
import QtQuick.Layouts
import CleanSum

ColumnLayout {
    id: root
    spacing: 12

    Item {
        id: frame
        readonly property real shape: (Planner.r.mapD ?? 6) / (Planner.r.mapW ?? 12)
        Layout.fillWidth: true
        Layout.preferredHeight: Math.min(width * shape, 560)
        StageMap {
            anchors.horizontalCenter: parent.horizontalCenter
            width: Math.min(frame.width, 560 / frame.shape)
            height: width * frame.shape
            kind: "choir"
            label: qsTr("Singer and mic map. Arrow keys move the mic or singer you picked last.")
        }
    }
    Flow {
        Layout.fillWidth: true
        spacing: 16
        Swatch { fill: Theme.ink; label: qsTr("Clean") }
        Swatch { fill: Theme.coloured; label: qsTr("Coloured") }
        Swatch { fill: Theme.bg; edge: Theme.hot; label: qsTr("Hollow") }
        Note { text: Planner.r.key ?? "" }
    }
    Flow {
        Layout.fillWidth: true
        spacing: 8
        Repeater {
            model: Planner.lists.modes
            Btn {
                required property var modelData
                text: modelData.name
                chosen: Planner.v["u.mode"] === modelData.id
                onClicked: Planner.put("u.mode", modelData.id, false)
            }
        }
        Btn { text: Planner.r.side ? qsTr("View from above") : qsTr("View from the side"); onClicked: Planner.act("side") }
        Btn { text: Planner.playing ? qsTr("Pause waves") : qsTr("Play waves"); onClicked: Planner.togglePlaying() }
    }
    RowLayout {
        Layout.fillWidth: true
        spacing: 12
        Note { text: qsTr("Drag any mic or singer to where they really stand. Click an empty spot to clear the selection."); Layout.fillWidth: true }
        Btn { visible: Planner.r.moved === true; text: qsTr("Line singers up again"); onClicked: Planner.act("lineup") }
    }
    Note { text: Planner.r.note ?? ""; Layout.fillWidth: true }
    GridLayout {
        Layout.fillWidth: true
        columns: root.width > 560 ? 3 : 1
        columnSpacing: 20
        uniformCellWidths: true
        Field { Layout.fillWidth: true; label: qsTr("Frequency"); path: "u.lf"; step: 0.005; shown: Planner.r.freq ?? "" }
        Field { Layout.fillWidth: true; label: qsTr("Area width"); path: "area.w"; from: 4; to: 24; step: 1; unit: "m" }
        Field { Layout.fillWidth: true; label: qsTr("Area depth"); path: "area.d"; from: 3; to: 14; step: 1; unit: "m" }
    }
    Note { text: qsTr("Grid squares are 1 m. Area: %1").arg(Planner.r.area ?? "") }
}
