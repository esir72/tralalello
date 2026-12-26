from uuid import uuid4

from kanban.modules.notifications.domain import is_review, mentions


def test_mentions() -> None:
    a, b = uuid4(), uuid4()
    people = [(a, "Анна"), (b, "Анна П.")]
    assert mentions("Кто? @анна П., @Анна П.", people) == {b}
    assert not mentions("abc@Анна @Аннабель", people)
    assert not mentions("@Анна", [(a, "Анна"), (b, "Анна")])


def test_review() -> None:
    assert is_review(" На проверке ")
    assert not is_review("Проверка завершена")
