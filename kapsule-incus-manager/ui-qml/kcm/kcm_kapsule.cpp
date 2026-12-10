// SPDX-License-Identifier: GPL-3.0-or-later
#include <KPluginFactory>
#include <KQuickManagedConfigModule>

#include <QDBusConnection>
#include <QDBusConnectionInterface>
#include <QDBusInterface>
#include <QDBusPendingCallWatcher>
#include <QDBusPendingReply>
#include <QDBusReply>
#include <QJsonDocument>
#include <QJsonParseError>
#include <QLoggingCategory>
#include <QVariantList>
#include <QVariantMap>
#include <QtQml>

Q_LOGGING_CATEGORY(KAPSULE_KCM_LOG, "org.openos.kapsule.kcm")

class KimKcmClient final : public QObject
{
    Q_OBJECT
    Q_PROPERTY(bool connected READ connected NOTIFY connectedChanged)
    Q_PROPERTY(QVariantList instances READ instances NOTIFY instancesChanged)
    Q_PROPERTY(QString errorMessage READ errorMessage NOTIFY errorMessageChanged)

public:
    explicit KimKcmClient(QObject *parent = nullptr)
        : QObject(parent)
        , m_iface(new QDBusInterface(
              QStringLiteral("org.KapsuleIncusManager"),
              QStringLiteral("/org/KapsuleIncusManager"),
              QStringLiteral("org.KapsuleIncusManager"),
              QDBusConnection::sessionBus(), this))
    {
        QDBusConnection::sessionBus().connect(
            QStringLiteral("org.KapsuleIncusManager"),
            QStringLiteral("/org/KapsuleIncusManager"),
            QStringLiteral("org.KapsuleIncusManager"),
            QStringLiteral("OperationCompleted"),
            this, SLOT(onOperationCompleted(QString,QString,QString)));
    }

    bool connected() const
    {
        const auto *busInterface = QDBusConnection::sessionBus().interface();
        if (!busInterface || !m_iface->isValid()) {
            return false;
        }
        const QDBusReply<bool> registered =
            busInterface->isServiceRegistered(QStringLiteral("org.KapsuleIncusManager"));
        return registered.isValid() && registered.value();
    }

    QVariantList instances() const { return m_instances; }
    QString errorMessage() const { return m_errorMessage; }

    Q_INVOKABLE void refresh()
    {
        emit connectedChanged();
        if (!connected()) {
            setError(QStringLiteral("Kapsule Incus Manager is not available on the session bus."));
            return;
        }

        auto *watcher = new QDBusPendingCallWatcher(
            m_iface->asyncCall(QStringLiteral("ListInstances"),
                               QString(), QString(), QString()), this);
        connect(watcher, &QDBusPendingCallWatcher::finished, this,
                [this](QDBusPendingCallWatcher *finished) {
                    QDBusPendingReply<QString> reply = *finished;
                    finished->deleteLater();
                    if (reply.isError()) {
                        setError(reply.error().message());
                        return;
                    }

                    QJsonParseError parseError;
                    const auto document = QJsonDocument::fromJson(
                        reply.value().toUtf8(), &parseError);
                    if (parseError.error != QJsonParseError::NoError || !document.isArray()) {
                        setError(QStringLiteral("KIM returned an invalid instance list."));
                        return;
                    }

                    m_instances.clear();
                    for (const auto &value : document.array()) {
                        if (value.isObject()) {
                            m_instances.append(value.toObject().toVariantMap());
                        }
                    }
                    setError(QString());
                    emit instancesChanged();
                });
    }

    Q_INVOKABLE void changeState(const QString &name, const QString &project,
                                 const QString &action)
    {
        if (action != QLatin1String("start")
            && action != QLatin1String("stop")
            && action != QLatin1String("restart")) {
            setError(QStringLiteral("Unsupported instance action."));
            return;
        }
        if (!connected()) {
            setError(QStringLiteral("Kapsule Incus Manager is not available."));
            emit connectedChanged();
            return;
        }

        auto *watcher = new QDBusPendingCallWatcher(
            m_iface->asyncCall(QStringLiteral("ChangeInstanceState"),
                               name, project, action, false, 30), this);
        connect(watcher, &QDBusPendingCallWatcher::finished, this,
                [this](QDBusPendingCallWatcher *finished) {
                    QDBusPendingReply<QString> reply = *finished;
                    finished->deleteLater();
                    if (reply.isError()) {
                        setError(reply.error().message());
                    } else {
                        setError(QString());
                        refresh();
                    }
                });
    }

signals:
    void connectedChanged();
    void instancesChanged();
    void errorMessageChanged();

private Q_SLOTS:
    void onOperationCompleted(const QString &, const QString &, const QString &)
    {
        refresh();
    }

private:
    void setError(const QString &message)
    {
        if (m_errorMessage == message) {
            return;
        }
        m_errorMessage = message;
        emit errorMessageChanged();
    }

    QDBusInterface *m_iface = nullptr;
    QVariantList m_instances;
    QString m_errorMessage;
};

static const int s_kimKcmClientRegistration =
    qmlRegisterType<KimKcmClient>("org.openos.kapsule.kcm", 1, 0, "KimKcmClient");

class KapsuleKCM final : public KQuickManagedConfigModule
{
    Q_OBJECT

public:
    KapsuleKCM(QObject *parent, const KPluginMetaData &data)
        : KQuickManagedConfigModule(parent, data)
    {
        Q_UNUSED(s_kimKcmClientRegistration);
    }
};

K_PLUGIN_CLASS_WITH_JSON(KapsuleKCM, "kcm_kapsule.json")

#include "kcm_kapsule.moc"
