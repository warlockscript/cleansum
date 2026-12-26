import QtQuick
import QtQuick.Layouts
import CleanSum

ColumnLayout {
    id: root
    signal libraryRequested
    readonly property bool wide: width > 900
    spacing: 14

    Title { level: 1; text: Planner.r.head ?? ""; Layout.fillWidth: true }
    Note { text: Planner.r.sub ?? ""; font.pixelSize: 16; Layout.fillWidth: true }
    Flow {
        Layout.fillWidth: true
        spacing: 8
        Note { text: qsTr("Who is singing"); height: 34; rightPadding: 8; verticalAlignment: Text.AlignVCenter }
        Repeater {
            model: Planner.lists.groups
            Btn {
                required property var modelData
                text: modelData.name
                chosen: Planner.v["c.group"] === modelData.id
                onClicked: Planner.put("c.group", modelData.id, false)
            }
        }
    }
    Flow {
        Layout.fillWidth: true
        spacing: 8
        Btn { text: qsTr("12 across the front"); onClicked: Planner.act("p12") }
        Btn { visible: Planner.r.small !== true; text: qsTr("12 in three rows"); onClicked: Planner.act("p12r") }
        Btn { text: Planner.r.each ?? ""; strong: true; onClicked: Planner.act("each") }
        Btn { text: qsTr("Stereo pair"); onClicked: Planner.act("p2") }
        Btn { text: qsTr("All on stands"); onClicked: Planner.act("stand") }
        Btn { text: qsTr("All hanging"); onClicked: Planner.act("hang") }
    }
    GridLayout {
        Layout.fillWidth: true
        columns: root.wide ? 2 : 1
        columnSpacing: 24
        Field { Layout.fillWidth: true; Layout.maximumWidth: root.wide ? 310 : 100000; label: qsTr("Number of mics"); path: "count.mics"; from: 1; to: 24; step: 1 }
        Note { Layout.fillWidth: true; text: qsTr("Changing the number spaces the mics evenly across the singers, at the selected mic's height. Type a number for more than 24, up to 64.") }
    }
    GridLayout {
        Layout.fillWidth: true
        columns: root.wide ? 2 : 1
        columnSpacing: 32
        rowSpacing: 20
        ChoirMap { Layout.fillWidth: true; Layout.alignment: Qt.AlignTop }
        MicPanel {
            Layout.preferredWidth: root.wide ? 310 : root.width
            Layout.minimumWidth: root.wide ? 310 : 0
            Layout.maximumWidth: root.wide ? 310 : 100000
            Layout.alignment: Qt.AlignTop
            onLibraryRequested: root.libraryRequested()
        }
    }
    Figures {}
    GainSection { visible: Planner.r.nobody !== true }
    HelpSection { visible: Planner.r.nobody !== true }
    Section { title: qsTr("Checks on this layout"); Issues {} }
    VoiceSection { visible: Planner.r.nobody !== true }
    CapsuleSection {}
    RoomSection {}
}
