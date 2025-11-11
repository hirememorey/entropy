#!/usr/bin/env python3
"""
Basic usage example for NBA Data Collector.

This example demonstrates how to collect NBA data for a season.
"""

from nba_data_collector import NBADataCollector, CollectorConfig, setup_logging

def main():
    """Main example function."""

    # Setup logging
    setup_logging(
        log_level="INFO",
        console_output=True,
        enable_monitoring=True
    )

    # Create configuration
    config = CollectorConfig(
        seasons=["2023-24"],
        data_types=["players", "teams", "games", "player_season_stats"],
        database=DatabaseConfig(connection_string="example_nba_data.db")
    )

    # Create collector
    collector = NBADataCollector(config)

    try:
        print("Starting NBA data collection...")

        # Collect data for the season
        result = collector.collect_season_data("2023-24")

        print("
Collection completed!"        print(".2f")
        print("
Results:"        for data_type, info in result['results'].items():
            status = "✅" if info['success'] else "❌"
            print(".2f")

        # Show collection status
        status = collector.get_collection_status()
        print("
Final Status:"        print(f"  Completed items: {status['batch_processor_stats']['completed']}")
        print(f"  Pending items: {status['batch_processor_stats']['pending']}")
        print(f"  Failed items: {status['batch_processor_stats']['failed']}")

    except Exception as e:
        print(f"Error during collection: {e}")
    finally:
        collector.close()

if __name__ == "__main__":
    main()
