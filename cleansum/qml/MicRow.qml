import QtQuick
import QtQuick.Layouts
import CleanSum

ColumnLayout {
    id: root
    required property var modelData
    signal used
    Layout.fillWidth: true
    spacing: 4

    Text { visible: root.modelData.heading !== ""; text: root.modelData.heading; color: Theme.plum; font.pixelSize: 14; font.bold: true; Layout.topMargin: 10 }
    RowLayout {
        Layout.fillWidth: true
        spacing: 12
        ColumnLayout {
            spacing: 1
            Text { text: root.modelData.model; color: Theme.ink; font.pixelSize: 15; font.weight: Font.DemiBold; Layout.fillWidth: true; elide: Text.ElideRight }
            Note { text: root.modelData.specs; Layout.fillWidth: true; font.pixelSize: 13 }
            Note { visible: text !== ""; text: root.modelData.note; Layout.fillWidth: true; font.pixelSize: 13 }
            Text { visible: !root.modelData.checked; text: qsTr("Not checked against the maker's page"); color: Theme.hot; font.pixelSize: 13 }
        }
        Btn { text: qsTr("Source"); onClicked: Qt.openUrlExternally(root.modelData.source); Accessible.name: qsTr("Open the source page for %1").arg(root.modelData.model) }
        Btn { text: qsTr("All mics"); onClicked: { Planner.useMic(root.modelData.id, true); root.used(); } }
        Btn { text: qsTr("Use"); strong: true; onClicked: { Planner.useMic(root.modelData.id, false); root.used(); } }
    }
    Rectangle { Layout.fillWidth: true; Layout.preferredHeight: 1; Layout.topMargin: 4; color: Theme.line }
}
