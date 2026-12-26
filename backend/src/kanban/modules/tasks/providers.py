from dishka import Provider, Scope

from kanban.modules.tasks.application import (
    BoardTasks,
    CreateTask,
    DeleteTask,
    EditTask,
    GetTask,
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
    ):
        p.provide(cls)
    return p
