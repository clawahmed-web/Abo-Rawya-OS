import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: root
    width: 1280
    height: 720
    color: "#151b36"
    gradient: Gradient {
        GradientStop { position: 0; color: "#172142" }
        GradientStop { position: 0.55; color: "#43368e" }
        GradientStop { position: 1; color: "#12647a" }
    }
    property string feedback: ""
    Connections {
        target: sddm
        function onLoginFailed() { root.feedback = qsTr("Sign-in failed. Try again."); password.clear(); password.forceActiveFocus() }
    }
    Rectangle {
        anchors.centerIn: parent
        width: Math.min(parent.width - 40, 440)
        height: 490
        radius: 30
        color: "#e91d2547"
        border.color: "#777cca"
        ColumnLayout {
            anchors.fill: parent
            anchors.margins: 36
            spacing: 14
            Image {
                source: "file:///usr/share/pixmaps/abo-rawya.svg"
                Layout.alignment: Qt.AlignHCenter
                Layout.preferredWidth: 92
                Layout.preferredHeight: 92
            }
            Label { text: "Abo Rawya OS"; font.pixelSize: 27; color: "white"; Layout.alignment: Qt.AlignHCenter }
            Label { text: qsTr("Welcome to your workspace"); color: "#c1cdec"; Layout.alignment: Qt.AlignHCenter }
            TextField { id: username; placeholderText: qsTr("Username"); text: userModel.lastUser; Layout.fillWidth: true; selectByMouse: true }
            TextField {
                id: password
                placeholderText: qsTr("Password")
                echoMode: TextInput.Password
                Layout.fillWidth: true
                onAccepted: signIn.clicked()
            }
            ComboBox {
                id: sessions
                Layout.fillWidth: true
                model: sessionModel
                textRole: "name"
                currentIndex: Math.max(0, sessionModel.lastIndex)
            }
            Button {
                id: signIn
                text: qsTr("Sign in")
                Layout.fillWidth: true
                enabled: username.text.length > 0 && sessions.currentIndex >= 0
                onClicked: { root.feedback = ""; sddm.login(username.text, password.text, sessions.currentIndex) }
            }
            Label { text: root.feedback; color: "#ffb1c2"; wrapMode: Text.WordWrap; Layout.fillWidth: true }
            Item { Layout.fillHeight: true }
        }
    }
}
