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
        Component.onCompleted: {
            refresh()
            refreshWaydroid()
        }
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
            onClicked: {
                kim.refresh()
                kim.refreshWaydroid()
            }
        }

        Controls.Label {
            visible: kim.errorMessage.length > 0
            text: kim.errorMessage
            color: Kirigami.Theme.negativeTextColor
            wrapMode: Text.Wrap
            Layout.fillWidth: true
        }

        Controls.Label {
            visible: kim.statusMessage.length > 0
            text: kim.statusMessage
            color: Kirigami.Theme.positiveTextColor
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
            Kirigami.FormData.label: i18n("Android containers (Waydroid)")
            Layout.fillWidth: true
        }

        Controls.Label {
            text: i18n("Provision a Waydroid Android container through KIM.")
            wrapMode: Text.Wrap
            Layout.fillWidth: true
        }

        Controls.TextField {
            id: androidName
            Kirigami.FormData.label: i18n("Container name")
            placeholderText: i18n("e.g. android")
            Layout.fillWidth: true
        }

        Controls.ComboBox {
            id: imageType
            Kirigami.FormData.label: i18n("Android image")
            model: [
                { text: i18n("Vanilla"), value: "VANILLA" },
                { text: i18n("Google Apps"), value: "GAPPS" }
            ]
            textRole: "text"
            valueRole: "value"
        }

        Controls.ComboBox {
            id: architecture
            Kirigami.FormData.label: i18n("Architecture")
            model: ["x86_64", "arm64"]
        }

        Controls.CheckBox {
            id: gpu
            Kirigami.FormData.label: i18n("Graphics")
            text: i18n("Enable GPU passthrough")
        }

        Controls.Button {
            Kirigami.FormData.label: i18n("Create Android container")
            text: i18n("Provision Waydroid")
            enabled: kim.connected && androidName.text.trim().length > 0
            onClicked: kim.createWaydroidContainer(
                androidName.text, imageType.currentValue, architecture.currentText, gpu.checked)
        }

        Controls.Label {
            visible: kim.waydroidInstances.length === 0 && kim.connected
            text: i18n("No Waydroid containers were found.")
            opacity: 0.7
        }

        Repeater {
            model: kim.waydroidInstances
            delegate: Kirigami.AbstractCard {
                Layout.fillWidth: true
                contentItem: RowLayout {
                    Controls.Label {
                        Layout.fillWidth: true
                        text: (modelData.name || i18n("Unnamed Android container"))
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
    }
}
