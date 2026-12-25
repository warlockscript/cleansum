import QtQuick
import QtQuick.Layouts

ColumnLayout {
    id: root
    required property var rows
    property int labelWidth: 170
    Layout.fillWidth: true
    spacing: 8

    Repeater {
        model: (root.rows ?? []).length
        RowLayout {
            id: row
            required property int index
            readonly property var item: root.rows[index] ?? { label: "", pct: 0, hot: false, value: "" }
            Layout.fillWidth: true
            spacing: 10
            Text { text: row.item.label; color: Theme.ink; font.pixelSize: 14; Layout.preferredWidth: root.labelWidth; elide: Text.ElideRight }
            Item {
                Layout.fillWidth: true
                Layout.preferredHeight: 18
                Rectangle { width: Math.max(2, parent.width * row.item.pct); height: parent.height; radius: 4; color: row.item.hot ? Theme.accent : Theme.plum }
            }
            Text { text: row.item.value; color: Theme.ink; font.pixelSize: 14; Layout.preferredWidth: 68; horizontalAlignment: Text.AlignRight }
        }
    }
}
