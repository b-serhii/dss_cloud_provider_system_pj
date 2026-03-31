from __future__ import annotations

import os
from dataclasses import dataclass
from urllib.parse import quote_plus

from dotenv import load_dotenv

load_dotenv()


@dataclass(slots=True)
class Settings:
    db_host: str = os.getenv("DB_HOST", "127.0.0.1")
    db_port: int = int(os.getenv("DB_PORT", "3306"))
    db_name: str = os.getenv("DB_NAME", "dss_db")
    db_user: str = os.getenv("DB_USER", "root")
    db_password: str = os.getenv("DB_PASSWORD", "")
    db_socket: str = os.getenv("DB_SOCKET", "")
    db_charset: str = os.getenv("DB_CHARSET", "utf8mb4")

    @property
    def sqlalchemy_url(self) -> str:
        password = quote_plus(self.db_password)
        if self.db_socket:
            return (
                f"mysql+pymysql://{self.db_user}:{password}@localhost/{self.db_name}"
                f"?unix_socket={quote_plus(self.db_socket)}&charset={self.db_charset}"
            )
        return (
            f"mysql+pymysql://{self.db_user}:{password}@{self.db_host}:{self.db_port}/{self.db_name}"
            f"?charset={self.db_charset}"
        )


settings = Settings()
