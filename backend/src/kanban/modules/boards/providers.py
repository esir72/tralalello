from dishka import Provider, Scope

from kanban.modules.boards.application import (
    BoardsStore,
    CreateBoard,
    DeleteBoard,
    EditBoard,
    ListBoards,
)
from kanban.modules.boards.infrastructure import SqlBoardsStore


def provider() -> Provider:
    p = Provider(scope=Scope.REQUEST)
    p.provide(SqlBoardsStore, provides=BoardsStore)
    for cls in (
        ListBoards,
        CreateBoard,
        EditBoard,
        DeleteBoard,
    ):
        p.provide(cls)
    return p
