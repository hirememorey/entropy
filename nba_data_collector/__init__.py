"""
NBA Data Collector

A robust library for collecting data from the NBA Stats API with built-in rate limiting,
retry logic, and resumable batch processing capabilities.
"""

from .client import NBAStatsClient, APIConfig
from .storage import DataStore, DatabaseConfig, create_datastore
from .schemas import SchemaManager, default_schema_manager
from .config import CollectorConfig
from .batch import BatchProcessor
from .collector import NBADataCollector
from .logging_utils import setup_logging, get_logger
from .version import __version__

__all__ = [
    # Core API client
    "NBAStatsClient",
    "APIConfig",

    # Data storage
    "DataStore",
    "DatabaseConfig",
    "create_datastore",

    # Schemas
    "SchemaManager",
    "default_schema_manager",

    # Configuration
    "CollectorConfig",

    # Batch processing
    "BatchProcessor",

    # Main collector
    "NBADataCollector",

    # Logging
    "setup_logging",
    "get_logger",

    # Version
    "__version__"
]
