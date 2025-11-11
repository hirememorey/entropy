"""Tests for NBA Stats API client."""

import pytest
from unittest.mock import Mock, patch
from nba_data_collector.client import NBAStatsClient, APIConfig


class TestNBAStatsClient:
    """Test cases for NBA Stats API client."""

    def test_init(self):
        """Test client initialization."""
        client = NBAStatsClient()
        assert client.config.base_url == "https://stats.nba.com/stats"
        assert client.config.max_retries == 12

    def test_init_with_config(self):
        """Test client initialization with custom config."""
        config = APIConfig(max_retries=5, timeout=60)
        client = NBAStatsClient(config)
        assert client.config.max_retries == 5
        assert client.config.timeout == 60

    @patch('requests.Session.get')
    def test_make_request_success(self, mock_get):
        """Test successful API request."""
        # Mock successful response
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"resultSets": []}
        mock_get.return_value = mock_response

        client = NBAStatsClient()
        result = client.make_request("/test", {"param": "value"})

        assert result == {"resultSets": []}
        mock_get.assert_called_once()

    @patch('requests.Session.get')
    def test_make_request_rate_limit(self, mock_get):
        """Test rate limit handling."""
        # Mock rate limit response, then success
        rate_limit_response = Mock()
        rate_limit_response.status_code = 429
        rate_limit_response.headers = {"Retry-After": "1"}

        success_response = Mock()
        success_response.status_code = 200
        success_response.json.return_value = {"resultSets": []}

        mock_get.side_effect = [rate_limit_response, success_response]

        client = NBAStatsClient()
        result = client.make_request("/test", {"param": "value"})

        assert result == {"resultSets": []}
        assert mock_get.call_count == 2

    def test_get_games_params(self):
        """Test get_games parameter construction."""
        client = NBAStatsClient()
        
        with patch.object(client, 'make_request') as mock_request:
            mock_request.return_value = {"resultSets": []}
            client.get_games("2023-24")
            
            expected_params = {
                "Season": "2023-24",
                "LeagueID": "00"
            }
            mock_request.assert_called_with("/leaguegamelog", expected_params)

    def test_search_players_params(self):
        """Test search_players parameter construction."""
        client = NBAStatsClient()
        
        with patch.object(client, 'make_request') as mock_request:
            mock_request.return_value = {"resultSets": []}
            client.search_players("LeBron James")
            
            expected_params = {
                "PlayerName": "LeBron James",
                "LeagueID": "00"
            }
            mock_request.assert_called_with("/commonplayerinfo", expected_params)
