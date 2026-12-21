"""SQLite database connection and transaction management."""

from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import Session, sessionmaker

from core.exceptions import StorageError
from storage.models import Base


def _enable_sqlite_foreign_keys(dbapi_connection, _connection_record) -> None:
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.close()


class ProjectDatabase:
    """Manages SQLite engine and transactional sessions for a single project."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self._engine: Engine = create_engine(
            f"sqlite:///{db_path}",
            future=True,
        )
        event.listen(self._engine, "connect", _enable_sqlite_foreign_keys)
        self._session_factory = sessionmaker(
            bind=self._engine, expire_on_commit=False
        )

    def initialize(self) -> None:
        """Create tables if they do not exist."""
        try:
            Base.metadata.create_all(self._engine)
        except Exception as exc:
            raise StorageError(f"Failed to initialize project database: {exc}") from exc

    @contextmanager
    def session(self) -> Iterator[Session]:
        """Yield a transactional SQLAlchemy session."""
        sess = self._session_factory()
        try:
            yield sess
            sess.commit()
        except Exception as exc:
            sess.rollback()
            raise StorageError(f"Database transaction failed: {exc}") from exc
        finally:
            sess.close()

    def close(self) -> None:
        """Dispose engine connections cleanly."""
        self._engine.dispose()
