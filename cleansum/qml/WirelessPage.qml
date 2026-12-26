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
        Btn { text: qsTr("20 open, 16 lowered"); onClicked: Planner.act("w20") }
        Btn { text: qsTr("20 open, all singing"); onClicked: Planner.act("w20s") }
        Btn { text: qsTr("Only 4 open"); strong: true; onClicked: Planner.act("w4") }
        Btn { text: qsTr("1 wired, as at soundcheck"); onClicked: Planner.act("w1") }
    }
    GridLayout {
        Layout.fillWidth: true
        columns: root.wide ? 2 : 1
        columnSpacing: 24
        Field { Layout.fillWidth: true; Layout.maximumWidth: root.wide ? 310 : 100000; label: qsTr("Number of mics"); path: "count.perfs"; from: 1; to: 40; step: 1 }
        Note { Layout.fillWidth: true; text: qsTr("New mics copy the selected one and fill free places on the stage. Type a number for more than 40, up to 64.") }
    }
    GridLayout {
        Layout.fillWidth: true
        columns: root.wide ? 2 : 1
        columnSpacing: 32
        rowSpacing: 20
        ColumnLayout {
            id: left
            Layout.fillWidth: true
            Layout.alignment: Qt.AlignTop
            spacing: 12
            Item {
                id: frame
                readonly property real shape: (Planner.r.mapD ?? 8) / (Planner.r.mapW ?? 12)
                Layout.fillWidth: true
                Layout.preferredHeight: Math.min(width * shape, 560)
                StageMap {
                    anchors.horizontalCenter: parent.horizontalCenter
                    width: Math.min(frame.width, 560 / frame.shape)
                    height: width * frame.shape
                    kind: "wire"
                    label: qsTr("Stage map. Arrow keys move the selected performer or wedge.")
                }
            }
            Flow {
                Layout.fillWidth: true
                spacing: 16
                Swatch { fill: Theme.ink; label: qsTr("Open mic") }
                Swatch { fill: Theme.bg; edge: Theme.mute; label: qsTr("Muted") }
                Note { text: qsTr("+ marks the soundcheck spot") }
            }
            Note { Layout.fillWidth: true; text: qsTr("Coral areas: an open mic there feeds the wedges harder than the soundcheck mic did.") }
            GridLayout {
                Layout.fillWidth: true
                columns: 2
                columnSpacing: 20
                uniformCellWidths: true
                Field { Layout.fillWidth: true; label: qsTr("Stage width"); path: "warea.w"; from: 4; to: 24; step: 1; unit: "m" }
                Field { Layout.fillWidth: true; label: qsTr("Stage depth"); path: "warea.d"; from: 3; to: 16; step: 1; unit: "m" }
            }
            Note { text: qsTr("Grid squares are 1 m. Area: %1").arg(Planner.r.area ?? "") }
        }
        WedgePanel {
            Layout.preferredWidth: root.wide ? 310 : root.width
            Layout.minimumWidth: root.wide ? 310 : 0
            Layout.maximumWidth: root.wide ? 310 : 100000
            Layout.alignment: Qt.AlignTop
            onLibraryRequested: root.libraryRequested()
        }
    }
    Figures {}
    Section {
        title: qsTr("The tuning only fits the mic it was done with")
        intro: qsTr("Loop gain from the mics, through the console and wedges, back to the mics. Where it goes above 0 dB, the system can ring.")
        Chart { kind: "loop"; label: qsTr("Loop gain by frequency"); Layout.preferredHeight: 300 }
    }
    Section {
        title: qsTr("Same cardioid, wired and wireless")
        intro: qsTr("The radio link doesn't feed back. If the capsule, gain and position match, the margin is identical. What changes is how the mic is used. Each bar is one mic alone, 1.5 m from one wedge.")
        BarRows { rows: Planner.r.ladder; labelWidth: 210 }
        Note { text: Planner.r.ladderNote ?? ""; Layout.fillWidth: true }
        Note { Layout.fillWidth: true; text: qsTr("A supercardioid head rejects best at about 125 degrees, not directly behind, so swapping heads can also move the null off the wedge.") }
    }
    Section {
        title: qsTr("Which mics use up the margin")
        intro: qsTr("Share of the total feedback energy.")
        BarRows { rows: Planner.r.share }
    }
    Section { title: qsTr("What to do"); Issues {} }
}
