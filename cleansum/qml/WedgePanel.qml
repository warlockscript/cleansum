import QtQuick
import QtQuick.Layouts
import CleanSum

ColumnLayout {
    id: root
    signal libraryRequested
    readonly property bool person: Planner.r.isPerf === true
    readonly property string mic: Planner.v["perf.type"] ?? "wireless"
    spacing: 12

    Title { level: 3; text: Planner.r.pickTitle ?? ""; font.pixelSize: 19 }
    Note { text: Planner.r.pickRead ?? ""; Layout.fillWidth: true }
    Btn {
        visible: root.person
        Layout.fillWidth: true
        text: Planner.r.pickModel ? Planner.r.pickModel : qsTr("Choose a real mic model")
        onClicked: root.libraryRequested()
    }
    Pick { visible: root.person; Layout.fillWidth: true; label: qsTr("Type"); path: "perf.type"; options: Planner.lists.perfTypes }
    Pick { visible: root.person; Layout.fillWidth: true; label: qsTr("How it is held"); path: "perf.pose"; options: Planner.lists.poses[root.mic] }
    Pick { visible: root.person; Layout.fillWidth: true; label: qsTr("Polar pattern"); path: "perf.pattern"; options: Planner.lists.perfPatterns }
    Field { visible: root.person; Layout.fillWidth: true; label: qsTr("Extra gain"); path: "perf.trim"; from: -12; to: 12; step: 0.5; unit: "dB" }
    Field { visible: root.person; Layout.fillWidth: true; label: qsTr("Turned away"); path: "perf.turn"; from: -180; to: 180; step: 5; unit: "\u00b0" }
    Btn { visible: root.person; text: Planner.v["perf.on"] === false ? qsTr("Unmute") : qsTr("Mute"); chosen: Planner.v["perf.on"] === false; onClicked: Planner.act("pmute") }
    Rectangle { Layout.fillWidth: true; Layout.preferredHeight: 1; color: Theme.line }
    Field { Layout.fillWidth: true; label: qsTr("Margin left at soundcheck"); path: "w.margin"; from: 3; to: 20; step: 0.5; unit: "dB" }
    Field { Layout.fillWidth: true; label: qsTr("Mouth to handheld"); path: "w.reach"; from: 2; to: 30; step: 1; unit: "cm" }
    Check { path: "w.automix"; text: qsTr("Automixer (shares gain)") }
    Flow {
        Layout.fillWidth: true
        spacing: 8
        Btn { text: qsTr("Add mic"); onClicked: Planner.act("wadd") }
        Btn { text: qsTr("Add wedge"); onClicked: Planner.act("wedge") }
        Btn { text: qsTr("Delete"); onClicked: Planner.act("wdel") }
    }
}
