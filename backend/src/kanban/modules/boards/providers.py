from dishka import Provider, Scope

from kanban.modules.boards.application import (
    BoardsStore,
    CreateBoard,
    DeleteBoard,
    DeleteColumn,
    EditBoard,
    EnsureBacklog,
    Invite,
    Kick,
    ListBoards,
    ListColumns,
    Members,
    ReorderColumns,
    SaveColumn,
)
from kanban.modules.boards.infrastructure import SqlBoardsStore


def provider() -> Provider:
    p = Provider(scope=Scope.REQUEST)
    p.provide(SqlBoardsStore, provides=BoardsStore)
    for cls in (
        ListBoards,
        CreateBoard,
        EditBoard,
        EnsureBacklog,
        DeleteBoard,
        Members,
        Invite,
        Kick,
        ListColumns,
        SaveColumn,
        DeleteColumn,
        ReorderColumns,
    ):
        p.provide(cls)
    return p
