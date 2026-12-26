import json
from secrets import token_hex

from pydantic import SecretStr

from kanban.bootstrap.config import Settings
from kanban.main import create_app

print(json.dumps(create_app(Settings(db_password=SecretStr(token_hex()))).openapi()))
