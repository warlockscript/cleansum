import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Dialogs
import QtQuick.Layouts
import CleanSum

ApplicationWindow {
    id: window
    property alias showLibrary: library.visible
    property alias showAbout: about.visible
    property alias showOpen: openDialog.visible
    property real jump: 0
    width: 1240
    height: 860
    minimumWidth: 720
    minimumHeight: 520
    visible: true
    title: qsTr("CleanSum")
    color: Theme.bg
    onJumpChanged: scroll.contentY = Math.max(0, Math.min(jump, scroll.contentHeight - scroll.height))

    header: Header {
        onLibraryRequested: library.open()
        onOpenRequested: openDialog.open()
        onSaveRequested: saveDialog.open()
        onAboutRequested: about.open()
    }

    Flickable {
        id: scroll
        anchors.fill: parent
        contentHeight: page.implicitHeight + 90
        acceptedButtons: Qt.NoButton
        boundsBehavior: Flickable.StopAtBounds
        ScrollBar.vertical: ScrollBar {}

        ColumnLayout {
            id: page
            width: Math.min(1140, scroll.width - 60)
            x: (scroll.width - width) / 2
            y: 30
            Loader { active: Planner.page === "choir"; visible: active; Layout.fillWidth: true; sourceComponent: ChoirPage { onLibraryRequested: library.open() } }
            Loader { active: Planner.page === "wireless"; visible: active; Layout.fillWidth: true; sourceComponent: WirelessPage { onLibraryRequested: library.open() } }
            Loader { active: Planner.page === "why"; visible: active; Layout.fillWidth: true; sourceComponent: WhyPage {} }
            LimitsSection {}
        }
    }
    Connections {
        target: Planner
        property string shown: "choir"
        function onChanged() {
            if (shown !== Planner.page) {
                shown = Planner.page;
                scroll.contentY = 0;
            }
        }
    }
    Toast { anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 24 } }

    LibraryDialog { id: library }
    AboutDialog { id: about }
    FileDialog {
        id: openDialog
        title: qsTr("Open a plan")
        nameFilters: [qsTr("CleanSum plans (*.cleansum)"), qsTr("All files (*)")]
        onAccepted: Planner.openFrom(selectedFile)
    }
    FileDialog {
        id: saveDialog
        title: qsTr("Save the plan")
        fileMode: FileDialog.SaveFile
        defaultSuffix: "cleansum"
        nameFilters: [qsTr("CleanSum plans (*.cleansum)")]
        onAccepted: Planner.saveTo(selectedFile)
    }
    Shortcut { sequences: [StandardKey.Undo]; onActivated: Planner.undo() }
    Shortcut { sequences: [StandardKey.Open]; onActivated: openDialog.open() }
    Shortcut { sequences: [StandardKey.Save]; onActivated: saveDialog.open() }
}
