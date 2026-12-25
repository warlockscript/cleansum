import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import CleanSum

Sheet {
    id: root
    title: qsTr("Microphones")
    width: Math.min(860, parent.width - 40)
    height: parent.height - 40
    property string kind: ""
    onOpened: search.forceActiveFocus()

    Note {
        Layout.fillWidth: true
        text: qsTr("%1 models, %2 with figures checked against the maker's own page. Use sets the selected mic's type and pattern; sensitivity sets the preamp difference shown under Gain shading.").arg(Planner.about.mics).arg(Planner.about.checked)
    }
    TextField {
        id: search
        Layout.fillWidth: true
        implicitHeight: 40
        leftPadding: 14
        font.pixelSize: 15
        color: Theme.ink
        placeholderText: qsTr("Search brand, model or pattern")
        placeholderTextColor: Theme.mute
        Accessible.name: placeholderText
        onTextChanged: wait.restart()
        background: Rectangle { radius: 8; color: Theme.bg; border.width: search.activeFocus ? 2 : 1; border.color: search.activeFocus ? Theme.wave : Theme.line }
        Timer { id: wait; interval: 180; onTriggered: Planner.search(search.text, root.kind) }
    }
    Flow {
        Layout.fillWidth: true
        spacing: 6
        Repeater {
            model: Planner.lists.kinds
            Btn {
                required property var modelData
                text: modelData.name
                chosen: root.kind === modelData.id
                onClicked: {
                    root.kind = modelData.id;
                    Planner.search(search.text, root.kind);
                }
            }
        }
    }
    ListView {
        id: list
        Layout.fillWidth: true
        Layout.fillHeight: true
        clip: true
        spacing: 6
        acceptedButtons: Qt.NoButton
        cacheBuffer: 4000
        model: Planner.brands
        ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }
        delegate: BrandGroup {
            width: ListView.view.width - 14
            startOpen: list.count < 3
            onUsed: root.close()
        }
        Note { anchors.centerIn: parent; visible: list.count === 0; text: qsTr("No mic matches. Try fewer words, or another group.") }
    }
}
