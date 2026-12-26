from dataclasses import dataclass
from uuid import UUID

from kanban.shared.errors import ApplicationError


@dataclass(frozen=True)
class User:
    id: UUID
    name: str
    email: str


class Unauthorized(ApplicationError):
    code = "unauthorized"
    message = "Проверьте почту и пароль или войдите заново."


class Forbidden(ApplicationError):
    code = "forbidden"
    message = "Недостаточно прав."


class Conflict(ApplicationError):
    code = "conflict"
    message = "Данные изменились. Обновите страницу."


class DuplicateEmail(Conflict):
    message = "Этот email уже зарегистрирован."
