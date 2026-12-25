import QtQuick
import QtQuick.Layouts

Section {
    id: root
    property bool open: false

    Btn { text: root.open ? qsTr("Hide how this is calculated") : qsTr("How this is calculated, and its limits"); onClicked: root.open = !root.open }
    Note {
        visible: root.open
        Layout.fillWidth: true
        Layout.maximumWidth: 820
        text: qsTr("Each mic is an ideal first-order capsule. Shotguns add a 20 cm slotted tube that narrows the pattern as pitch rises. Each path has 1/r loss, travel time at 343 m/s, and the near-field term 1 + c/(j2\u03c0fr) on the gradient part, which is the proximity effect. Floor and back wall use image sources. Mics are added as complex numbers.")
    }
    Note {
        visible: root.open
        Layout.fillWidth: true
        Layout.maximumWidth: 820
        text: qsTr("Choosing a real model sets its published pattern type, and its sensitivity gives the preamp difference. The shape stays the ideal one for that type: makers publish measured polar plots as pictures, not data, so two supercardioids from different brands calculate the same.")
    }
    Note {
        visible: root.open
        Layout.fillWidth: true
        Layout.maximumWidth: 820
        text: qsTr("Colouration is the ripple other mics add between 200 Hz and 5 kHz, averaged over a third of an octave. Clean is up to 2.1 dB, the most a mic at exactly 3:1 can cause. Hollow is over 3.2 dB, roughly a second mic only 6 dB down. These limits are this tool's choice, not a standard.")
    }
    Note {
        visible: root.open
        Layout.fillWidth: true
        Layout.maximumWidth: 820
        text: qsTr("The wedge view assumes one mix in every wedge, soundcheck EQ that only cuts, a simplified wedge spread, and 15 dB as the best real-life rejection because the face and hand reflect sound into the mic. Real mics vary with frequency, and real rooms reflect more. Use the results to compare layouts, not as exact ring frequencies, and confirm by ear or with a measurement.")
    }
}
