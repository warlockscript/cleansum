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
    title: Planner.fileName === "" ? "CleanSum" : Planner.fileName + " - CleanSum"
    color: Theme.bg
    onJumpChanged: scroll.contentY = Math.max(0, Math.min(jump, scroll.contentHeight - scroll.height))

    function file(what: string) {
        if (what === "new")
            Planner.new();
        else if (what === "open")
            openDialog.open();
        else if (what === "saveAs" || (what === "save" && !Planner.save()))
            saveDialog.open();
        else if (what === "export")
            Planner.page === "why" ? Planner.message(qsTr("Export works on the two pages with a map.")) : exportDialog.open();
        else if (what === "exit")
            window.close();
    }
    signal exportRequested(url to, string ending)

    header: Header {
        onLibraryRequested: library.open()
        onFileRequested: what => window.file(what)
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
    FileDialog {
        id: exportDialog
        title: qsTr("Export a report")
        fileMode: FileDialog.SaveFile
        nameFilters: [qsTr("PDF (*.pdf)"), qsTr("Web page (*.html)")]
        onAccepted: window.exportRequested(selectedFile, selectedNameFilter.index === 1 ? ".html" : ".pdf")
    }
    // On a Mac, Qt reads Ctrl here as the Command key.
    Shortcut { sequence: "Ctrl+N"; onActivated: window.file("new") }
    Shortcut { sequence: "Ctrl+O"; onActivated: window.file("open") }
    Shortcut { sequence: "Ctrl+S"; onActivated: window.file("save") }
    Shortcut { sequence: "Ctrl+Shift+S"; onActivated: window.file("saveAs") }
    Shortcut { sequence: "Ctrl+E"; onActivated: window.file("export") }
    Shortcut { sequence: "Ctrl+Q"; onActivated: window.file("exit") }
    Shortcut { sequence: "Ctrl+Z"; onActivated: Planner.undo() }
    Shortcut { sequences: ["Ctrl+Y", "Ctrl+Shift+Z"]; onActivated: Planner.redo() }
}
