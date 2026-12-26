import re
from enum import StrEnum
from uuid import UUID


class Kind(StrEnum):
    INVITE = "invite"
    ASSIGNED = "assigned"
    DUE = "due"
    REVIEW = "review"
    COMMENT = "comment"
    REPLY = "reply"
    MENTION = "mention"


def mentions(message: str, people: list[tuple[UUID, str]]) -> set[UUID]:
    names: dict[str, list[UUID]] = {}
    for uid, name in people:
        names.setdefault(name.casefold(), []).append(uid)
    if not names:
        return set()
    alternatives = "|".join(re.escape(s) for s in sorted(names, key=len, reverse=True))
    matches = re.findall(r"(?<![\w@])@(" + alternatives + r")(?!\w)", message.casefold())
    return {names[s][0] for s in matches if len(names[s]) == 1}


def is_review(title: str) -> bool:
    return title.strip().casefold() in {
        "проверка",
        "на проверку",
        "на проверке",
        "ревью",
        "на ревью",
        "review",
        "in review",
        "code review",
    }
