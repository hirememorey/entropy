"""
Batch processing framework for NBA data collection.

Provides resumable batch processing capabilities with state persistence,
progress tracking, and error handling.
"""

import json
import time
import logging
import signal
import threading
from abc import ABC, abstractmethod
from typing import Dict, List, Any, Optional, Callable
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from dataclasses import dataclass, asdict


class ProcessingState(Enum):
    """Enumeration of possible processing states."""
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass
class ProcessingRecord:
    """Record of processing state for a single item."""

    item_id: str
    state: ProcessingState = ProcessingState.NOT_STARTED
    created_at: datetime = None
    updated_at: datetime = None
    attempts: int = 0
    last_attempt_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None
    error_category: Optional[str] = None
    processing_time_seconds: float = 0.0
    metadata: Dict[str, Any] = None

    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.now()
        if self.updated_at is None:
            self.updated_at = datetime.now()
        if self.metadata is None:
            self.metadata = {}

    def to_dict(self) -> Dict[str, Any]:
        """Convert record to dictionary for serialization."""
        data = asdict(self)
        # Convert datetime objects to ISO strings
        for key, value in data.items():
            if isinstance(value, datetime):
                data[key] = value.isoformat()
        return data

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ProcessingRecord':
        """Create record from dictionary."""
        # Convert ISO strings back to datetime objects
        for key, value in data.items():
            if key.endswith('_at') and value is not None:
                data[key] = datetime.fromisoformat(value)
        return cls(**data)


