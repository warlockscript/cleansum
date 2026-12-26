import QtQuick
import QtQuick.Layouts
import CleanSum

ColumnLayout {
    id: root
    signal libraryRequested
    readonly property bool has: Planner.r.hasMic === true
    spacing: 12

    Title { level: 3; text: Planner.r.micTitle ?? ""; font.pixelSize: 19 }
    Note { visible: !root.has; text: Planner.v["count.mics"] === 0 ? qsTr("Add a mic to start.") : qsTr("Click a mic on the map to select it."); Layout.fillWidth: true }
    Note { visible: root.has; text: Planner.r.micRead ?? ""; Layout.fillWidth: true }
    Btn {
        Layout.fillWidth: true
        enabled: root.has
        text: Planner.r.micModel ? Planner.r.micModel : qsTr("Choose a real mic model")
        onClicked: root.libraryRequested()
    }
    Pick { visible: root.has; Layout.fillWidth: true; label: qsTr("Type"); path: "mic.type"; options: Planner.lists.types }
    Pick { visible: root.has; Layout.fillWidth: true; label: qsTr("Polar pattern"); path: "mic.pattern"; options: Planner.lists.patterns }
    Pick { visible: root.has && Planner.r.stands === true; Layout.fillWidth: true; label: qsTr("Mounting"); path: "mic.mount"; options: Planner.lists.mounts }
    Field { visible: root.has; Layout.fillWidth: true; label: qsTr("Height from the floor"); path: "mic.z"; from: 0.1; to: Planner.r.topZ ?? 4; step: 0.05; unit: "m" }
    Field { visible: root.has; Layout.fillWidth: true; label: qsTr("Gain"); path: "mic.gain"; from: -18; to: 12; step: 0.5; unit: "dB" }
    Field { visible: root.has; Layout.fillWidth: true; label: qsTr("Tilt down"); path: "mic.tilt"; from: -90; to: 90; step: 1; unit: "\u00b0" }
    Field { visible: root.has; Layout.fillWidth: true; label: qsTr("Aim sideways"); path: "mic.az"; from: -180; to: 180; step: 1; unit: "\u00b0" }
    Field { visible: root.has; Layout.fillWidth: true; label: qsTr("Channel delay"); path: "mic.delay"; from: 0; to: 20; step: 0.1; unit: "ms" }
    Check { visible: root.has; path: "mic.flip"; text: qsTr("Polarity flipped") }
    Flow {
        Layout.fillWidth: true
        spacing: 8
        Btn { visible: root.has; text: Planner.v["mic.on"] === false ? qsTr("Unmute") : qsTr("Mute"); chosen: Planner.v["mic.on"] === false; onClicked: Planner.act("mute") }
        Btn { text: qsTr("Add mic"); onClicked: Planner.act("add") }
        Btn { visible: root.has; text: qsTr("Delete"); onClicked: Planner.act("del") }
    }
}
