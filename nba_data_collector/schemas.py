"""
Database schemas for NBA data types.

Defines table schemas for different types of NBA data that can be collected.
"""

from typing import Dict


# Core NBA data schemas
NBA_SCHEMAS = {
    "players": """
        player_id INTEGER PRIMARY KEY,
        player_name TEXT NOT NULL,
        first_name TEXT,
        last_name TEXT,
        team_id INTEGER,
        team_abbreviation TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    """,

    "teams": """
        team_id INTEGER PRIMARY KEY,
        team_abbreviation TEXT NOT NULL UNIQUE,
        team_name TEXT,
        team_city TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    """,

    "games": """
        game_id TEXT PRIMARY KEY,
        season_id TEXT NOT NULL,
        game_date DATE NOT NULL,
        matchup TEXT NOT NULL,
        home_team_id INTEGER,
        away_team_id INTEGER,
        home_team_abbrev TEXT,
        away_team_abbrev TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    """,

    "player_season_stats": """
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        player_id INTEGER NOT NULL,
        season_id TEXT NOT NULL,
        player_name TEXT,
        team_abbreviation TEXT,
        age REAL,
        gp INTEGER,
        w INTEGER,
        l INTEGER,
        w_pct REAL,
        min REAL,
        pts REAL,
        reb REAL,
        ast REAL,
        stl REAL,
        blk REAL,
        fg_pct REAL,
        fg3_pct REAL,
        ft_pct REAL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (player_id) REFERENCES players (player_id)
    """,

    "player_game_stats": """
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        player_id INTEGER NOT NULL,
        game_id TEXT NOT NULL,
        team_id INTEGER,
        team_abbreviation TEXT,
        matchup TEXT,
        game_date DATE,
        wl TEXT,
        min REAL,
        pts REAL,
        reb REAL,
        ast REAL,
        stl REAL,
        blk REAL,
        fg_pct REAL,
        fg3_pct REAL,
        ft_pct REAL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (player_id) REFERENCES players (player_id),
        FOREIGN KEY (game_id) REFERENCES games (game_id)
    """,

    "shots": """
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        player_id INTEGER NOT NULL,
        game_id TEXT,
        game_event_id INTEGER,
        player_name TEXT,
        team_id INTEGER,
        team_name TEXT,
        period INTEGER,
        minutes_remaining INTEGER,
        seconds_remaining INTEGER,
        action_type TEXT,
        shot_type TEXT,
        shot_zone_basic TEXT,
        shot_zone_area TEXT,
        shot_zone_range TEXT,
        shot_distance REAL,
        loc_x INTEGER,
        loc_y INTEGER,
        shot_attempted_flag INTEGER,
        shot_made_flag INTEGER,
        game_date DATE,
        htm TEXT,
        vtm TEXT,
        season TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (player_id) REFERENCES players (player_id),
        FOREIGN KEY (game_id) REFERENCES games (game_id)
    """,

    "play_by_play": """
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        game_id TEXT NOT NULL,
        eventnum INTEGER,
        eventmsgtype INTEGER,
        eventmsgactiontype INTEGER,
        period INTEGER,
        wctimestring TEXT,
        pctimestring TEXT,
        homedescription TEXT,
        neutraldescription TEXT,
        visitordescription TEXT,
        score TEXT,
        scoremargin TEXT,
        person1type INTEGER,
        player1_id INTEGER,
        player1_name TEXT,
        player1_team_id INTEGER,
        player1_team_city TEXT,
        player1_team_nickname TEXT,
        player1_team_abbreviation TEXT,
        person2type INTEGER,
        player2_id INTEGER,
        player2_name TEXT,
        player2_team_id INTEGER,
        player2_team_city TEXT,
        player2_team_nickname TEXT,
        player2_team_abbreviation TEXT,
        person3type INTEGER,
        player3_id INTEGER,
        player3_name TEXT,
        player3_team_id INTEGER,
        player3_team_city TEXT,
        player3_team_nickname TEXT,
        player3_team_abbreviation TEXT,
        video_available_flag INTEGER,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (game_id) REFERENCES games (game_id)
    """
}


class SchemaManager:
    """Manages database schemas for NBA data collection."""

    def __init__(self, custom_schemas: Dict[str, str] = None):
        """
        Initialize schema manager.

        Args:
            custom_schemas: Additional custom schemas to include
        """
        self.schemas = NBA_SCHEMAS.copy()
        if custom_schemas:
            self.schemas.update(custom_schemas)

    def get_schema(self, table_name: str) -> str:
        """Get the schema for a specific table."""
        if table_name not in self.schemas:
            raise ValueError(f"Unknown table: {table_name}")
        return self.schemas[table_name]

    def get_all_schemas(self) -> Dict[str, str]:
        """Get all available schemas."""
        return self.schemas.copy()

    def add_schema(self, table_name: str, schema: str) -> None:
        """Add a custom schema."""
        self.schemas[table_name] = schema

    def remove_schema(self, table_name: str) -> None:
        """Remove a schema."""
        if table_name in self.schemas:
            del self.schemas[table_name]

    def get_table_names(self) -> list:
        """Get list of all table names."""
        return list(self.schemas.keys())

    # Convenience methods for common schema groups
    def get_core_schemas(self) -> Dict[str, str]:
        """Get schemas for core NBA entities (players, teams, games)."""
        return {
            name: schema for name, schema in self.schemas.items()
            if name in ["players", "teams", "games"]
        }

    def get_stats_schemas(self) -> Dict[str, str]:
        """Get schemas for statistical data."""
        return {
            name: schema for name, schema in self.schemas.items()
            if "stats" in name or name in ["shots", "play_by_play"]
        }

    def get_advanced_schemas(self) -> Dict[str, str]:
        """Get schemas for advanced analytics data."""
        return {
            name: schema for name, schema in self.schemas.items()
            if name not in ["players", "teams", "games", "player_season_stats", "player_game_stats"]
        }


# Default schema manager instance
default_schema_manager = SchemaManager()
