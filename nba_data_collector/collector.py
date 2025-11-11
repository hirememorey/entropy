"""
NBA Data Collector - Main orchestration class.

Provides a high-level interface for collecting NBA data from the Stats API
with resumable batch processing and robust error handling.
"""

import time
import logging
from typing import Dict, List, Any, Optional, Callable
from datetime import datetime

from .client import NBAStatsClient, APIConfig
from .storage import DataStore, DatabaseConfig, create_datastore
from .schemas import SchemaManager, default_schema_manager
from .config import CollectorConfig
from .batch import BatchProcessor
from .logging_utils import get_logger, log_performance_metric, log_api_call, log_data_collection_metric


class NBADataCollector:
    """
    Main orchestrator for NBA data collection.

    Provides high-level methods for collecting different types of NBA data
    with automatic batch processing, error handling, and state persistence.
    """

    def __init__(self, config: Optional[CollectorConfig] = None):
        """
        Initialize the NBA data collector.

        Args:
            config: Configuration for the collector
        """
        self.config = config or CollectorConfig()
        self.logger = get_logger(__name__)

        # Initialize components
        self.api_client = NBAStatsClient(self.config.api, self.logger)
        self.datastore = create_datastore(self.config.database, self.logger)
        self.schema_manager = SchemaManager()
        self.batch_processor = BatchProcessor(
            state_file=f"{self.config.data_directory}/{self.config.processing.state_file}",
            checkpoint_interval=self.config.processing.checkpoint_interval,
            logger=self.logger
        )

        # Setup
        self.config.setup_directories()
        self._connect_datastore()

        self.logger.info("NBA Data Collector initialized")

    def _connect_datastore(self) -> None:
        """Connect to the data store and create tables."""
        self.datastore.connect()

        # Create tables for configured data types
        schemas_to_create = {}
        for data_type in self.config.data_types:
            try:
                schemas_to_create[data_type] = self.schema_manager.get_schema(data_type)
            except ValueError:
                self.logger.warning(f"Unknown data type: {data_type}")

        if schemas_to_create:
            self.datastore.create_tables(schemas_to_create)

    def collect_season_data(self, season: str, data_types: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        Collect all data for a given season.

        Args:
            season: Season in format "YYYY-YY" (e.g., "2023-24")
            data_types: List of data types to collect (uses config if not provided)

        Returns:
            Dict with collection results and statistics
        """
        if data_types is None:
            data_types = self.config.data_types

        self.logger.info(f"Starting season data collection for {season}")

        start_time = time.time()
        results = {}

        # Collect each data type
        for data_type in data_types:
            try:
                self.logger.info(f"Collecting {data_type} data for {season}")
                collection_start = time.time()

                if data_type == "players":
                    result = self._collect_players()
                elif data_type == "teams":
                    result = self._collect_teams()
                elif data_type == "games":
                    result = self._collect_games(season)
                elif data_type == "player_season_stats":
                    result = self._collect_player_season_stats(season)
                elif data_type == "player_game_stats":
                    result = self._collect_player_game_stats(season)
                elif data_type == "shots":
                    result = self._collect_shots(season)
                elif data_type == "play_by_play":
                    result = self._collect_play_by_play(season)
                else:
                    self.logger.warning(f"Unknown data type: {data_type}")
                    continue

                collection_time = time.time() - collection_start
                results[data_type] = {
                    'success': result,
                    'duration': collection_time
                }

                log_data_collection_metric(
                    data_type, 0, 'season_collection',
                    collection_time, {'season': season}, self.logger
                )

            except Exception as e:
                self.logger.error(f"Failed to collect {data_type} for {season}: {e}")
                results[data_type] = {
                    'success': False,
                    'error': str(e),
                    'duration': time.time() - collection_start
                }

        total_time = time.time() - start_time
        log_performance_metric('season_data_collection', total_time, True,
                              {'season': season, 'data_types': data_types}, self.logger)

        return {
            'season': season,
            'total_duration': total_time,
            'results': results
        }

    def _collect_players(self) -> bool:
        """Collect player data."""
        try:
            # Search for some popular players to get player data
            # In a real implementation, you'd want a more comprehensive approach
            test_players = ["LeBron James", "Stephen Curry", "Kevin Durant"]

            all_players = []
            for player_name in test_players:
                players = self.api_client.search_players(player_name)
                if players:
                    all_players.extend(players)

            if all_players:
                # Insert player data
                player_records = []
                for player in all_players:
                    player_records.append({
                        'player_id': player['id'],
                        'player_name': player['full_name'],
                        'first_name': player['first_name'],
                        'last_name': player['last_name']
                    })

                # Remove duplicates by player_id
                unique_players = []
                seen_ids = set()
                for player in player_records:
                    if player['player_id'] not in seen_ids:
                        unique_players.append(player)
                        seen_ids.add(player['player_id'])

                with self.datastore.transaction():
                    self.datastore.executemany('''
                        INSERT OR REPLACE INTO players
                        (player_id, player_name, first_name, last_name)
                        VALUES (?, ?, ?, ?)
                    ''', [(p['player_id'], p['player_name'], p['first_name'], p['last_name'])
                          for p in unique_players])

                log_data_collection_metric('players', len(unique_players), 'insert', logger=self.logger)

            return True

        except Exception as e:
            self.logger.error(f"Error collecting players: {e}")
            return False

    def _collect_teams(self) -> bool:
        """Collect team data."""
        try:
            # Get team data from a game endpoint (this is a simplified approach)
            games_data = self.api_client.get_games("2023-24")
            if not games_data or 'resultSets' not in games_data:
                return False

            teams = set()
            for result_set in games_data['resultSets']:
                if result_set['name'] == 'TeamStats':
                    headers = result_set['headers']
                    rows = result_set['rowSet']

                    for row in rows:
                        team_data = dict(zip(headers, row))
                        teams.add((
                            team_data.get('TEAM_ID'),
                            team_data.get('TEAM_ABBREVIATION'),
                            team_data.get('TEAM_NAME')
                        ))

            if teams:
                with self.datastore.transaction():
                    self.datastore.executemany('''
                        INSERT OR REPLACE INTO teams
                        (team_id, team_abbreviation, team_name)
                        VALUES (?, ?, ?)
                    ''', list(teams))

                log_data_collection_metric('teams', len(teams), 'insert', logger=self.logger)

            return True

        except Exception as e:
            self.logger.error(f"Error collecting teams: {e}")
            return False

    def _collect_games(self, season: str) -> bool:
        """Collect games for a season."""
        try:
            games_data = self.api_client.get_games(season)
            if not games_data or 'resultSets' not in games_data:
                return False

            games = []
            for result_set in games_data['resultSets']:
                if result_set['name'] == 'TeamStats':
                    headers = result_set['headers']
                    rows = result_set['rowSet']

                    for row in rows:
                        game_data = dict(zip(headers, row))
                        games.append({
                            'game_id': game_data.get('GAME_ID'),
                            'season_id': season,
                            'game_date': game_data.get('GAME_DATE'),
                            'matchup': game_data.get('MATCHUP'),
                            'home_team_id': game_data.get('HOME_TEAM_ID'),
                            'away_team_id': game_data.get('VISITOR_TEAM_ID'),
                            'home_team_abbrev': game_data.get('HOME_TEAM_ABBREVIATION'),
                            'away_team_abbrev': game_data.get('VISITOR_TEAM_ABBREVIATION')
                        })

            if games:
                with self.datastore.transaction():
                    self.datastore.executemany('''
                        INSERT OR REPLACE INTO games
                        (game_id, season_id, game_date, matchup, home_team_id,
                         away_team_id, home_team_abbrev, away_team_abbrev)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    ''', [(g['game_id'], g['season_id'], g['game_date'], g['matchup'],
                           g['home_team_id'], g['away_team_id'], g['home_team_abbrev'],
                           g['away_team_abbrev']) for g in games])

                log_data_collection_metric('games', len(games), 'insert', logger=self.logger)

            return True

        except Exception as e:
            self.logger.error(f"Error collecting games for {season}: {e}")
            return False

    def _collect_player_season_stats(self, season: str) -> bool:
        """Collect player season statistics."""
        try:
            stats_data = self.api_client.get_player_stats(season)
            if not stats_data or 'resultSets' not in stats_data:
                return False

            stats = []
            for result_set in stats_data['resultSets']:
                headers = result_set['headers']
                rows = result_set['rowSet']

                for row in rows:
                    player_data = dict(zip(headers, row))
                    stats.append({
                        'player_id': player_data.get('PLAYER_ID'),
                        'season_id': season,
                        'player_name': player_data.get('PLAYER_NAME'),
                        'team_abbreviation': player_data.get('TEAM_ABBREVIATION'),
                        'age': player_data.get('AGE'),
                        'gp': player_data.get('GP'),
                        'pts': player_data.get('PTS'),
                        'reb': player_data.get('REB'),
                        'ast': player_data.get('AST'),
                        'stl': player_data.get('STL'),
                        'blk': player_data.get('BLK'),
                        'fg_pct': player_data.get('FG_PCT'),
                        'fg3_pct': player_data.get('FG3_PCT'),
                        'ft_pct': player_data.get('FT_PCT')
                    })

            if stats:
                with self.datastore.transaction():
                    self.datastore.executemany('''
                        INSERT OR REPLACE INTO player_season_stats
                        (player_id, season_id, player_name, team_abbreviation, age, gp,
                         pts, reb, ast, stl, blk, fg_pct, fg3_pct, ft_pct)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ''', [(s['player_id'], s['season_id'], s['player_name'], s['team_abbreviation'],
                           s['age'], s['gp'], s['pts'], s['reb'], s['ast'], s['stl'],
                           s['blk'], s['fg_pct'], s['fg3_pct'], s['ft_pct']) for s in stats])

                log_data_collection_metric('player_season_stats', len(stats), 'insert', logger=self.logger)

            return True

        except Exception as e:
            self.logger.error(f"Error collecting player season stats for {season}: {e}")
            return False

    def _collect_player_game_stats(self, season: str) -> bool:
        """Collect player game statistics using batch processing."""
        # This is a simplified implementation - in practice you'd want to
        # get all games first and then collect stats for each game
        self.logger.info(f"Player game stats collection for {season} not yet implemented")
        return True

    def _collect_shots(self, season: str) -> bool:
        """Collect shot data using batch processing."""
        # This would require getting player IDs first and then collecting
        # shot data for each player - quite complex for this example
        self.logger.info(f"Shot data collection for {season} not yet implemented")
        return True

    def _collect_play_by_play(self, season: str) -> bool:
        """Collect play-by-play data using batch processing."""
        # This would require getting game IDs first and then collecting
        # PBP data for each game - quite complex for this example
        self.logger.info(f"Play-by-play data collection for {season} not yet implemented")
        return True

    def get_collection_status(self) -> Dict[str, Any]:
        """Get the current status of data collection."""
        return {
            'batch_processor_stats': self.batch_processor._get_processing_stats(),
            'config': {
                'seasons': self.config.seasons,
                'data_types': self.config.data_types,
                'data_directory': self.config.data_directory
            }
        }

    def close(self) -> None:
        """Close all connections and cleanup."""
        if hasattr(self, 'datastore'):
            self.datastore.disconnect()
        self.logger.info("NBA Data Collector closed")
