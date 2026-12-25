import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

Popup {
    id: root
    property string title
    default property alias content: body.data
    parent: Overlay.overlay
    anchors.centerIn: parent
    modal: true
    focus: true
    padding: 22
    Overlay.modal: Rectangle { color: "#99100814" }
    background: Rectangle { color: Theme.bg; radius: 14; border.color: Theme.line }
    contentItem: ColumnLayout {
        id: body
        spacing: 12
        RowLayout {
            Title { text: root.title; Layout.fillWidth: true }
            Btn { text: qsTr("Close"); onClicked: root.close() }
        }
    }
}
