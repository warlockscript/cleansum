import QtQuick
import CleanSum

Rectangle {
    id: root
    visible: false
    width: Math.min(words.implicitWidth + 32, parent.width - 40)
    height: words.height + 22
    radius: 10
    color: Theme.ink
    Accessible.role: Accessible.AlertMessage
    Accessible.name: words.text

    Text { id: words; anchors.centerIn: parent; width: Math.min(implicitWidth, root.parent.width - 72); color: Theme.bg; font.pixelSize: 14; wrapMode: Text.WordWrap }
    Timer { id: hide; interval: 4500; onTriggered: root.visible = false }
    Connections {
        target: Planner
        function onMessage(text) {
            words.text = text;
            root.visible = true;
            hide.restart();
        }
    }
}
