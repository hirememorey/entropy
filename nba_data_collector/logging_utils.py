"""
Logging utilities for NBA Data Collector.

Provides structured logging with monitoring capabilities and performance metrics.
"""

import logging
import logging.handlers
import sys
from pathlib import Path
from typing import Optional, Dict, Any
from datetime import datetime


class StructuredFormatter(logging.Formatter):
    """Custom formatter that adds structured data to log records."""

    def format(self, record):
        # Add timestamp in ISO format
        record.iso_timestamp = datetime.fromtimestamp(record.created).isoformat()

        # Add structured fields for monitoring
        if not hasattr(record, 'extra_data'):
            record.extra_data = {}

        # Format the message
        message = super().format(record)

        # Add structured data as JSON if monitoring is enabled
        if hasattr(record, 'enable_monitoring') and record.enable_monitoring and record.extra_data:
            try:
                import json
                structured_data = {
                    'timestamp': record.iso_timestamp,
                    'level': record.levelname,
                    'module': record.name,
                    'message': record.getMessage(),
                    'extra_data': record.extra_data
                }
                return json.dumps(structured_data)
            except (TypeError, ValueError):
                # Fallback to regular formatting if JSON serialization fails
                pass

        return message


def setup_logging(
    log_level: str = "INFO",
    log_file: Optional[str] = None,
    enable_monitoring: bool = True,
    console_output: bool = True,
    max_file_size: int = 10 * 1024 * 1024,  # 10MB
    backup_count: int = 5
) -> logging.Logger:
    """
    Setup centralized logging configuration.

    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_file: Path to log file (optional)
        enable_monitoring: Whether to enable structured monitoring logs
        console_output: Whether to also output to console
        max_file_size: Maximum log file size in bytes
        backup_count: Number of backup files to keep

    Returns:
        Root logger configured with handlers
    """

    # Convert string log level to logging level
    numeric_level = getattr(logging, log_level.upper(), logging.INFO)

    # Clear any existing handlers
    root_logger = logging.getLogger()
    root_logger.handlers.clear()
    root_logger.setLevel(numeric_level)

    # Create formatters
    if enable_monitoring:
        formatter = StructuredFormatter(
            '%(iso_timestamp)s - %(name)s - %(levelname)s - %(message)s'
        )
    else:
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )

    # File handler (optional)
    if log_file:
        log_path = Path(log_file)
        log_path.parent.mkdir(exist_ok=True)

        file_handler = logging.handlers.RotatingFileHandler(
            log_file,
            maxBytes=max_file_size,
            backupCount=backup_count,
            encoding='utf-8'
        )
        file_handler.setLevel(numeric_level)
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)

    # Console handler (optional)
    if console_output:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(numeric_level)
        console_handler.setFormatter(formatter)
        root_logger.addHandler(console_handler)

    # Log the setup
    logger = logging.getLogger(__name__)
    logger.info(f"Logging configured: level={log_level}, file={log_file}, monitoring={enable_monitoring}")

    return root_logger


def get_logger(name: str) -> logging.Logger:
    """
    Get a logger with the specified name.

    Args:
        name: Logger name (typically __name__)

    Returns:
        Configured logger instance
    """
    return logging.getLogger(name)


def log_performance_metric(
    operation: str,
    duration: float,
    success: bool = True,
    extra_data: Optional[Dict[str, Any]] = None,
    logger: Optional[logging.Logger] = None
):
    """
    Log a performance metric for monitoring.

    Args:
        operation: Name of the operation
        duration: Duration in seconds
        success: Whether the operation was successful
        extra_data: Additional data to include
        logger: Logger to use (creates one if not provided)
    """
    if logger is None:
        logger = get_logger(__name__)

    metric_data = {
        'operation': operation,
        'duration_seconds': duration,
        'success': success,
        'metric_type': 'performance'
    }

    if extra_data:
        metric_data.update(extra_data)

    if success:
        logger.info(f"Performance: {operation} completed in {duration:.2f}s",
                   extra={'extra_data': metric_data})
    else:
        logger.warning(f"Performance: {operation} failed after {duration:.2f}s",
                      extra={'extra_data': metric_data})


def log_api_call(
    endpoint: str,
    success: bool,
    response_time: float,
    status_code: Optional[int] = None,
    error_message: Optional[str] = None,
    extra_data: Optional[Dict[str, Any]] = None,
    logger: Optional[logging.Logger] = None
):
    """
    Log API call metrics for monitoring.

    Args:
        endpoint: API endpoint called
        success: Whether the call was successful
        response_time: Response time in seconds
        status_code: HTTP status code if applicable
        error_message: Error message if call failed
        extra_data: Additional data to include
        logger: Logger to use (creates one if not provided)
    """
    if logger is None:
        logger = get_logger(__name__)

    api_data = {
        'endpoint': endpoint,
        'response_time_seconds': response_time,
        'metric_type': 'api_call'
    }

    if status_code is not None:
        api_data['status_code'] = status_code

    if error_message:
        api_data['error_message'] = error_message

    if extra_data:
        api_data.update(extra_data)

    if success:
        logger.debug(f"API call successful: {endpoint} ({response_time:.2f}s)",
                    extra={'extra_data': api_data})
    else:
        logger.warning(f"API call failed: {endpoint} ({response_time:.2f}s)",
                      extra={'extra_data': api_data})


def log_data_collection_metric(
    data_type: str,
    count: int,
    operation: str,
    duration: Optional[float] = None,
    extra_data: Optional[Dict[str, Any]] = None,
    logger: Optional[logging.Logger] = None
):
    """
    Log data collection metrics.

    Args:
        data_type: Type of data collected (e.g., 'players', 'games')
        count: Number of records collected
        operation: Operation performed (e.g., 'insert', 'update')
        duration: Time taken in seconds
        extra_data: Additional data to include
        logger: Logger to use (creates one if not provided)
    """
    if logger is None:
        logger = get_logger(__name__)

    collection_data = {
        'data_type': data_type,
        'count': count,
        'operation': operation,
        'metric_type': 'data_collection'
    }

    if duration is not None:
        collection_data['duration_seconds'] = duration

    if extra_data:
        collection_data.update(extra_data)

    message = f"Data collection: {operation} {count} {data_type} records"
    if duration is not None:
        message += f" in {duration:.2f}s"

    logger.info(message, extra={'extra_data': collection_data})
