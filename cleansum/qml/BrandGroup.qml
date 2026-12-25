import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

ColumnLayout {
    id: root
    required property var modelData
    property bool startOpen: false
    property bool open: startOpen
    signal used
    spacing: 0

    AbstractButton {
        id: head
        Layout.fillWidth: true
        implicitHeight: 44
        onClicked: root.open = !root.open
        Accessible.name: qsTr("%1, %2 mics, %3").arg(root.modelData.brand).arg(root.modelData.count).arg(root.open ? qsTr("open") : qsTr("closed"))
        background: Rectangle {
            radius: 8
            color: head.hovered || root.open ? Theme.panel : Theme.soft
            border.width: head.visualFocus ? 2 : 0
            border.color: Theme.wave
        }
        contentItem: RowLayout {
            spacing: 10
            Text { text: root.open ? "\u25be" : "\u25b8"; color: Theme.mute; font.pixelSize: 15; Layout.leftMargin: 14; Layout.preferredWidth: 14 }
            Text { text: root.modelData.brand; color: Theme.ink; font.pixelSize: 16; font.bold: true; Layout.fillWidth: true }
            Text { text: root.modelData.count; color: Theme.mute; font.pixelSize: 14; Layout.rightMargin: 14 }
        }
    }
    Loader {
        Layout.fillWidth: true
        Layout.leftMargin: 14
        Layout.rightMargin: 4
        active: root.open
        visible: active
        sourceComponent: ColumnLayout {
            spacing: 6
            Repeater {
                model: root.modelData.rows
                MicRow { onUsed: root.used() }
            }
        }
    }
}
