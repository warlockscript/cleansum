import QtQuick
import QtQuick.Layouts
import CleanSum

ColumnLayout {
    id: root
    Layout.fillWidth: true
    spacing: 0

    Repeater {
        model: (Planner.r.issues ?? []).length
        RowLayout {
            id: row
            required property int index
            readonly property var item: Planner.r.issues[index] ?? { sev: "", title: "", text: "", action: "", button: "" }
            Layout.fillWidth: true
            Layout.topMargin: 8
            Layout.bottomMargin: 8
            spacing: 14
            Rectangle {
                Layout.alignment: Qt.AlignTop
                Layout.preferredWidth: 58
                Layout.preferredHeight: 26
                radius: 6
                color: row.item.sev === "Fix" ? Theme.accent : Theme.panel
                Text { anchors.centerIn: parent; text: row.item.sev; font.pixelSize: 13; font.bold: true; color: row.item.sev === "Fix" ? Theme.accentInk : Theme.ink }
            }
            ColumnLayout {
                spacing: 3
                Title { level: 3; text: row.item.title; Layout.fillWidth: true }
                Note { text: row.item.text; Layout.fillWidth: true }
            }
            Btn { visible: row.item.button !== ""; text: row.item.button; onClicked: Planner.act(row.item.action) }
        }
    }
}
