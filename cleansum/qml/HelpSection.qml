import QtQuick
import QtQuick.Layouts
import CleanSum

Section {
    id: root
    title: qsTr("Does another mic help?")
    intro: qsTr("The same singers, with 1 to 256 mics spread evenly across the front, 1 m out and 2.2 m high. The highlighted bar is your number of mics.")

    GridLayout {
        Layout.fillWidth: true
        columns: root.width > 800 ? 3 : 1
        columnSpacing: 32
        rowSpacing: 18
        uniformCellWidths: true
        ColumnLayout {
            Layout.fillWidth: true
            Title { level: 3; text: qsTr("Voices affected") }
            Note { text: qsTr("Coloured or hollow, of %1").arg(Planner.r.total ?? 0) }
            Chart { kind: "sweep0"; label: qsTr("Voices affected by number of mics"); Layout.preferredHeight: 190 }
        }
        ColumnLayout {
            Layout.fillWidth: true
            Title { level: 3; text: qsTr("Loudest to quietest singer") }
            Note { text: qsTr("dB, lower is more even") }
            Chart { kind: "sweep1"; label: qsTr("Evenness by number of mics"); Layout.preferredHeight: 190 }
        }
        ColumnLayout {
            Layout.fillWidth: true
            Title { level: 3; text: qsTr("Feedback margin lost") }
            Note { text: qsTr("dB, compared with one mic") }
            Chart { kind: "sweep2"; label: qsTr("Feedback margin lost by number of mics"); Layout.preferredHeight: 190 }
        }
    }
}
