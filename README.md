# NBA Data Collector

A robust Python library for collecting NBA data from the official NBA Stats API with built-in rate limiting, retry logic, and resumable batch processing capabilities.

## Features

- **🔄 Resumable Batch Processing**: Never lose progress on large data collection jobs
- **⚡ Rate Limiting & Retry Logic**: Smart handling of API limits with exponential backoff
- **💾 Multiple Database Backends**: SQLite support with extensible architecture
- **📊 Structured Logging**: Comprehensive logging with performance metrics
- **🔧 Highly Configurable**: Easy customization for different use cases
- **📈 Multiple Data Types**: Players, teams, games, stats, shots, and play-by-play data

## Installation

```bash
pip install nba-data-collector
```

Or from source:

```bash
git clone https://github.com/yourusername/nba-data-collector.git
cd nba-data-collector
pip install -e .
```

## Quick Start

```python
from nba_data_collector import NBADataCollector, CollectorConfig

# Basic usage with default settings
collector = NBADataCollector()
result = collector.collect_season_data("2023-24", ["players", "teams", "games"])
print(f"Collection completed in {result['total_duration']:.2f} seconds")
```

## Configuration

```python
from nba_data_collector import CollectorConfig

# Configure via code
config = CollectorConfig(
    seasons=["2022-23", "2023-24"],
    data_types=["players", "teams", "games", "player_season_stats"],
    database=DatabaseConfig(
        connection_string="nba_data.db",
        enable_wal=True
    ),
    api=APIConfig(
        max_retries=10,
        timeout=120
    )
)

collector = NBADataCollector(config)
```

Or via environment variables:

```bash
export NBA_DB_CONNECTION="nba_data.db"
export NBA_SEASONS="2022-23,2023-24"
export NBA_DATA_TYPES="players,teams,games"
export NBA_API_MAX_RETRIES="10"
```

## Usage Examples

### Basic Data Collection

```python
from nba_data_collector import NBADataCollector

collector = NBADataCollector()

# Collect data for multiple seasons
for season in ["2022-23", "2023-24"]:
    result = collector.collect_season_data(season)
    print(f"Season {season}: {result['results']}")

# Check collection status
status = collector.get_collection_status()
print(f"Progress: {status['batch_processor_stats']}")

collector.close()
```

### Using Individual Components

```python
from nba_data_collector import NBAStatsClient, create_datastore, DatabaseConfig

# Direct API usage
client = NBAStatsClient()
games_data = client.get_games("2023-24")
players = client.search_players("LeBron James")

# Direct database usage
db_config = DatabaseConfig(connection_string="my_nba_data.db")
datastore = create_datastore(db_config)
datastore.connect()

# Custom data insertion
datastore.execute("INSERT INTO custom_table VALUES (?, ?)", (1, "data"))
datastore.commit()

datastore.disconnect()
```

### Advanced Batch Processing

```python
from nba_data_collector import BatchProcessor

def process_game(game_id: str) -> bool:
    """Custom processing function for a game."""
    print(f"Processing game: {game_id}")
    # Your processing logic here
    return True  # Return True for success, False for failure

# Create batch processor
processor = BatchProcessor(state_file="game_processing.json")

# Add items to process
game_ids = ["0022300001", "0022300002", "0022300003"]
processor.add_items(game_ids)

# Process in batches
while processor.get_pending_items():
    stats = processor.process_batch(process_game, batch_size=5)
    print(f"Batch completed: {stats}")

# Check final status
final_stats = processor._get_processing_stats()
print(f"Final stats: {final_stats}")
```

### Custom Schema Management

```python
from nba_data_collector import SchemaManager, create_datastore

# Create custom schemas
custom_schemas = {
    "my_custom_data": """
        id INTEGER PRIMARY KEY,
        game_id TEXT NOT NULL,
        custom_metric REAL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    """
}

schema_manager = SchemaManager(custom_schemas)

# Get all available schemas
all_schemas = schema_manager.get_all_schemas()

# Create tables in database
datastore = create_datastore(DatabaseConfig())
datastore.connect()
datastore.create_tables(all_schemas)
```

## Data Types Supported

