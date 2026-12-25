import QtQuick
import QtQuick.Layouts
import CleanSum

Plot {
    id: root
    property string label
    Layout.fillWidth: true
    Layout.preferredHeight: 260
    Accessible.role: Accessible.Chart
    Accessible.name: label

    Rectangle {
        visible: root.tip !== ""
        x: Math.max(0, Math.min(root.width - width, root.tipX - width / 2))
        y: 0
        width: tipText.implicitWidth + 16
        height: tipText.implicitHeight + 8
        radius: 6
        color: Theme.ink
        Text { id: tipText; anchors.centerIn: parent; text: root.tip; color: Theme.bg; font.pixelSize: 13 }
    }
}
