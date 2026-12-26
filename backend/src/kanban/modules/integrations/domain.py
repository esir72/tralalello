from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass(frozen=True)
class TokenInfo:
    id: UUID
    name: str
    created: datetime
