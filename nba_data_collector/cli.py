"""
Command-line interface for NBA Data Collector.
"""

import argparse
import sys
from pathlib import Path
from typing import List

from . import NBADataCollector, CollectorConfig, setup_logging, get_logger


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="NBA Data Collector - Collect NBA data from the official Stats API"
    )

    parser.add_argument(
        "command",
        choices=["collect", "status"],
        help="Command to run"
    )

    parser.add_argument(
        "--season",
        help="NBA season (e.g., 2023-24)"
    )

    parser.add_argument(
        "--data-types",
        help="Comma-separated list of data types to collect"
    )

    parser.add_argument(
        "--config",
        help="Path to configuration file"
    )

    parser.add_argument(
        "--db-path",
        default="nba_data.db",
        help="Database file path"
    )

    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
        help="Logging level"
    )

    parser.add_argument(
        "--log-file",
        help="Log file path"
    )

    args = parser.parse_args()

    # Setup logging
    setup_logging(
        log_level=args.log_level,
        log_file=args.log_file,
        console_output=True
    )

    logger = get_logger(__name__)

    try:
        if args.command == "collect":
            # Parse data types
            data_types = None
            if args.data_types:
                data_types = [dt.strip() for dt in args.data_types.split(",")]

            # Create config
            config = CollectorConfig()
            config.database.connection_string = args.db_path
            if data_types:
                config.data_types = data_types

            # Create collector
            collector = NBADataCollector(config)

            if args.season:
                # Collect specific season
                logger.info(f"Collecting data for season {args.season}")
                result = collector.collect_season_data(args.season, data_types)
                logger.info(f"Collection completed: {result}")
            else:
                # Collect all configured seasons
                for season in config.seasons:
                    logger.info(f"Collecting data for season {season}")
                    result = collector.collect_season_data(season, data_types)
                    logger.info(f"Season {season} completed: {result}")

            collector.close()

        elif args.command == "status":
            config = CollectorConfig()
            config.database.connection_string = args.db_path
            collector = NBADataCollector(config)
            status = collector.get_collection_status()
            print("Collection Status:")
            print(f"  Database: {args.db_path}")
            print(f"  Seasons: {status['config']['seasons']}")
            print(f"  Data Types: {status['config']['data_types']}")
            print(f"  Batch Stats: {status['batch_processor_stats']}")
            collector.close()

    except Exception as e:
        logger.error(f"Command failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
