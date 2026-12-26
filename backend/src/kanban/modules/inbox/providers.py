from dishka import Provider, Scope

from kanban.modules.inbox.application import CaptureTask, ListInbox


def provider() -> Provider:
    p = Provider(scope=Scope.REQUEST)
    p.provide(ListInbox)
    p.provide(CaptureTask)
    return p
