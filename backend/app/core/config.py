from typing import List
from urllib.parse import quote_plus

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    APP_NAME: str = "Sistema Pessoal"
    APP_ENV: str = "development"
    APP_VERSION: str = "0.1.0"

    BACKEND_HOST: str = "127.0.0.1"
    BACKEND_PORT: int = 8000
    BACKEND_CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:8000"

    MYSQL_HOST: str = "localhost"
    MYSQL_PORT: int = 3306
    MYSQL_USER: str = "root"
    MYSQL_PASSWORD: str = ""
    MYSQL_DATABASE: str = "person_workspace"
    MYSQL_CHARSET: str = "utf8mb4"

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.BACKEND_CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def sqlalchemy_database_uri(self) -> str:
        if self.MYSQL_PASSWORD:
            user_pass = f"{self.MYSQL_USER}:{quote_plus(self.MYSQL_PASSWORD)}"
        else:
            user_pass = self.MYSQL_USER
        return (
            f"mysql+pymysql://{user_pass}"
            f"@{self.MYSQL_HOST}:{self.MYSQL_PORT}/{self.MYSQL_DATABASE}"
            f"?charset={self.MYSQL_CHARSET}"
        )


settings = Settings()
