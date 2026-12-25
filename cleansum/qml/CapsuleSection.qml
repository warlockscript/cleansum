import QtQuick
import QtQuick.Layouts
import CleanSum

Section {
    id: root
    title: Planner.r.patternTitle ?? ""
    visible: Planner.r.hasMic === true
    intro: qsTr("An ideal capsule of this type, at the frequency chosen on the map. Shotguns get narrower as the pitch rises. A real model's measured plot, from its maker, will differ.")

    GridLayout {
        Layout.fillWidth: true
        columns: root.width > 760 ? 2 : 1
        columnSpacing: 40
        uniformCellWidths: true
        Plot {
            Layout.fillWidth: true
            Layout.preferredHeight: 320
            kind: "polar"
            Accessible.role: Accessible.Chart
            Accessible.name: qsTr("Polar pattern")
        }
        ColumnLayout {
            Layout.fillWidth: true
            Layout.alignment: Qt.AlignTop
            spacing: 0
            Repeater {
                model: (Planner.r.caps ?? []).length
                ColumnLayout {
                    id: line
                    required property int index
                    readonly property var item: Planner.r.caps[index] ?? { name: "", value: "" }
                    spacing: 0
                    RowLayout {
                        Layout.topMargin: 9
                        Layout.bottomMargin: 9
                        Note { text: line.item.name; Layout.fillWidth: true }
                        Text { text: line.item.value; color: Theme.ink; font.pixelSize: 15; font.bold: true }
                    }
                    Rectangle { Layout.fillWidth: true; Layout.preferredHeight: 1; color: Theme.line }
                }
            }
        }
    }
}
