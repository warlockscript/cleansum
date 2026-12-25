import QtQuick
import QtQuick.Layouts

ColumnLayout {
    id: root
    property string title
    property string intro
    Layout.fillWidth: true
    Layout.topMargin: 34
    spacing: 12

    Rectangle { Layout.fillWidth: true; Layout.preferredHeight: 1; Layout.bottomMargin: 18; color: Theme.line; visible: root.title !== "" }
    Title { visible: text !== ""; text: root.title; Layout.fillWidth: true }
    Note { visible: text !== ""; text: root.intro; Layout.fillWidth: true; Layout.maximumWidth: 760; font.pixelSize: 15 }
}
