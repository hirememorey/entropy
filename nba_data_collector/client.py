"""
NBA Stats API Client

A robust client for making requests to the NBA Stats API with built-in rate limiting,
retry logic, and proper headers handling.
"""

import time
import random
import logging
import requests
from typing import Dict, Any, Optional, List, Union
from dataclasses import dataclass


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
    user_agents: List[str] = None

    def __post_init__(self):
        if self.user_agents is None:
            self.user_agents = [
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:122.0) Gecko/20100101 Firefox/122.0",
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2.1 Safari/605.1.15",
                "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Edge/122.0.0.0 Safari/537.36"
            ]


class NBAStatsClient:
    """
    Client for making requests to the NBA Stats API.

    Features:
    - Automatic rate limiting and retry logic
    - Randomized user agents and headers
    - Exponential backoff for failed requests
    - Comprehensive error handling
    """

    def __init__(self, config: Optional[APIConfig] = None, logger: Optional[logging.Logger] = None):
        """
        Initialize the NBA Stats API client.

        Args:
            config: API configuration settings
            logger: Logger instance (creates one if not provided)
        """
        self.config = config or APIConfig()
        self.logger = logger or logging.getLogger(__name__)

        # Initialize session with proper headers
        self.session = requests.Session()
        self._setup_session_headers()

        self.logger.info("NBA Stats API client initialized")

    def _setup_session_headers(self) -> None:
        """Setup session headers for NBA API requests."""
        self.session.headers.update({
            "Accept": "*/*",
            "Accept-Language": "en-US,en;q=0.9",
            "Accept-Encoding": "gzip, deflate, br, zstd",
            "Host": "stats.nba.com",
            "Origin": "https://www.nba.com",
            "Referer": "https://www.nba.com/",
            "Connection": "keep-alive",
            "Cache-Control": "no-cache",
            "Pragma": "no-cache",
            "Sec-Fetch-Dest": "empty",
            "Sec-Fetch-Mode": "cors",
            "Sec-Fetch-Site": "same-site",
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/135.0.0.0 Safari/537.36"
        })

    def _get_request_headers(self) -> Dict[str, str]:
        """Get headers for API request with random user agent."""
        headers = self.session.headers.copy()
        headers["User-Agent"] = random.choice(self.config.user_agents)
        return headers

    def _handle_rate_limit(self, response: requests.Response) -> None:
        """Handle rate limiting by waiting for the specified time."""
        retry_after = int(response.headers.get("Retry-After", 30))
        self.logger.warning(f"Rate limited. Waiting {retry_after} seconds...")
        time.sleep(retry_after)

    def _calculate_backoff(self, attempt: int) -> float:
        """Calculate exponential backoff time."""
        backoff = min(
            self.config.retry_backoff_base * (self.config.retry_backoff_factor ** attempt),
            self.config.max_backoff_sleep
        )
        return backoff + random.uniform(self.config.min_sleep, self.config.max_sleep)

    def make_request(
        self,
        endpoint: str,
        params: Dict[str, Any],
        max_retries: Optional[int] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Make a request to the NBA Stats API with retries and backoff.

        Args:
            endpoint: API endpoint path (e.g., "/playbyplayv3")
            params: Query parameters for the request
            max_retries: Maximum number of retry attempts (overrides config)

        Returns:
            Optional[Dict[str, Any]]: JSON response data or None if request fails

        Raises:
            requests.exceptions.RequestException: If all retry attempts fail
        """
        if max_retries is None:
            max_retries = self.config.max_retries

        url = f"{self.config.base_url}{endpoint}"

        for attempt in range(max_retries):
            try:
                # Add random delay between requests
                time.sleep(random.uniform(self.config.min_sleep, self.config.max_sleep))

                start_time = time.time()
                response = self.session.get(
                    url,
                    params=params,
                    headers=self._get_request_headers(),
                    timeout=self.config.timeout
                )
                response_time = time.time() - start_time

                if response.status_code == 200:
                    self.logger.debug(f"API request successful: {endpoint} ({response_time:.2f}s)")
                    return response.json()
                elif response.status_code == 429:
                    self._handle_rate_limit(response)
                    continue
                else:
                    self.logger.error(
                        f"API request failed with status {response.status_code}: {endpoint}"
                    )

                # Calculate and apply backoff
                if attempt < max_retries - 1:
                    backoff = self._calculate_backoff(attempt)
                    self.logger.warning(f"Retrying in {backoff:.2f} seconds...")
                    time.sleep(backoff)

            except requests.exceptions.RequestException as e:
                self.logger.error(f"Request failed: {e}")
                if attempt < max_retries - 1:
                    backoff = self._calculate_backoff(attempt)
                    self.logger.warning(f"Retrying in {backoff:.2f} seconds...")
                    time.sleep(backoff)
                else:
                    raise

        return None

    # Common NBA API endpoints
    def get_play_by_play(self, game_id: str) -> Optional[Dict[str, Any]]:
        """Get play-by-play data for a game."""
        params = {
            "GameID": game_id,
            "StartPeriod": 1,
            "EndPeriod": 10,
            "StartRange": 0,
            "EndRange": 55800,
            "RangeType": 2
        }
        return self.make_request("/playbyplayv3", params)

    def get_player_stats(self, season: str, season_type: str = "Regular Season") -> Optional[Dict[str, Any]]:
        """Get player statistics for a season."""
        params = {
            "Season": season,
            "SeasonType": season_type,
            "LeagueID": "00",
            "PerMode": "Totals"
        }
        return self.make_request("/leaguedashplayerstats", params)

    def get_team_stats(self, season: str, season_type: str = "Regular Season") -> Optional[Dict[str, Any]]:
        """Get team statistics for a season."""
        params = {
            "Season": season,
            "SeasonType": season_type,
            "LeagueID": "00",
            "PerMode": "Totals"
        }
        return self.make_request("/leaguedashteamstats", params)

    def get_games(self, season: str) -> Optional[Dict[str, Any]]:
        """Get all games for a season."""
        params = {
            "Season": season,
            "LeagueID": "00"
        }
        return self.make_request("/leaguegamelog", params)

    def get_shot_chart(self, player_id: int, season: str, season_type: str = "Regular Season") -> Optional[Dict[str, Any]]:
        """Get shot chart data for a player."""
        params = {
            "PlayerID": player_id,
            "Season": season,
            "SeasonType": season_type,
            "LeagueID": "00",
            "ContextMeasure": "FGA"
        }
        return self.make_request("/shotchartdetail", params)

    def search_players(self, player_name: str) -> Optional[List[Dict[str, Any]]]:
        """Search for players by name."""
        params = {
            "PlayerName": player_name,
            "LeagueID": "00"
        }

        response = self.make_request("/commonplayerinfo", params)

        if not response or "resultSets" not in response:
            return None

        # Extract player data from the response
        players = []
        for result_set in response["resultSets"]:
            if result_set.get("name") == "CommonPlayerInfo":
                headers = result_set.get("headers", [])
                rows = result_set.get("rowSet", [])

                for row in rows:
                    player_data = dict(zip(headers, row))
                    if player_data.get("PERSON_ID"):  # Only include players with valid IDs
                        players.append({
                            "id": player_data.get("PERSON_ID"),
                            "full_name": player_data.get("DISPLAY_FIRST_LAST"),
                            "first_name": player_data.get("FIRST_NAME"),
                            "last_name": player_data.get("LAST_NAME"),
                            "is_active": player_data.get("IS_ACTIVE", False)
                        })
                break

        return players
