import QtQuick
import QtQuick.Controls.Basic
import CleanSum

Menu {
    id: root
    signal chosen(string what)
    width: 230
    padding: 6
    background: Rectangle { color: Theme.bg; border.color: Theme.line; radius: 8 }

    component Entry: MenuItem {
        id: entry
        required property string keys
        required property string what
        implicitHeight: 38
        Accessible.name: text
        onTriggered: root.chosen(what)
        contentItem: Item {
            Text { anchors.verticalCenter: parent.verticalCenter; x: 6; text: entry.text; color: Theme.ink; font.pixelSize: 14 }
            Text {
                anchors { verticalCenter: parent.verticalCenter; right: parent.right; rightMargin: 6 }
                text: Qt.platform.os === "osx" ? entry.keys.replace("Ctrl", "Cmd") : entry.keys
                color: Theme.mute
                font.pixelSize: 13
            }
        }
        background: Rectangle { radius: 6; color: entry.highlighted ? Theme.panel : "transparent" }
    }
    Entry { text: qsTr("New"); keys: "Ctrl+N"; what: "new" }
    Entry { text: qsTr("Open…"); keys: "Ctrl+O"; what: "open" }
    Entry { text: qsTr("Save"); keys: "Ctrl+S"; what: "save" }
    Entry { text: qsTr("Save as…"); keys: "Ctrl+Shift+S"; what: "saveAs" }
    Entry { text: qsTr("Export PDF or HTML…"); keys: "Ctrl+E"; what: "export" }
    Entry { text: qsTr("Exit"); keys: "Ctrl+Q"; what: "exit" }
}
