class ApplicationError(Exception):
    """Only public, static messages may be exposed to clients."""

    code = "application_error"
    message = "Не удалось выполнить операцию."


class Unavailable(ApplicationError):
    code = "service_unavailable"
    message = "Сервис временно недоступен."
