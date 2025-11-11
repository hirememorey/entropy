"""
Database abstraction layer for NBA data storage.

Provides a unified interface for storing NBA data across different database backends.
"""

import logging
import sqlite3
from abc import ABC, abstractmethod
from typing import Dict, List, Any, Optional, Union
from contextlib import contextmanager
from dataclasses import dataclass


@dataclass
class DatabaseConfig:
    """Configuration for database connections."""
    db_type: str = "sqlite"
    connection_string: str = "nba_data.db"
    enable_wal: bool = True
    foreign_keys: bool = True


class DataStore(ABC):
    """Abstract base class for data storage backends."""

    def __init__(self, config: DatabaseConfig, logger: Optional[logging.Logger] = None):
        self.config = config
        self.logger = logger or logging.getLogger(__name__)

    @abstractmethod
    def connect(self):
        """Establish database connection."""
        pass

    @abstractmethod
    def disconnect(self):
        """Close database connection."""
        pass

    @abstractmethod
    def execute(self, query: str, params: Optional[tuple] = None) -> None:
        """Execute a SQL query."""
        pass

    @abstractmethod
    def executemany(self, query: str, params: List[tuple]) -> None:
        """Execute a SQL query with multiple parameter sets."""
        pass

    @abstractmethod
    def fetchall(self) -> List[Dict[str, Any]]:
        """Fetch all results from the last query."""
        pass

    @abstractmethod
    def fetchone(self) -> Optional[Dict[str, Any]]:
        """Fetch one result from the last query."""
        pass

    @abstractmethod
    def commit(self) -> None:
        """Commit the current transaction."""
        pass

    @abstractmethod
    def create_tables(self, schemas: Dict[str, str]) -> None:
        """Create tables from schema definitions."""
        pass

    @abstractmethod
    def table_exists(self, table_name: str) -> bool:
        """Check if a table exists."""
        pass


class SQLiteDataStore(DataStore):
    """SQLite implementation of the data store."""

    def __init__(self, config: DatabaseConfig, logger: Optional[logging.Logger] = None):
        super().__init__(config, logger)
        self._connection: Optional[sqlite3.Connection] = None
        self._cursor: Optional[sqlite3.Cursor] = None

    def connect(self):
        """Establish SQLite database connection."""
        try:
            self._connection = sqlite3.connect(self.config.connection_string)
            self._connection.row_factory = sqlite3.Row

            # Enable WAL mode for better concurrency
            if self.config.enable_wal:
                self._connection.execute("PRAGMA journal_mode=WAL")
                self._connection.execute("PRAGMA synchronous=NORMAL")

            # Enable foreign key enforcement
            if self.config.foreign_keys:
                self._connection.execute("PRAGMA foreign_keys = ON")

            self._cursor = self._connection.cursor()
            self.logger.info(f"SQLite database connection established: {self.config.connection_string}")

        except sqlite3.Error as e:
            self.logger.error(f"Failed to connect to SQLite database: {e}")
            raise

    def disconnect(self):
        """Close SQLite database connection."""
        if self._connection:
            self._connection.close()
            self._connection = None
            self._cursor = None
            self.logger.info("SQLite database connection closed")

    def execute(self, query: str, params: Optional[tuple] = None) -> None:
        """Execute a SQL query."""
        if not self._cursor:
            raise RuntimeError("Database not connected")

        try:
            if params:
                self._cursor.execute(query, params)
            else:
                self._cursor.execute(query)
        except sqlite3.Error as e:
            self.logger.error(f"Database error: {e}")
            raise

    def executemany(self, query: str, params: List[tuple]) -> None:
        """Execute a SQL query with multiple parameter sets."""
        if not self._cursor:
            raise RuntimeError("Database not connected")

        try:
            self._cursor.executemany(query, params)
        except sqlite3.Error as e:
            self.logger.error(f"Database error: {e}")
            raise

    def fetchall(self) -> List[Dict[str, Any]]:
        """Fetch all results from the last query."""
        if not self._cursor:
            raise RuntimeError("Database not connected")
        return [dict(row) for row in self._cursor.fetchall()]

    def fetchone(self) -> Optional[Dict[str, Any]]:
        """Fetch one result from the last query."""
        if not self._cursor:
            raise RuntimeError("Database not connected")
        row = self._cursor.fetchone()
        return dict(row) if row else None

    def commit(self) -> None:
        """Commit the current transaction."""
        if not self._connection:
            raise RuntimeError("Database not connected")
        self._connection.commit()

    def create_tables(self, schemas: Dict[str, str]) -> None:
        """Create tables from schema definitions."""
        for table_name, schema_sql in schemas.items():
            try:
                self.execute(f"CREATE TABLE IF NOT EXISTS {table_name} ({schema_sql})")
                self.logger.info(f"Created table: {table_name}")
            except Exception as e:
                self.logger.error(f"Failed to create table {table_name}: {e}")
                raise

    def table_exists(self, table_name: str) -> bool:
        """Check if a table exists."""
        self.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?", (table_name,))
        return self.fetchone() is not None

    @contextmanager
    def transaction(self):
        """Context manager for database transactions."""
        try:
            yield self
            self.commit()
        except Exception as e:
            self.logger.error(f"Transaction failed, rolling back: {e}")
            if self._connection:
                self._connection.rollback()
            raise


def create_datastore(config: DatabaseConfig, logger: Optional[logging.Logger] = None) -> DataStore:
    """
    Factory function to create the appropriate data store instance.

    Args:
        config: Database configuration
        logger: Optional logger instance

    Returns:
        DataStore instance
    """
    if config.db_type.lower() == "sqlite":
        return SQLiteDataStore(config, logger)
    else:
        raise ValueError(f"Unsupported database type: {config.db_type}")
