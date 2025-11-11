"""
Configuration management for NBA Data Collector.

Provides unified configuration for all components of the data collection system.
"""

import os
import logging
from pathlib import Path
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, field


@dataclass
class APIConfig:
    """Configuration for NBA API client."""
    base_url: str = "https://stats.nba.com/stats"
    max_retries: int = 12
    timeout: int = 300
    min_sleep: float = 3.0
    max_sleep: float = 6.0
    retry_backoff_base: float = 2.0
    retry_backoff_factor: float = 1.2
    max_backoff_sleep: float = 300.0
    user_agents: List[str] = field(default_factory=lambda: [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:122.0) Gecko/20100101 Firefox/122.0",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2.1 Safari/605.1.15",
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Edge/122.0.0.0 Safari/537.36"
    ])


@dataclass
class DatabaseConfig:
    """Configuration for database connections."""
    db_type: str = "sqlite"
    connection_string: str = "nba_data.db"
    enable_wal: bool = True
    foreign_keys: bool = True


@dataclass
class LoggingConfig:
    """Configuration for logging."""
    level: str = "INFO"
    file_path: Optional[str] = None
    enable_monitoring: bool = True
    console_output: bool = True
    max_file_size: int = 10 * 1024 * 1024  # 10MB
    backup_count: int = 5


@dataclass
class ProcessingConfig:
    """Configuration for data processing."""
    batch_size: int = 10
    checkpoint_interval: int = 10
    max_concurrent_requests: int = 2
    retry_attempts: int = 3
    retry_backoff: float = 2.0
    state_file: str = "processing_state.json"


@dataclass
class CollectorConfig:
    """Unified configuration for NBA Data Collector."""

    # Component configs
    api: APIConfig = field(default_factory=APIConfig)
    database: DatabaseConfig = field(default_factory=DatabaseConfig)
    logging: LoggingConfig = field(default_factory=LoggingConfig)
    processing: ProcessingConfig = field(default_factory=ProcessingConfig)

    # General settings
    data_directory: str = "data"
    seasons: List[str] = field(default_factory=lambda: ["2022-23", "2023-24"])
    data_types: List[str] = field(default_factory=lambda: ["players", "teams", "games", "player_season_stats"])

    @classmethod
    def from_env(cls) -> 'CollectorConfig':
        """Create configuration from environment variables."""
        config = cls()

        # API config from env
        config.api.base_url = os.getenv("NBA_API_BASE_URL", config.api.base_url)
        config.api.max_retries = int(os.getenv("NBA_API_MAX_RETRIES", config.api.max_retries))
        config.api.timeout = int(os.getenv("NBA_API_TIMEOUT", config.api.timeout))

        # Database config from env
        config.database.db_type = os.getenv("NBA_DB_TYPE", config.database.db_type)
        config.database.connection_string = os.getenv("NBA_DB_CONNECTION", config.database.connection_string)

        # Logging config from env
        config.logging.level = os.getenv("NBA_LOG_LEVEL", config.logging.level)
        config.logging.file_path = os.getenv("NBA_LOG_FILE", config.logging.file_path)
        config.logging.enable_monitoring = os.getenv("NBA_ENABLE_MONITORING", "true").lower() == "true"

        # Processing config from env
        config.processing.batch_size = int(os.getenv("NBA_BATCH_SIZE", config.processing.batch_size))
        config.processing.max_concurrent_requests = int(os.getenv("NBA_MAX_CONCURRENT", config.processing.max_concurrent_requests))

        # General config from env
        config.data_directory = os.getenv("NBA_DATA_DIR", config.data_directory)
        seasons_str = os.getenv("NBA_SEASONS", "")
        if seasons_str:
            config.seasons = [s.strip() for s in seasons_str.split(",")]

        data_types_str = os.getenv("NBA_DATA_TYPES", "")
        if data_types_str:
            config.data_types = [t.strip() for t in data_types_str.split(",")]

        return config

    @classmethod
    def from_dict(cls, config_dict: Dict[str, Any]) -> 'CollectorConfig':
        """Create configuration from dictionary."""
        # This is a simplified implementation - in practice you'd want more robust dict parsing
        config = cls()

        # Update nested configs if provided
        if "api" in config_dict:
            for key, value in config_dict["api"].items():
                if hasattr(config.api, key):
                    setattr(config.api, key, value)

        if "database" in config_dict:
            for key, value in config_dict["database"].items():
                if hasattr(config.database, key):
                    setattr(config.database, key, value)

        if "logging" in config_dict:
            for key, value in config_dict["logging"].items():
                if hasattr(config.logging, key):
                    setattr(config.logging, key, value)

        if "processing" in config_dict:
            for key, value in config_dict["processing"].items():
                if hasattr(config.processing, key):
                    setattr(config.processing, key, value)

        # Update top-level attributes
        for key, value in config_dict.items():
            if key not in ["api", "database", "logging", "processing"] and hasattr(config, key):
                setattr(config, key, value)

        return config

    def setup_directories(self) -> None:
        """Create necessary directories."""
        Path(self.data_directory).mkdir(exist_ok=True)
        if self.logging.file_path:
            Path(self.logging.file_path).parent.mkdir(exist_ok=True)

    def validate(self) -> bool:
        """Validate configuration."""
        try:
            # Validate API config
            if self.api.max_retries < 1:
                raise ValueError("API max_retries must be >= 1")
            if self.api.timeout < 1:
                raise ValueError("API timeout must be >= 1")

            # Validate database config
            if self.database.db_type not in ["sqlite"]:
                raise ValueError(f"Unsupported database type: {self.database.db_type}")

            # Validate logging config
            if self.logging.level not in ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]:
                raise ValueError(f"Invalid log level: {self.logging.level}")

            # Validate processing config
            if self.processing.batch_size < 1:
                raise ValueError("Batch size must be >= 1")

            return True

        except Exception as e:
            print(f"Configuration validation failed: {e}")
            return False
