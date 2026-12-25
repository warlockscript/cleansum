import QtQuick
import QtQuick.Controls.Basic
import CleanSum

CheckBox {
    id: root
    required property string path
    font.pixelSize: 14
    padding: 4
    checked: Planner.v[path] === true
    onToggled: Planner.put(path, checked, false)
    indicator: Rectangle {
        x: root.leftPadding
        y: (root.height - height) / 2
        implicitWidth: 20
        implicitHeight: 20
        radius: 5
        color: root.checked ? Theme.plum : Theme.bg
        border.width: root.visualFocus ? 2 : 1
        border.color: root.visualFocus ? Theme.wave : root.checked ? Theme.plum : Theme.mute
        Text { anchors.centerIn: parent; visible: root.checked; text: "\u2713"; color: Theme.bg; font.pixelSize: 14; font.bold: true }
    }
    contentItem: Text {
        leftPadding: 28
        text: root.text
        font: root.font
        color: Theme.ink
        verticalAlignment: Text.AlignVCenter
        wrapMode: Text.WordWrap
    }
}
