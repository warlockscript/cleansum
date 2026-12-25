import QtQuick
import QtQuick.Layouts
import CleanSum

ColumnLayout {
    id: root
    readonly property bool wide: width > 800
    spacing: 14

    Title { level: 1; text: qsTr("Overlap lets it happen. Arrival time makes it cancel."); Layout.fillWidth: true; Layout.maximumWidth: 900 }
    Note {
        Layout.fillWidth: true
        Layout.maximumWidth: 820
        font.pixelSize: 16
        text: qsTr("A polar pattern is a sensitivity map, not a sound field, so two patterns can't cancel each other. The trouble starts when one voice reaches two mics at different times and the console adds them. Physics calls it superposition: in step is constructive interference, out of step is destructive interference. Across all frequencies the result is comb filtering.")
    }
    GridLayout {
        Layout.fillWidth: true
        Layout.topMargin: 10
        columns: root.wide ? 2 : 1
        columnSpacing: 40
        rowSpacing: 16
        uniformCellWidths: true
        ColumnLayout {
            Layout.fillWidth: true
            Layout.alignment: Qt.AlignTop
            spacing: 10
            Field { Layout.fillWidth: true; label: qsTr("Extra distance to mic 2"); path: "y.dx"; from: 0; to: 300; step: 1; unit: "cm" }
            Field { Layout.fillWidth: true; label: qsTr("Mic 2 is quieter by"); path: "y.dl"; from: 0; to: 24; step: 0.5; unit: "dB" }
            Field { Layout.fillWidth: true; label: qsTr("Frequency"); path: "y.f"; from: 50; to: 4000; step: 10; unit: "Hz" }
            Check { path: "y.flip"; text: qsTr("Flip polarity of mic 2") }
        }
        ColumnLayout {
            Layout.fillWidth: true
            Layout.alignment: Qt.AlignTop
            spacing: 10
            Text { text: Planner.r.eq ?? ""; textFormat: Text.RichText; color: Theme.ink; font.pixelSize: 22; font.bold: true; wrapMode: Text.WordWrap; Layout.fillWidth: true }
            Note { text: Planner.r.whyText ?? ""; font.pixelSize: 16; Layout.fillWidth: true }
        }
    }
    GridLayout {
        Layout.fillWidth: true
        columns: root.wide ? 2 : 1
        columnSpacing: 40
        uniformCellWidths: true
        Section { Layout.alignment: Qt.AlignTop; title: qsTr("The two signals and their sum"); Chart { kind: "waves"; label: qsTr("Two sine waves and their sum"); Layout.preferredHeight: 310 } }
        Section { Layout.alignment: Qt.AlignTop; title: qsTr("As arrows (phasors)"); Chart { kind: "phasor"; label: qsTr("The two signals as arrows"); Layout.preferredHeight: 310 } }
    }
    Section { title: qsTr("Every frequency at once"); Chart { kind: "comb"; label: qsTr("Comb filter response"); Layout.preferredHeight: 270 } }
    Section {
        title: qsTr("What each part does")
        Repeater {
            model: [
                { name: qsTr("Overlapping patterns: both mics hear the voice at a similar level"), value: qsTr("Sets how deep") },
                { name: qsTr("Path difference: one mic is farther away"), value: qsTr("Sets which frequencies") },
                { name: qsTr("3:1 spacing: second mic about 9.5 dB down"), value: qsTr("Dips under 4 dB") },
                { name: qsTr("Polarity flip: a minus sign at every frequency, not a delay"), value: qsTr("Bass goes first") },
                { name: qsTr("Mics not mixed together (panned apart, or one muted)"), value: qsTr("No electrical cancellation") }
            ]
            RowLayout {
                id: part
                required property var modelData
                Layout.fillWidth: true
                spacing: 20
                Note { text: part.modelData.name; Layout.fillWidth: true; font.pixelSize: 15 }
                Text { text: part.modelData.value; color: Theme.ink; font.pixelSize: 15; font.bold: true }
            }
        }
    }
}
