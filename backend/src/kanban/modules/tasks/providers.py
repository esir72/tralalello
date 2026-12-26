from dishka import Provider, Scope

from kanban.modules.tasks.application import (
    AttachTask,
    BoardTasks,
    CreateTask,
    DeleteTask,
    DetachTask,
    EditTask,
    GetTask,
    MoveTask,
    TasksStore,
)
from kanban.modules.tasks.infrastructure import SqlTasksStore


def provider() -> Provider:
    p = Provider(scope=Scope.REQUEST)
    p.provide(SqlTasksStore, provides=TasksStore)
    for cls in (
        BoardTasks,
        GetTask,
        CreateTask,
        EditTask,
        DeleteTask,
        AttachTask,
        DetachTask,
        MoveTask,
    ):
        p.provide(cls)
    return p
