from pathlib import Path

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL


REPOSITORY_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=REPOSITORY_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "Barranquilla Previene API"
    db_host: str = "127.0.0.1"
    db_port: int = 3306
    db_user: str = "root"
    db_password: SecretStr = SecretStr("")
    db_name: str = "barranquilla_previene"
    jwt_secret: SecretStr = SecretStr("")
    jwt_expira_minutos: int = Field(default=480, gt=0, le=1440)
    frontend_url: str = "http://localhost:5173"
    cors_origins: str = ""
    cookie_secure: bool = False

    @property
    def database_url(self) -> URL:
        return URL.create(
            "mysql+pymysql",
            username=self.db_user,
            password=self.db_password.get_secret_value(),
            host=self.db_host,
            port=self.db_port,
            database=self.db_name,
            query={"charset": "utf8mb4"},
        )

    @property
    def allowed_origins(self) -> list[str]:
        origins = [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]
        return origins or [self.frontend_url]

    @property
    def jwt_signing_key(self) -> str:
        secret = self.jwt_secret.get_secret_value()
        if len(secret.encode("utf-8")) < 32:
            raise RuntimeError(
                "JWT_SECRET debe tener al menos 32 bytes. "
                "Genéralo con: python -c \"import secrets; print(secrets.token_hex(32))\""
            )
        return secret


settings = Settings()