import QtQuick
import QtQuick.Layouts
import CleanSum

Rectangle {
    id: root
    signal libraryRequested
    signal fileRequested(string what)
    signal aboutRequested
    implicitHeight: bar.implicitHeight + 20
    color: Theme.bg

    Flow {
        id: bar
        anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter; margins: 24 }
        spacing: 8
        Title { text: "CleanSum"; rightPadding: 16; height: 36; verticalAlignment: Text.AlignVCenter }
        Btn { text: qsTr("Choir mics"); chosen: Planner.page === "choir"; onClicked: Planner.setPage("choir") }
        Btn { text: qsTr("Wireless and wedges"); chosen: Planner.page === "wireless"; onClicked: Planner.setPage("wireless") }
        Btn { text: qsTr("Why it cancels"); chosen: Planner.page === "why"; onClicked: Planner.setPage("why") }
        Item { width: 16; height: 1 }
        Btn { text: qsTr("Microphones"); onClicked: root.libraryRequested() }
        Btn { text: qsTr("New"); onClicked: root.fileRequested("new") }
        Btn {
            id: file
            text: qsTr("File") + " \u25be"
            onClicked: menu.opened ? menu.close() : menu.open()
            FileMenu { id: menu; y: file.height + 4; closePolicy: FileMenu.CloseOnEscape | FileMenu.CloseOnPressOutsideParent; onChosen: what => root.fileRequested(what) }
        }
        Btn { text: qsTr("Undo"); enabled: Planner.canUndo; onClicked: Planner.undo() }
        Btn { text: qsTr("Redo"); enabled: Planner.canRedo; onClicked: Planner.redo() }
        Btn { text: Planner.dark ? qsTr("Light") : qsTr("Dark"); onClicked: Planner.toggleTheme() }
        Btn { text: qsTr("About"); onClicked: root.aboutRequested() }
    }
    Rectangle { anchors { left: parent.left; right: parent.right; bottom: parent.bottom } height: 1; color: Theme.line }
}
