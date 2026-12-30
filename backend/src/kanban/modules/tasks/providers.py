from dishka import Provider, Scope

from kanban.modules.tasks.application import (
    AttachTask,
    BoardTasks,
    CreateLabel,
    CreateTask,
    DeleteTask,
    DetachTask,
    EditTask,
    GetTask,
    ListLabels,
    MoveTask,
    MyTasks,
    PlanTask,
    SearchTasks,
    TasksStore,
)
from kanban.modules.tasks.infrastructure import SqlTasksStore


def provider() -> Provider:
    p = Provider(scope=Scope.REQUEST)
    p.provide(SqlTasksStore, provides=TasksStore)
    for cls in (
        BoardTasks,
        GetTask,
        ListLabels,
        CreateLabel,
        CreateTask,
        EditTask,
        DeleteTask,
        AttachTask,
        DetachTask,
        MoveTask,
        SearchTasks,
        MyTasks,
        PlanTask,
    ):
        p.provide(cls)
    return p
