import QtQuick

Text {
    property int level: 2
    color: Theme.ink
    font.pixelSize: level === 1 ? 30 : level === 2 ? 23 : 16
    font.weight: Font.Bold
    font.letterSpacing: level === 1 ? -0.6 : level === 2 ? -0.3 : 0
    wrapMode: Text.WordWrap
    Accessible.role: Accessible.Heading
    Accessible.name: text
}
