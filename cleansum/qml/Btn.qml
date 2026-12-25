import QtQuick
import QtQuick.Controls.Basic

Button {
    id: root
    property bool chosen: false
    property bool strong: false
    font.pixelSize: 14
    font.weight: Font.Medium
    leftPadding: 14
    rightPadding: 14
    topPadding: 8
    bottomPadding: 8
    opacity: enabled ? 1 : 0.45
    Accessible.checkable: chosen
    Accessible.checked: chosen
    contentItem: Text {
        text: root.text
        font: root.font
        color: root.strong ? Theme.accentInk : root.chosen ? Theme.bg : Theme.ink
        horizontalAlignment: Text.AlignHCenter
        verticalAlignment: Text.AlignVCenter
        elide: Text.ElideRight
    }
    background: Rectangle {
        radius: 8
        color: root.strong ? Theme.accent : root.chosen ? Theme.plum : root.hovered ? Theme.panel : Theme.soft
        border.width: root.visualFocus ? 2 : 1
        border.color: root.visualFocus ? Theme.wave : root.strong || root.chosen ? color : Theme.line
    }
}
