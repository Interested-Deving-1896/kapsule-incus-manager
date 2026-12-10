// SPDX-License-Identifier: GPL-3.0-or-later
import QtQuick
import QtQuick.Controls as Controls
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.kcmutils
import org.openos.kapsule.kcm 1.0

SimpleKCM {
    id: root

    KimKcmClient {
        id: kim
        Component.onCompleted: refresh()
    }

    Kirigami.FormLayout {
        Controls.Label {
            Kirigami.FormData.label: i18n("Connection")
            text: kim.connected ? i18n("Connected to Kapsule Incus Manager")
                                : i18n("Kapsule Incus Manager is unavailable")
        }

        Controls.Button {
            Kirigami.FormData.label: i18n("Instances")
            text: i18n("Refresh")
            icon.name: "view-refresh"
            onClicked: kim.refresh()
        }

        Controls.Label {
            visible: kim.errorMessage.length > 0
            text: kim.errorMessage
            color: Kirigami.Theme.negativeTextColor
            wrapMode: Text.Wrap
            Layout.fillWidth: true
        }

        Controls.Label {
            text: i18n("Linux containers and virtual machines")
            font.bold: true
        }

        Controls.Label {
            visible: kim.instances.length === 0 && kim.connected
            text: i18n("No instances were returned by KIM.")
            opacity: 0.7
        }

        Repeater {
            model: kim.instances
            delegate: Kirigami.AbstractCard {
                Layout.fillWidth: true
                contentItem: RowLayout {
                    Controls.Label {
                        Layout.fillWidth: true
                        text: (modelData.name || i18n("Unnamed instance"))
                              + " — " + (modelData.type || i18n("Unknown type"))
                              + " — " + (modelData.status || i18n("Unknown status"))
                        elide: Text.ElideRight
                    }
                    Controls.Button {
                        text: i18n("Start")
                        enabled: kim.connected && modelData.status !== "Running"
                        onClicked: kim.changeState(modelData.name || "",
                                                   modelData.project || "", "start")
                    }
                    Controls.Button {
                        text: i18n("Stop")
                        enabled: kim.connected && modelData.status === "Running"
                        onClicked: kim.changeState(modelData.name || "",
                                                   modelData.project || "", "stop")
                    }
                }
            }
        }

        Kirigami.Separator {
            Kirigami.FormData.label: i18n("Android containers")
            Layout.fillWidth: true
        }

        Controls.Label {
            text: i18n("Waydroid is managed by KIM's Android-container provisioning backend. "
                       + "The current KIM D-Bus contract does not yet expose the Waydroid "
                       + "provisioning and lifecycle operations to this settings module.")
            wrapMode: Text.Wrap
            Layout.fillWidth: true
        }
    }
}
