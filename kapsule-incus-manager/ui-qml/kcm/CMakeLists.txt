# SPDX-License-Identifier: GPL-3.0-or-later
kcmutils_add_qml_kcm(kcm_kapsule SOURCES kcm_kapsule.cpp)

target_link_libraries(kcm_kapsule
    PRIVATE
        Qt6::Core
        Qt6::DBus
        KF6::CoreAddons
        KF6::I18n
        KF6KCMUtilsQuick
)
