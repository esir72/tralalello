from dishka import Provider, Scope

from kanban.modules.comments.application import CommentsStore, ReadComments, SendComment
from kanban.modules.comments.infrastructure import SqlCommentsStore


def provider() -> Provider:
    p = Provider(scope=Scope.REQUEST)
    p.provide(SqlCommentsStore, provides=CommentsStore)
    for cls in (
        ReadComments,
        SendComment,
    ):
        p.provide(cls)
    return p
