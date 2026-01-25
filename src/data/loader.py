"""
NBA Historical Data Loader
Loads extensive play-by-play data for training trading models
"""

import time
import os
import json
from datetime import datetime
from typing import Optional, List, Dict, Any
import pandas as pd
import numpy as np
from tqdm import tqdm

from nba_api.stats.endpoints import (
    playbyplayv2,
    leaguegamefinder,
    boxscoresummaryv2,
    boxscoretraditionalv2,
)
from nba_api.stats.static import teams


class NBADataLoader:
    """Load and process historical NBA data for trading model training"""

    # Rate limiting - NBA API can be sensitive
    REQUEST_DELAY = 0.6  # seconds between requests

    def __init__(self, data_dir: str = "data"):
        self.data_dir = data_dir
        self.teams_df = pd.DataFrame(teams.get_teams())
        os.makedirs(data_dir, exist_ok=True)
        os.makedirs(f"{data_dir}/games", exist_ok=True)
        os.makedirs(f"{data_dir}/playbyplay", exist_ok=True)

    def get_all_games_for_season(self, season: str) -> pd.DataFrame:
        """
        Get all games for a given season

        Args:
            season: Season string like "2023-24"

        Returns:
            DataFrame with all games
        """
        cache_path = f"{self.data_dir}/games/season_{season.replace('-', '_')}.parquet"

        if os.path.exists(cache_path):
            print(f"Loading cached games for {season}")
            return pd.read_parquet(cache_path)

        print(f"Fetching games for season {season}...")
        all_games = []

        for team in tqdm(self.teams_df.itertuples(), total=len(self.teams_df), desc="Teams"):
            try:
                game_finder = leaguegamefinder.LeagueGameFinder(
                    team_id_nullable=team.id,
                    season_nullable=season,
                    season_type_nullable="Regular Season"
                )
                games = game_finder.get_data_frames()[0]
                all_games.append(games)
                time.sleep(self.REQUEST_DELAY)
            except Exception as e:
                print(f"Error fetching games for {team.full_name}: {e}")
                continue

        if all_games:
            df = pd.concat(all_games, ignore_index=True)
            # Remove duplicates (each game appears twice, once per team)
            df = df.drop_duplicates(subset=['GAME_ID'])
            df.to_parquet(cache_path)
            return df

        return pd.DataFrame()

    def get_play_by_play(self, game_id: str) -> Optional[pd.DataFrame]:
        """
        Get play-by-play data for a specific game

        Args:
            game_id: 10-digit game ID

        Returns:
            DataFrame with play-by-play data or None
        """
        cache_path = f"{self.data_dir}/playbyplay/{game_id}.parquet"

        if os.path.exists(cache_path):
            return pd.read_parquet(cache_path)

        try:
            pbp = playbyplayv2.PlayByPlayV2(
                game_id=game_id,
                start_period=1,
                end_period=10  # Cover all periods including OT
            )
            df = pbp.get_data_frames()[0]
            df.to_parquet(cache_path)
            time.sleep(self.REQUEST_DELAY)
            return df
        except Exception as e:
            print(f"Error fetching play-by-play for {game_id}: {e}")
            return None

    def get_box_score(self, game_id: str) -> Optional[Dict[str, pd.DataFrame]]:
        """Get box score data for a game"""
        try:
            box = boxscoretraditionalv2.BoxScoreTraditionalV2(game_id=game_id)
            time.sleep(self.REQUEST_DELAY)
            return {
                'player_stats': box.get_data_frames()[0],
                'team_stats': box.get_data_frames()[1]
            }
        except Exception as e:
            print(f"Error fetching box score for {game_id}: {e}")
            return None

    def get_game_summary(self, game_id: str) -> Optional[Dict[str, pd.DataFrame]]:
        """Get game summary including final score and game info"""
        try:
            summary = boxscoresummaryv2.BoxScoreSummaryV2(game_id=game_id)
            time.sleep(self.REQUEST_DELAY)
            data_frames = summary.get_data_frames()
            return {
                'game_summary': data_frames[0],
                'line_score': data_frames[5] if len(data_frames) > 5 else pd.DataFrame()
            }
        except Exception as e:
            print(f"Error fetching game summary for {game_id}: {e}")
            return None

    def load_extensive_historical_data(
        self,
        seasons: List[str] = None,
        max_games_per_season: int = None
    ) -> Dict[str, pd.DataFrame]:
        """
        Load extensive historical data for multiple seasons

        Args:
            seasons: List of season strings. Defaults to last 5 seasons
            max_games_per_season: Limit games per season (for testing)

        Returns:
            Dict with 'games' and 'playbyplay' DataFrames
        """
        if seasons is None:
            # Default to last 5 complete seasons
            seasons = ["2019-20", "2020-21", "2021-22", "2022-23", "2023-24"]

        all_games = []
        all_pbp = []

        for season in seasons:
            print(f"\n{'='*50}")
            print(f"Processing season: {season}")
            print(f"{'='*50}")

            games_df = self.get_all_games_for_season(season)
            if games_df.empty:
                continue

            all_games.append(games_df)

            game_ids = games_df['GAME_ID'].unique()
            if max_games_per_season:
                game_ids = game_ids[:max_games_per_season]

            print(f"Loading play-by-play for {len(game_ids)} games...")
            for game_id in tqdm(game_ids, desc="Games"):
                pbp_df = self.get_play_by_play(game_id)
                if pbp_df is not None and not pbp_df.empty:
                    pbp_df['SEASON'] = season
                    all_pbp.append(pbp_df)

        result = {
            'games': pd.concat(all_games, ignore_index=True) if all_games else pd.DataFrame(),
            'playbyplay': pd.concat(all_pbp, ignore_index=True) if all_pbp else pd.DataFrame()
        }

        # Save combined data
        if not result['games'].empty:
            result['games'].to_parquet(f"{self.data_dir}/all_games.parquet")
        if not result['playbyplay'].empty:
            result['playbyplay'].to_parquet(f"{self.data_dir}/all_playbyplay.parquet")

        print(f"\n{'='*50}")
        print(f"Data Loading Complete!")
        print(f"Total Games: {len(result['games'])}")
        print(f"Total Play-by-Play Events: {len(result['playbyplay'])}")
        print(f"{'='*50}")

        return result

    def load_cached_data(self) -> Dict[str, pd.DataFrame]:
        """Load previously cached data"""
        result = {}

        games_path = f"{self.data_dir}/all_games.parquet"
        pbp_path = f"{self.data_dir}/all_playbyplay.parquet"

        if os.path.exists(games_path):
            result['games'] = pd.read_parquet(games_path)
        else:
            result['games'] = pd.DataFrame()

        if os.path.exists(pbp_path):
            result['playbyplay'] = pd.read_parquet(pbp_path)
        else:
            result['playbyplay'] = pd.DataFrame()

        return result


