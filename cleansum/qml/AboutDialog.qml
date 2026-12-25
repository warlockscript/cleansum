import QtQuick
import QtQuick.Layouts
import CleanSum

Sheet {
    title: qsTr("%1 %2").arg(Planner.about.app).arg(Planner.about.version)
    width: Math.min(560, parent.width - 40)

    Note { Layout.fillWidth: true; font.pixelSize: 15; text: qsTr("Mic coverage, phase and feedback planner for live sound. Free, with no licence key and no internet connection needed.") }
    Text { Layout.fillWidth: true; color: Theme.ink; font.pixelSize: 15; font.bold: true; wrapMode: Text.WordWrap; text: qsTr("Developed by %1, Cebu City").arg(Planner.about.author) }
    Note { Layout.fillWidth: true; text: qsTr("Copyright 2026 %1. Free software under the GNU General Public License, version 3: you may use, share and change it. It comes with no warranty.").arg(Planner.about.author) }
    Btn { text: qsTr("Source code"); onClicked: Qt.openUrlExternally("https://github.com/warlockscript/cleansum") }
    Note { Layout.fillWidth: true; text: qsTr("Built with Qt and PySide6 (LGPL 3), Python and NumPy. Their licence texts are installed with the app.") }
    Note { Layout.fillWidth: true; text: qsTr("Microphone names and brands belong to their owners. Specs are copied from the pages linked in the list. No maker has endorsed this app.") }
}
