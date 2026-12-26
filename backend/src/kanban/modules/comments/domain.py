from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass(frozen=True)
class Comment:
    id: UUID
    name: str
    message: str
    created: datetime