class BatchProcessor:
    """
    Resumable batch processor for data collection tasks.

    Features:
    - Atomic item-level processing with state persistence
    - Graceful interruption handling with checkpointing
    - Intelligent retry logic with exponential backoff
    - Progress tracking and reporting
    - Prevention of duplicate processing
    """

    def __init__(
        self,
        state_file: str = "processing_state.json",
        checkpoint_interval: int = 10,
        logger: Optional[logging.Logger] = None
    ):
        """
        Initialize the batch processor.

        Args:
            state_file: Path to the state file for persistence
            checkpoint_interval: Save state after every N items processed
            logger: Logger instance
        """
        self.state_file = Path(state_file)
        self.checkpoint_interval = checkpoint_interval
        self.logger = logger or logging.getLogger(__name__)

        # Processing state
        self.records: Dict[str, ProcessingRecord] = {}
        self.items_to_process: List[str] = []
        self.start_time: Optional[datetime] = None
        self.is_running = False
        self.should_stop = False

        # Progress tracking
        self.items_processed_since_checkpoint = 0
        self.total_processed = 0

        # Configuration
        self.max_retry_attempts = 3
        self.retry_backoff_base = 2.0
        self.retry_backoff_max = 300.0

        # Load existing state if available
        self._load_state()

        # Setup signal handlers for graceful shutdown
        self._setup_signal_handlers()

    def _setup_signal_handlers(self) -> None:
        """Setup signal handlers for graceful shutdown."""
        def signal_handler(signum, frame):
            self.logger.info(f"Received signal {signum}, initiating graceful shutdown...")
            self.should_stop = True

        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)

    def _load_state(self) -> None:
        """Load processing state from file."""
        if self.state_file.exists():
            try:
                with open(self.state_file, 'r') as f:
                    data = json.load(f)

                self.records = {
                    item_id: ProcessingRecord.from_dict(record_data)
                    for item_id, record_data in data.get('records', {}).items()
                }

                self.items_to_process = data.get('items_to_process', [])
                self.total_processed = data.get('total_processed', 0)

                self.logger.info(f"Loaded state from {self.state_file}: {len(self.records)} records")

            except Exception as e:
                self.logger.warning(f"Failed to load state file: {e}")

    def _save_state(self) -> None:
        """Save processing state to file."""
        try:
            data = {
                'records': {
                    item_id: record.to_dict()
                    for item_id, record in self.records.items()
                },
                'items_to_process': self.items_to_process,
                'total_processed': self.total_processed,
                'last_saved': datetime.now().isoformat()
            }

            # Ensure directory exists
            self.state_file.parent.mkdir(exist_ok=True)

            with open(self.state_file, 'w') as f:
                json.dump(data, f, indent=2)

            self.logger.debug(f"Saved state to {self.state_file}")

        except Exception as e:
            self.logger.error(f"Failed to save state file: {e}")

    def add_items(self, item_ids: List[str]) -> None:
        """
        Add items to the processing queue.

        Args:
            item_ids: List of item IDs to process
        """
        for item_id in item_ids:
            if item_id not in self.records:
                self.records[item_id] = ProcessingRecord(item_id)
                self.items_to_process.append(item_id)

        self.logger.info(f"Added {len(item_ids)} items to processing queue")

    def get_pending_items(self) -> List[str]:
        """Get list of items that are pending processing."""
        return [
            item_id for item_id in self.items_to_process
            if self.records[item_id].state in [ProcessingState.NOT_STARTED, ProcessingState.FAILED]
        ]

    def get_completed_items(self) -> List[str]:
        """Get list of items that have been completed."""
        return [
            item_id for item_id in self.records.keys()
            if self.records[item_id].state == ProcessingState.COMPLETED
        ]

    def process_batch(
        self,
        process_func: Callable[[str], bool],
        batch_size: int = 10
    ) -> Dict[str, Any]:
        """
        Process a batch of items.

        Args:
            process_func: Function to process a single item (takes item_id, returns success bool)
            batch_size: Number of items to process in this batch

        Returns:
            Dict with processing statistics
        """
        self.is_running = True
        self.start_time = datetime.now()

        pending_items = self.get_pending_items()
        batch_items = pending_items[:batch_size]

        if not batch_items:
            self.logger.info("No items to process")
            return self._get_processing_stats()

        self.logger.info(f"Processing batch of {len(batch_items)} items")

        processed = 0
        successful = 0
        failed = 0

        for item_id in batch_items:
            if self.should_stop:
                self.logger.info("Processing interrupted by user")
                break

            success = self._process_item(item_id, process_func)

            processed += 1
            if success:
                successful += 1
            else:
                failed += 1

            self.items_processed_since_checkpoint += 1
            self.total_processed += 1

            # Checkpoint if needed
            if self.items_processed_since_checkpoint >= self.checkpoint_interval:
                self._save_state()
                self.items_processed_since_checkpoint = 0

        # Final checkpoint
        self._save_state()

        self.is_running = False

        stats = self._get_processing_stats()
        stats.update({
            'batch_processed': processed,
            'batch_successful': successful,
            'batch_failed': failed
        })

        self.logger.info(f"Batch completed: {successful}/{processed} successful")

        return stats

    def _process_item(self, item_id: str, process_func: Callable[[str], bool]) -> bool:
        """Process a single item with retry logic."""
        record = self.records[item_id]
        record.state = ProcessingState.IN_PROGRESS
        record.attempts += 1
        record.last_attempt_at = datetime.now()
        record.updated_at = datetime.now()

        start_time = time.time()

        try:
            success = process_func(item_id)

            processing_time = time.time() - start_time
            record.processing_time_seconds = processing_time

            if success:
                record.state = ProcessingState.COMPLETED
                record.completed_at = datetime.now()
                self.logger.debug(f"Successfully processed item: {item_id}")
                return True
            else:
                record.state = ProcessingState.FAILED
                record.error_message = "Processing function returned False"
                self.logger.warning(f"Failed to process item: {item_id}")
                return False

        except Exception as e:
            processing_time = time.time() - start_time
            record.processing_time_seconds = processing_time
            record.state = ProcessingState.FAILED
            record.error_message = str(e)
            record.error_category = type(e).__name__

            self.logger.error(f"Error processing item {item_id}: {e}")

            # Check if we should retry
            if record.attempts < self.max_retry_attempts:
                backoff_time = min(
                    self.retry_backoff_base ** record.attempts,
                    self.retry_backoff_max
                )
                self.logger.info(f"Retrying item {item_id} in {backoff_time:.1f} seconds")
                time.sleep(backoff_time)
                # Reset state for retry
                record.state = ProcessingState.NOT_STARTED
            else:
                self.logger.error(f"Max retries exceeded for item {item_id}")

            return False

    def _get_processing_stats(self) -> Dict[str, Any]:
        """Get processing statistics."""
        total_items = len(self.records)
        completed = len(self.get_completed_items())
        pending = len(self.get_pending_items())
        failed = len([r for r in self.records.values() if r.state == ProcessingState.FAILED])

        return {
            'total_items': total_items,
            'completed': completed,
            'pending': pending,
            'failed': failed,
            'completion_rate': completed / total_items if total_items > 0 else 0,
            'total_processed': self.total_processed,
            'run_time_seconds': (datetime.now() - self.start_time).total_seconds() if self.start_time else 0
        }

    def reset_failed_items(self) -> int:
        """Reset failed items to not started state for reprocessing."""
        reset_count = 0
        for record in self.records.values():
            if record.state == ProcessingState.FAILED:
                record.state = ProcessingState.NOT_STARTED
                record.error_message = None
                record.error_category = None
                record.attempts = 0
                reset_count += 1

        if reset_count > 0:
            self._save_state()

        self.logger.info(f"Reset {reset_count} failed items for reprocessing")
        return reset_count

    def clear_completed_items(self) -> int:
        """Remove completed items from records (for cleanup)."""
        completed_items = self.get_completed_items()
        for item_id in completed_items:
            del self.records[item_id]

        if completed_items:
            self._save_state()

        self.logger.info(f"Cleared {len(completed_items)} completed items from records")
        return len(completed_items)
