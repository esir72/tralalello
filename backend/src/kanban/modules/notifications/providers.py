from dishka import Provider, Scope

from kanban.modules.notifications.application import (
    ListNotifications,
    MarkRead,
    NoticeStore,
    Notifications,
)
from kanban.modules.notifications.infrastructure import SqlNoticeStore, SqlNotifications


def provider() -> Provider:
    p = Provider(scope=Scope.REQUEST)
    p.provide(SqlNoticeStore, provides=NoticeStore)
    p.provide(SqlNotifications, provides=Notifications)
    p.provide(ListNotifications)
    p.provide(MarkRead)
    return p
