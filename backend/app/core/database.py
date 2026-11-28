from typing import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError as SAOperationalError
from sqlalchemy.orm import declarative_base, sessionmaker

from app.core.config import settings


def _build_engine_error_message(err: Exception) -> str:
    lines = [
        "",
        "=" * 72,
        "ERRO AO CONECTAR NO BANCO MYSQL",
        "=" * 72,
        f"Host:        {settings.MYSQL_HOST}:{settings.MYSQL_PORT}",
        f"Usuário:     {settings.MYSQL_USER}",
        f"Banco:       {settings.MYSQL_DATABASE}",
        f"Tem senha?   {'SIM' if settings.MYSQL_PASSWORD else 'NÃO (vazia)'}",
        "-" * 72,
        str(err),
        "-" * 72,
        "COMO RESOLVER:",
        "  1. Verifique se o serviço MySQL está rodando (services.msc → MySQL80).",
        "  2. Verifique se o banco de dados existe:",
        f'       CREATE DATABASE IF NOT EXISTS {settings.MYSQL_DATABASE}',
        '         DEFAULT CHARACTER SET utf8mb4',
        '         DEFAULT COLLATE utf8mb4_unicode_ci;',
        "  3. Confira as credenciais em backend/.env (MYSQL_USER / MYSQL_PASSWORD).",
        "  4. Se a senha tiver caracteres especiais (@, :, /, # etc.), nós já",
        "     fazemos URL-encode automaticamente — basta escrevê-la normal.",
        "  5. Depois de corrigir, rode:",
        "       cd backend ; .\\.venv\\Scripts\\alembic.exe upgrade head",
        "=" * 72,
        "",
    ]
    return "\n".join(lines)


def _safe_create_engine():
    engine = create_engine(
        settings.sqlalchemy_database_uri,
        pool_pre_ping=True,
        pool_recycle=3600,
        echo=False,
    )
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except SAOperationalError as err:
        msg = _build_engine_error_message(err)
        raise RuntimeError(msg) from err
    return engine


engine = _safe_create_engine()

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db() -> Generator:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
