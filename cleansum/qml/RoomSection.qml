import QtQuick
import QtQuick.Layouts
import CleanSum

Section {
    id: root
    readonly property bool choir: Planner.r.small !== true && Planner.r.nobody !== true
    title: qsTr("Singers and room")

    GridLayout {
        Layout.fillWidth: true
        columns: root.width > 800 ? 4 : 2
        columnSpacing: 28
        rowSpacing: 12
        uniformCellWidths: true
        Field { Layout.fillWidth: true; label: qsTr("Singers per section row"); visible: root.choir; path: "c.across"; from: 1; to: 8; step: 1 }
        Field { Layout.fillWidth: true; label: qsTr("Rows"); visible: root.choir; path: "c.rows"; from: 1; to: 6; step: 1 }
        Field { Layout.fillWidth: true; label: qsTr("Singer spacing"); visible: Planner.r.nobody !== true; path: "c.spacing"; from: 0.4; to: 1.2; step: 0.05; unit: "m" }
        Field { Layout.fillWidth: true; label: qsTr("Gap between sections"); visible: root.choir; path: "c.gap"; from: 0; to: 2; step: 0.1; unit: "m" }
        Field { Layout.fillWidth: true; label: qsTr("Row depth"); visible: root.choir; path: "c.depth"; from: 0.4; to: 1.5; step: 0.05; unit: "m" }
        Field { Layout.fillWidth: true; label: qsTr("Riser step"); visible: root.choir; path: "c.rise"; from: 0; to: 0.6; step: 0.05; unit: "m" }
        Field { Layout.fillWidth: true; label: qsTr("Floor reflection"); path: "room.floor"; step: 0.05; factor: 100; decimals: 0; unit: "%" }
        Field { Layout.fillWidth: true; label: qsTr("Back wall reflection"); path: "room.wall"; step: 0.05; factor: 100; decimals: 0; unit: "%" }
    }
}
