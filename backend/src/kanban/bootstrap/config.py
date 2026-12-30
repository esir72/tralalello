from pathlib import Path

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL


class Settings(BaseSettings):
    public_host: str = Field(default="localhost", pattern=r"^[a-zA-Z0-9.-]+(:[1-9][0-9]{0,4})?$")
    app_port: int = Field(default=8080, ge=1, le=65535)

    @field_validator("public_host")
    @classmethod
    def validate_public_port(cls, value: str) -> str:
        host, _, port = value.partition(":")
        if port and (host == "localhost" or int(port) > 65535):
            raise ValueError("Invalid public port. Use APP_PORT for localhost.")
        return value

    @property
    def issuer(self) -> str:
        if self.public_host == "localhost":
            return f"http://localhost:{self.app_port}"
        return "https://" + self.public_host

    model_config = SettingsConfigDict(
        secrets_dir=[p for p in ("/run/secrets", "/keys") if Path(p).is_dir()],
        hide_input_in_errors=True,
    )

    use_blob: bool = False
    db_tls: bool = False
    s3_endpoint: str = "storage:9000"
    s3_secure: bool = False
    s3_access: SecretStr = SecretStr("")
    s3_secret: SecretStr = SecretStr("")
    secure_cookie: bool = False
    db_host: str = "postgres"
    db_port: int = Field(default=5432, ge=1, le=65535)
    db_name: str = "kanban"
    db_user: str = "kanban_app"
    db_password: SecretStr = Field(min_length=1)

    @property
    def database_url(self) -> URL:
        return URL.create(
            "postgresql+asyncpg",
            username=self.db_user,
            password=self.db_password.get_secret_value(),
            host=self.db_host,
            port=self.db_port,
            database=self.db_name,
        )
