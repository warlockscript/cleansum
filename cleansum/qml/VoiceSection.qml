import QtQuick
import QtQuick.Layouts
import CleanSum

Section {
    title: qsTr("What the mix does to one voice")
    intro: Planner.r.voice ?? ""

    Chart { kind: "resp"; label: qsTr("Frequency response of the selected voice"); Layout.preferredHeight: 280 }
    Flow {
        Layout.fillWidth: true
        spacing: 8
        Btn { text: qsTr("Play this layout"); strong: true; onClicked: Planner.play(false) }
        Btn { text: Planner.r.small ? qsTr("Play one mic per singer") : qsTr("Play one mic per section"); onClicked: Planner.play(true) }
        Check { path: "u.solo"; text: qsTr("Only the selected singer") }
    }
    Note { text: qsTr("Synthesised voices, matched in loudness. Use headphones."); Layout.fillWidth: true }
}