class PlayByPlayProcessor:
    """Process play-by-play data into features for trading model"""

    # Event message types from NBA API
    EVENT_TYPES = {
        1: 'FIELD_GOAL_MADE',
        2: 'FIELD_GOAL_MISSED',
        3: 'FREE_THROW',
        4: 'REBOUND',
        5: 'TURNOVER',
        6: 'FOUL',
        7: 'VIOLATION',
        8: 'SUBSTITUTION',
        9: 'TIMEOUT',
        10: 'JUMP_BALL',
        11: 'EJECTION',
        12: 'PERIOD_BEGIN',
        13: 'PERIOD_END',
        18: 'INSTANT_REPLAY',
        20: 'STOPPAGE'
    }

    def __init__(self):
        pass

    def extract_game_states(self, pbp_df: pd.DataFrame) -> pd.DataFrame:
        """
        Extract game states from play-by-play data

        Creates a time-series of game states with score, momentum, etc.
        """
        if pbp_df.empty:
            return pd.DataFrame()

        game_id = pbp_df['GAME_ID'].iloc[0]

        states = []

        for idx, row in pbp_df.iterrows():
            # Parse score from SCORE column (format: "AWAY - HOME")
            score_str = row.get('SCORE', '')
            home_score, away_score = 0, 0
            if pd.notna(score_str) and score_str:
                try:
                    parts = str(score_str).split(' - ')
                    if len(parts) == 2:
                        away_score = int(parts[0])
                        home_score = int(parts[1])
                except:
                    pass

            # Parse time remaining
            period = row.get('PERIOD', 1)
            pc_time = row.get('PCTIMESTRING', '12:00')
            try:
                minutes, seconds = map(int, str(pc_time).split(':'))
                time_in_period = (12 * 60) - (minutes * 60 + seconds)  # seconds elapsed in period
                total_time_elapsed = ((period - 1) * 12 * 60) + time_in_period
            except:
                time_in_period = 0
                total_time_elapsed = 0

            state = {
                'game_id': game_id,
                'event_num': row.get('EVENTNUM', idx),
                'period': period,
                'time_remaining_period': pc_time,
                'total_time_elapsed': total_time_elapsed,
                'home_score': home_score,
                'away_score': away_score,
                'score_diff': home_score - away_score,
                'event_type': row.get('EVENTMSGTYPE', 0),
                'event_action': row.get('EVENTMSGACTIONTYPE', 0),
                'home_description': row.get('HOMEDESCRIPTION', ''),
                'away_description': row.get('VISITORDESCRIPTION', ''),
                'neutral_description': row.get('NEUTRALDESCRIPTION', ''),
            }
            states.append(state)

        return pd.DataFrame(states)

    def calculate_momentum_features(self, states_df: pd.DataFrame, window: int = 10) -> pd.DataFrame:
        """
        Calculate momentum features from game states

        Key momentum indicators:
        - Scoring runs (points in last N events)
        - Score differential velocity (rate of change)
        - Event type patterns (consecutive scores, turnovers, etc.)
        """
        if states_df.empty:
            return states_df

        df = states_df.copy()

        # Calculate point changes
        df['home_points_scored'] = df['home_score'].diff().fillna(0).clip(lower=0)
        df['away_points_scored'] = df['away_score'].diff().fillna(0).clip(lower=0)

        # Rolling scoring runs
        df['home_run'] = df['home_points_scored'].rolling(window=window, min_periods=1).sum()
        df['away_run'] = df['away_points_scored'].rolling(window=window, min_periods=1).sum()
        df['run_diff'] = df['home_run'] - df['away_run']

        # Score differential velocity (how fast lead is changing)
        df['score_diff_velocity'] = df['score_diff'].diff().rolling(window=5, min_periods=1).mean()

        # Momentum indicator: who's trending
        df['momentum'] = np.where(
            df['run_diff'] > 3, 1,  # Home has momentum
            np.where(df['run_diff'] < -3, -1, 0)  # Away has momentum or neutral
        )

        # Consecutive scoring events
        df['is_home_score'] = (df['home_points_scored'] > 0).astype(int)
        df['is_away_score'] = (df['away_points_scored'] > 0).astype(int)

        # Calculate streaks
        df['home_streak'] = df.groupby(
            (df['is_home_score'] != df['is_home_score'].shift()).cumsum()
        )['is_home_score'].cumsum() * df['is_home_score']

        df['away_streak'] = df.groupby(
            (df['is_away_score'] != df['is_away_score'].shift()).cumsum()
        )['is_away_score'].cumsum() * df['is_away_score']

        return df

    def identify_critical_moments(self, states_df: pd.DataFrame) -> pd.DataFrame:
        """
        Identify critical moments in games that are high-conviction trading opportunities

        Critical moments:
        - Large scoring runs (8-0, 10-0, etc.)
        - Comeback situations
        - Late game scenarios with close scores
        - Timeout effects (momentum shifts)
        """
        if states_df.empty:
            return states_df

        df = states_df.copy()

        # Calculate game progress (0 to 1)
        max_time = df['total_time_elapsed'].max()
        if max_time > 0:
            df['game_progress'] = df['total_time_elapsed'] / max_time
        else:
            df['game_progress'] = 0

        # Identify large runs (8+ points unanswered)
        df['large_home_run'] = df['home_run'] >= 8
        df['large_away_run'] = df['away_run'] >= 8

        # Comeback situations: team was down significantly but now within striking distance
        df['was_home_down'] = df['score_diff'].rolling(window=50, min_periods=1).min() < -10
        df['was_away_down'] = df['score_diff'].rolling(window=50, min_periods=1).max() > 10
        df['home_comeback'] = df['was_home_down'] & (df['score_diff'] >= -3)
        df['away_comeback'] = df['was_away_down'] & (df['score_diff'] <= 3)

        # Late game close scenarios
        df['late_game'] = df['game_progress'] > 0.85
        df['close_game'] = abs(df['score_diff']) <= 6
        df['late_close'] = df['late_game'] & df['close_game']

        # Blowout detection (reduced volatility, predictable outcome)
        df['blowout'] = abs(df['score_diff']) > 20
        df['late_blowout'] = df['late_game'] & df['blowout']

        return df

    def process_game(self, pbp_df: pd.DataFrame) -> pd.DataFrame:
        """Process a single game's play-by-play into trading features"""
        states = self.extract_game_states(pbp_df)
        states = self.calculate_momentum_features(states)
        states = self.identify_critical_moments(states)
        return states

    def process_all_games(self, all_pbp_df: pd.DataFrame) -> pd.DataFrame:
        """Process all games into trading features"""
        if all_pbp_df.empty:
            return pd.DataFrame()

        all_processed = []
        game_ids = all_pbp_df['GAME_ID'].unique()

        print(f"Processing {len(game_ids)} games into trading features...")
        for game_id in tqdm(game_ids, desc="Processing games"):
            game_pbp = all_pbp_df[all_pbp_df['GAME_ID'] == game_id]
            processed = self.process_game(game_pbp)
            if not processed.empty:
                all_processed.append(processed)

        if all_processed:
            return pd.concat(all_processed, ignore_index=True)
        return pd.DataFrame()
