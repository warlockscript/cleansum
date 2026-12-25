import QtQuick
import QtQuick.Layouts
import CleanSum

Section {
    id: root
    title: qsTr("Gain shading")
    intro: qsTr("0 dB is your normal setting on any console, not silence. Gain changes how far each lobe reaches, not its shape. Drag the dots to set each mic's gain, or shape them all with the slider. The lower curve shows how evenly the choir is picked up from left to right.")

    RowLayout {
        Layout.fillWidth: true
        spacing: 20
        Field { Layout.fillWidth: true; Layout.maximumWidth: 420; label: qsTr("Shape: outer mics lower, or centre lower"); path: "u.shade"; from: -12; to: 12; step: 0.5; unit: "dB" }
        Btn { text: qsTr("Flat"); onClicked: Planner.act("flat") }
        Btn { text: qsTr("Auto-balance"); onClicked: Planner.act("balance") }
    }
    Plot {
        id: plot
        Layout.fillWidth: true
        Layout.preferredHeight: 230
        kind: "gain"
        activeFocusOnTab: true
        Accessible.role: Accessible.Chart
        Accessible.name: qsTr("Gain of each mic. Up and down keys change the selected mic.")
        Keys.onUpPressed: Planner.nudgeGain(0.5)
        Keys.onDownPressed: Planner.nudgeGain(-0.5)
        MouseArea {
            anchors.fill: parent
            preventStealing: true
            property real startY
            onPressed: mouse => {
                startY = mapToItem(null, 0, 0).y;
                mouse.accepted = Planner.pressGain(plot, mouse.x, mouse.y);
            }
            onPositionChanged: mouse => Planner.dragGain(mapToItem(null, mouse.x, mouse.y).y - startY)
            onReleased: Planner.commit()
            onCanceled: Planner.commit()
        }
    }
    Title { level: 3; text: qsTr("Resulting pickup across the choir, dB") }
    Chart { kind: "even"; label: qsTr("Pickup from left to right"); Layout.preferredHeight: 170 }
    Title { level: 3; text: qsTr("Set these on the console") }
    Flow {
        Layout.fillWidth: true
        spacing: 10
        Repeater {
            model: (Planner.r.gains ?? []).length
            Rectangle {
                id: tile
                required property int index
                readonly property var item: Planner.r.gains[index] ?? { mic: "", gain: "", note: "" }
                width: item.note === "" ? 100 : 230
                height: item.note === "" ? 58 : 94
                radius: 8
                color: Theme.soft
                Column {
                    anchors.fill: parent
                    anchors.margins: 10
                    Note { text: tile.item.mic; font.pixelSize: 13 }
                    Text { text: tile.item.gain; color: Theme.ink; font.pixelSize: 17; font.bold: true }
                    Note { visible: text !== ""; width: parent.width; text: tile.item.note; font.pixelSize: 12 }
                }
            }
        }
    }
}
