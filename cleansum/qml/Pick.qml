import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import CleanSum

ColumnLayout {
    id: root
    required property string label
    required property string path
    required property var options
    spacing: 4

    Note { text: root.label }
    ComboBox {
        id: box
        Layout.fillWidth: true
        implicitHeight: 38
        font.pixelSize: 14
        textRole: "name"
        valueRole: "id"
        model: root.options
        currentIndex: (model ?? []).findIndex(o => o.id === Planner.v[root.path])
        onActivated: Planner.put(root.path, currentValue, false)
        Accessible.name: root.label
        contentItem: Text {
            leftPadding: 12
            rightPadding: 30
            text: box.displayText
            font: box.font
            color: Theme.ink
            verticalAlignment: Text.AlignVCenter
            elide: Text.ElideRight
        }
        indicator: Text {
            x: box.width - width - 12
            y: (box.height - height) / 2
            text: "\u25be"
            color: Theme.mute
            font.pixelSize: 14
        }
        background: Rectangle {
            radius: 8
            color: Theme.bg
            border.width: box.visualFocus ? 2 : 1
            border.color: box.visualFocus ? Theme.wave : Theme.line
        }
        delegate: ItemDelegate {
            id: option
            required property var modelData
            required property int index
            width: ListView.view.width
            highlighted: box.highlightedIndex === index
            contentItem: Text {
                text: option.modelData.name
                font.pixelSize: 14
                font.bold: option.index === box.currentIndex
                color: Theme.ink
            }
            background: Rectangle { color: option.highlighted ? Theme.panel : Theme.bg }
        }
        popup: Popup {
            y: box.height + 4
            width: box.width
            padding: 1
            implicitHeight: Math.min(contentItem.implicitHeight + 2, 360)
            contentItem: ListView {
                clip: true
                implicitHeight: contentHeight
                model: box.popup.visible ? box.delegateModel : null
                currentIndex: box.highlightedIndex
                ScrollBar.vertical: ScrollBar {}
            }
            background: Rectangle { color: Theme.bg; border.color: Theme.line; radius: 8 }
        }
    }
}