| Data Type | Description | Status |
|-----------|-------------|---------|
| `players` | Player information | ✅ Implemented |
| `teams` | Team information | ✅ Implemented |
| `games` | Game schedules and results | ✅ Implemented |
| `player_season_stats` | Season statistics for players | ✅ Implemented |
| `player_game_stats` | Game-by-game player stats | 🚧 Basic structure |
| `shots` | Shot chart data | 🚧 Basic structure |
| `play_by_play` | Play-by-play event data | 🚧 Basic structure |

## Architecture

The library is built with a modular architecture:

```
nba_data_collector/
├── client.py          # NBA API client with rate limiting
├── storage.py         # Database abstraction layer
├── schemas.py         # Data schema definitions
├── config.py          # Configuration management
├── batch.py           # Resumable batch processing
├── collector.py       # Main orchestration class
├── logging_utils.py   # Structured logging utilities
└── __init__.py        # Package exports
```

### Key Components

- **NBAStatsClient**: Handles all API communication with proper headers, rate limiting, and retries
- **DataStore**: Abstract interface for data storage (currently supports SQLite)
- **BatchProcessor**: Manages resumable processing of large datasets
- **SchemaManager**: Handles database schema definitions and management
- **CollectorConfig**: Centralized configuration for all components

## Error Handling

The library includes comprehensive error handling:

```python
from nba_data_collector import NBADataCollector

collector = NBADataCollector()

try:
    result = collector.collect_season_data("2023-24")
except Exception as e:
    print(f"Collection failed: {e}")
    # Check status for partial results
    status = collector.get_collection_status()
    print(f"Partial results: {status}")
finally:
    collector.close()
```

## Logging

Structured logging with performance metrics:

```python
from nba_data_collector import setup_logging, get_logger

# Setup logging
setup_logging(
    log_level="INFO",
    log_file="nba_collection.log",
    enable_monitoring=True
)

logger = get_logger(__name__)
logger.info("Starting data collection", extra={"custom_data": {"season": "2023-24"}})
```

## Extending the Library

### Adding New Data Types

```python
from nba_data_collector import SchemaManager, NBADataCollector

class CustomNBADataCollector(NBADataCollector):
    def _collect_custom_data(self, season: str) -> bool:
        """Collect your custom data type."""
        # Your collection logic here
        return True

# Use custom collector
collector = CustomNBADataCollector()
# Add custom data type to config
collector.config.data_types.append("custom_data")
```

### Adding Database Backends

```python
from nba_data_collector.storage import DataStore, DatabaseConfig
from abc import abstractmethod

class PostgreSQLDataStore(DataStore):
    def connect(self):
        # PostgreSQL connection logic
        pass

    def execute(self, query: str, params=None):
        # PostgreSQL execution logic
        pass

    # Implement other abstract methods...

# Register new datastore type
def create_datastore(config: DatabaseConfig):
    if config.db_type == "postgresql":
        return PostgreSQLDataStore(config)
    # ... existing logic
```

## API Reference

### NBADataCollector

Main class for data collection.

**Methods:**
- `collect_season_data(season, data_types=None)`: Collect all data for a season
- `get_collection_status()`: Get current collection progress
- `close()`: Clean up connections

### NBAStatsClient

Low-level API client.

**Methods:**
- `get_games(season)`: Get all games for a season
- `get_player_stats(season)`: Get player statistics
- `search_players(name)`: Search for players by name
- `get_play_by_play(game_id)`: Get play-by-play data
- `get_shot_chart(player_id, season)`: Get shot chart data

### BatchProcessor

Batch processing with resumability.

**Methods:**
- `add_items(items)`: Add items to processing queue
- `process_batch(func, batch_size)`: Process items in batches
- `get_pending_items()`: Get unprocessed items
- `reset_failed_items()`: Retry failed items

## Contributing

1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality
4. Ensure all tests pass
5. Submit a pull request

## License

MIT License - see LICENSE file for details.

## Changelog

### v1.0.0
- Initial release
- Basic NBA data collection (players, teams, games, stats)
- Resumable batch processing
- SQLite database support
- Structured logging
- Configuration management
