from dishka import Provider, Scope

from kanban.modules.boards.application import (
    AcceptLink,
    BoardsStore,
    CreateBoard,
    CreateLink,
    DeleteBoard,
    DeleteColumn,
    EditBoard,
    EnsureBacklog,
    Invite,
    Kick,
    ListBoards,
    ListColumns,
    ListLinks,
    MarkBoardSeen,
    Members,
    PreviewLink,
    ReorderColumns,
    RevokeLink,
    SaveColumn,
)
from kanban.modules.boards.infrastructure import SqlBoardsStore


def provider() -> Provider:
    p = Provider(scope=Scope.REQUEST)
    p.provide(SqlBoardsStore, provides=BoardsStore)
    for cls in (
        ListBoards,
        CreateBoard,
        CreateLink,
        ListLinks,
        MarkBoardSeen,
        RevokeLink,
        PreviewLink,
        AcceptLink,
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
