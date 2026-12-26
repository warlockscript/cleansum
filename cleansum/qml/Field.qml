import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import CleanSum

ColumnLayout {
    id: root
    required property string label
    required property string path
    property real from: 0
    property real to: 1
    property real step: 0.1
    property int decimals: step >= 1 ? 0 : step >= 0.1 ? 1 : 2
    property real factor: 1
    property string unit: ""
    property string shown: ""
    readonly property real value: Number(Planner.v[path] ?? 0)
    spacing: 2

    RowLayout {
        spacing: 6
        Note { text: root.label; Layout.fillWidth: true }
        TextField {
            visible: root.shown === ""
            Layout.preferredWidth: 58
            padding: 3
            rightPadding: 6
            horizontalAlignment: TextInput.AlignRight
            font.pixelSize: 14
            color: Theme.ink
            selectByMouse: true
            text: (root.value * root.factor).toFixed(root.decimals)
            Accessible.name: root.label
            onAccepted: focus = false // so that Ctrl+Z undoes the plan, not the typing
            onEditingFinished: {
                const n = parseFloat(text.replace(",", "."));
                if (!isNaN(n) && text !== (root.value * root.factor).toFixed(root.decimals))
                    Planner.put(root.path, n / root.factor, false);
                text = Qt.binding(() => (root.value * root.factor).toFixed(root.decimals));
            }
            background: Rectangle {
                radius: 6
                color: Theme.bg
                border.width: parent.activeFocus ? 2 : 1
                border.color: parent.activeFocus ? Theme.wave : Theme.line
            }
        }
        Text { visible: root.shown === "" && root.unit !== ""; text: root.unit; color: Theme.mute; font.pixelSize: 13; Layout.minimumWidth: 22 }
        Text { visible: root.shown !== ""; text: root.shown; color: Theme.ink; font.pixelSize: 14; font.bold: true }
    }
    Slider {
        id: slider
        Layout.fillWidth: true
        implicitHeight: 26
        from: root.from
        to: root.to
        stepSize: root.step
        value: root.value
        onMoved: Planner.put(root.path, value, pressed)
        onPressedChanged: if (!pressed) Planner.commit()
        Accessible.name: root.label
        background: Rectangle {
            x: slider.leftPadding
            y: (slider.height - height) / 2
            width: slider.availableWidth
            height: 4
            radius: 2
            color: Theme.line
            Rectangle {
                width: slider.visualPosition * parent.width
                height: parent.height
                radius: 2
                color: Theme.plum
            }
        }
        handle: Rectangle {
            x: slider.leftPadding + slider.visualPosition * (slider.availableWidth - width)
            y: (slider.height - height) / 2
            implicitWidth: 18
            implicitHeight: 18
            radius: 9
            color: Theme.plum
            border.width: slider.visualFocus ? 3 : 2
            border.color: slider.visualFocus ? Theme.wave : Theme.bg
        }
    }
}
