import QtQuick
import QtQuick.Layouts
import CleanSum

GridLayout {
    id: root
    Layout.fillWidth: true
    columns: width > 720 ? 4 : 2
    columnSpacing: 20
    rowSpacing: 14

    Repeater {
        model: (Planner.r.figs ?? []).length
        ColumnLayout {
            id: cell
            required property int index
            readonly property var item: Planner.r.figs[index] ?? { value: "", label: "" }
            Layout.fillWidth: true
            Layout.preferredWidth: 1
            Layout.alignment: Qt.AlignTop
            spacing: 2
            Text { text: cell.item.value; color: Theme.ink; font.pixelSize: 30; font.weight: Font.Bold; font.letterSpacing: -0.5 }
            Note { text: cell.item.label; Layout.fillWidth: true }
        }
    }
}
