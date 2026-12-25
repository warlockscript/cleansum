import QtQuick

Row {
    id: root
    property color fill
    property color edge: fill
    property string label
    spacing: 6
    Rectangle { width: 14; height: 14; radius: 7; color: root.fill; border.width: 2; border.color: root.edge; anchors.verticalCenter: parent.verticalCenter }
    Note { text: root.label; wrapMode: Text.NoWrap }
}
