"""
NBA Live Trading Interface

Real-time game monitoring and trading signal generation
Operates like a professional trading desk
"""

import time
from datetime import datetime
from typing import Dict, List, Optional, Callable, Tuple
from dataclasses import dataclass, field
import pandas as pd
import numpy as np

from nba_api.live.nba.endpoints import scoreboard, boxscore, playbyplay
from nba_api.stats.endpoints import scoreboardv2

from .signals import (
    TradingSignal, SignalType, ConvictionLevel,
    HighConvictionSignalGenerator, TradingStrategy,
    MomentumAnalyzer, BlowoutDetector
)


@dataclass
class LiveGameState:
    """Current state of a live game"""
    game_id: str
    home_team: str
    away_team: str
    home_score: int
    away_score: int
    period: int
    time_remaining: str
    game_status: int  # 1=not started, 2=in progress, 3=finished

    # Calculated fields
    score_diff: int = 0
    home_run: float = 0.0
    away_run: float = 0.0
    momentum: float = 0.0
    game_progress: float = 0.0

    # Recent events for momentum calculation
    recent_events: List[Dict] = field(default_factory=list)

    # Trading state
    current_signal: Optional[TradingSignal] = None
    active_position: Optional[Dict] = None


class LiveGameMonitor:
    """
    Monitors live NBA games and generates trading signals

    Professional trading desk features:
    - Real-time game state tracking
    - Momentum calculation from play-by-play
    - High-conviction signal generation
    - Position management
    """

    def __init__(self, min_confidence: float = 0.90):
        self.signal_generator = HighConvictionSignalGenerator()
        self.signal_generator.min_confidence = min_confidence
        self.strategy = TradingStrategy()
        self.momentum_analyzer = MomentumAnalyzer()
        self.blowout_detector = BlowoutDetector()

        self.active_games: Dict[str, LiveGameState] = {}
        self.signal_history: List[TradingSignal] = []
        self.callbacks: List[Callable] = []

    def add_signal_callback(self, callback: Callable):
        """Add callback function to be called when signal is generated"""
        self.callbacks.append(callback)

    def _notify_signal(self, signal: TradingSignal, game: LiveGameState):
        """Notify all callbacks of new signal"""
        for callback in self.callbacks:
            try:
                callback(signal, game)
            except Exception as e:
                print(f"Callback error: {e}")

    def fetch_live_games(self) -> List[Dict]:
        """Fetch current live games from NBA API"""
        try:
            board = scoreboard.ScoreBoard()
            games = board.games.get_dict()
            return games if games else []
        except Exception as e:
            print(f"Error fetching scoreboard: {e}")
            return []

    def fetch_play_by_play(self, game_id: str) -> List[Dict]:
        """Fetch live play-by-play for a game"""
        try:
            pbp = playbyplay.PlayByPlay(game_id)
            actions = pbp.actions.get_dict()
            return actions if actions else []
        except Exception as e:
            print(f"Error fetching play-by-play for {game_id}: {e}")
            return []

    def parse_time_remaining(self, time_str: str) -> int:
        """Parse time string to seconds"""
        try:
            if ':' in str(time_str):
                parts = str(time_str).replace('PT', '').replace('M', ':').replace('S', '').split(':')
                if len(parts) >= 2:
                    return int(float(parts[0])) * 60 + int(float(parts[1]))
        except:
            pass
        return 720

    def update_game_state(self, game_data: Dict) -> LiveGameState:
        """
        Update or create game state from API data

        Args:
            game_data: Raw game data from NBA API

        Returns:
            Updated LiveGameState
        """
        game_id = game_data.get('gameId', '')

        # Parse scores
        home_score = game_data.get('homeTeam', {}).get('score', 0)
        away_score = game_data.get('awayTeam', {}).get('score', 0)

        # Create or update state
        state = self.active_games.get(game_id, LiveGameState(
            game_id=game_id,
            home_team=game_data.get('homeTeam', {}).get('teamTricode', 'HOME'),
            away_team=game_data.get('awayTeam', {}).get('teamTricode', 'AWAY'),
            home_score=0,
            away_score=0,
            period=1,
            time_remaining='12:00',
            game_status=1
        ))

        # Update with current data
        state.home_score = home_score
        state.away_score = away_score
        state.score_diff = home_score - away_score
        state.period = game_data.get('period', 1)
        state.time_remaining = game_data.get('gameClock', '12:00')
        state.game_status = game_data.get('gameStatus', 1)

        # Calculate game progress
        period = state.period
        time_remaining_seconds = self.parse_time_remaining(state.time_remaining)
        time_elapsed = ((period - 1) * 12 * 60) + (12 * 60 - time_remaining_seconds)
        max_time = 48 * 60  # 48 minutes regulation
        state.game_progress = min(1.0, time_elapsed / max_time)

        self.active_games[game_id] = state
        return state

    def calculate_live_momentum(self, game: LiveGameState) -> LiveGameState:
        """
        Calculate momentum from recent play-by-play events

        Args:
            game: Current game state

        Returns:
            Updated game state with momentum
        """
        events = self.fetch_play_by_play(game.game_id)

        if not events:
            return game

        # Get last 15 events for momentum calculation
        recent = events[-15:] if len(events) > 15 else events

        home_points = 0
        away_points = 0

        for event in recent:
            # Check for scoring plays
            score_home = event.get('scoreHome', '')
            score_away = event.get('scoreAway', '')

            if event.get('teamTricode') == game.home_team:
                points = event.get('pointsTotal', 0)
                if isinstance(points, int) and points > 0:
                    home_points += min(points, 4)  # Cap at 4 (and-one max)
            elif event.get('teamTricode') == game.away_team:
                points = event.get('pointsTotal', 0)
                if isinstance(points, int) and points > 0:
                    away_points += min(points, 4)

        game.home_run = home_points
        game.away_run = away_points
        game.momentum, _ = self.momentum_analyzer.calculate_run_score(
            home_points, away_points
        )
        game.recent_events = recent

        return game

    def generate_live_signal(self, game: LiveGameState) -> Optional[TradingSignal]:
        """
        Generate trading signal for current game state

        Args:
            game: Current game state

        Returns:
            TradingSignal if high conviction setup found
        """
        if game.game_status != 2:  # Only trade live games
            return None

        # Create a Series mimicking our processed game state format
        state_dict = {
            'game_id': game.game_id,
            'period': game.period,
            'time_remaining_period': game.time_remaining,
            'home_score': game.home_score,
            'away_score': game.away_score,
            'score_diff': game.score_diff,
            'home_run': game.home_run,
            'away_run': game.away_run,
            'game_progress': game.game_progress,
            'momentum': game.momentum
        }

        state = pd.Series(state_dict)
        signal = self.signal_generator.generate_signal(state)

        if signal.signal_type != SignalType.NO_TRADE:
            signal.game_id = game.game_id
            self.signal_history.append(signal)
            game.current_signal = signal
            self._notify_signal(signal, game)
            return signal

        return None

    def scan_all_games(self) -> List[Tuple[LiveGameState, Optional[TradingSignal]]]:
        """
        Scan all live games for trading opportunities

        Returns:
            List of (game_state, signal) tuples
        """
        results = []
        games = self.fetch_live_games()

        for game_data in games:
            state = self.update_game_state(game_data)

            # Only process live games
            if state.game_status == 2:
                state = self.calculate_live_momentum(state)
                signal = self.generate_live_signal(state)
                results.append((state, signal))

        return results

    def format_game_status(self, game: LiveGameState) -> str:
        """Format game status for display"""
        momentum_indicator = ""
        if game.momentum > 0.5:
            momentum_indicator = " 🔥 HOME HOT"
        elif game.momentum < -0.5:
            momentum_indicator = " 🔥 AWAY HOT"

        signal_str = ""
        if game.current_signal and game.current_signal.signal_type != SignalType.NO_TRADE:
            sig = game.current_signal
            signal_str = f"\n   ⚡ SIGNAL: {sig.signal_type.name} ({sig.confidence_score:.1%} confidence)"

        return (
            f"{game.away_team} @ {game.home_team}\n"
            f"   Score: {game.away_score} - {game.home_score}\n"
            f"   Q{game.period} {game.time_remaining}{momentum_indicator}"
            f"{signal_str}"
        )

    def run_monitoring_loop(
        self,
        interval_seconds: int = 30,
        max_iterations: Optional[int] = None
    ):
        """
        Run continuous monitoring loop

        Args:
            interval_seconds: Time between scans
            max_iterations: Max loops (None = infinite)
        """
        iteration = 0

        print("=" * 60)
        print("NBA LIVE TRADING MONITOR")
        print(f"Minimum Confidence: {self.signal_generator.min_confidence:.0%}")
        print(f"Scan Interval: {interval_seconds}s")
        print("=" * 60)

        while max_iterations is None or iteration < max_iterations:
            iteration += 1
            timestamp = datetime.now().strftime("%H:%M:%S")

            print(f"\n[{timestamp}] Scanning games...")

            results = self.scan_all_games()

            if not results:
                print("   No live games currently")
            else:
                for game, signal in results:
                    print(f"\n{self.format_game_status(game)}")

                    if signal:
                        print(f"\n{'='*40}")
                        print(f"🚨 HIGH CONVICTION SIGNAL DETECTED!")
                        print(f"{'='*40}")
                        print(f"Game: {game.away_team} @ {game.home_team}")
                        print(f"Signal: {signal.signal_type.name}")
                        print(f"Conviction: {signal.conviction.name}")
                        print(f"Confidence: {signal.confidence_score:.2%}")
                        print(f"Reasons:")
                        for reason in signal.reasons:
                            print(f"   - {reason}")
                        print("=" * 40)

            time.sleep(interval_seconds)


class LiveTradingDesk:
    """
    Full trading desk implementation

    Features:
    - Position tracking
    - Risk management
    - Trade execution logging
    - Performance tracking
    """

    def __init__(self, bankroll: float = 1000.0, min_confidence: float = 0.90):
        self.monitor = LiveGameMonitor(min_confidence=min_confidence)
        self.bankroll = bankroll
        self.initial_bankroll = bankroll
        self.positions: Dict[str, Dict] = {}
        self.closed_trades: List[Dict] = []

        # Wire up signal callback
        self.monitor.add_signal_callback(self.on_signal)

    def on_signal(self, signal: TradingSignal, game: LiveGameState):
        """Handle new trading signal"""
        if signal.signal_type == SignalType.NO_TRADE:
            return

        # Check if we already have a position in this game
        if game.game_id in self.positions:
            print(f"Already have position in {game.game_id}")
            return

        # Calculate position size
        size = self.calculate_position_size(signal)
        stake = self.bankroll * size

        if stake < 1:  # Minimum stake
            print(f"Position size too small: ${stake:.2f}")
            return

        # Open position
        self.open_position(signal, game, stake)

    def calculate_position_size(self, signal: TradingSignal) -> float:
        """Calculate position size based on Kelly-inspired approach"""
        if signal.conviction == ConvictionLevel.EXTREME:
            return 0.15  # 15% of bankroll
        elif signal.conviction == ConvictionLevel.HIGH:
            return 0.10  # 10% of bankroll
        else:
            return 0.05  # 5% of bankroll

    def open_position(
        self,
        signal: TradingSignal,
        game: LiveGameState,
        stake: float
    ):
        """Open a new trading position"""
        position = {
            'game_id': game.game_id,
            'signal': signal.signal_type.name,
            'conviction': signal.conviction.name,
            'confidence': signal.confidence_score,
            'stake': stake,
            'entry_score_diff': game.score_diff,
            'entry_period': game.period,
            'entry_time': game.time_remaining,
            'home_team': game.home_team,
            'away_team': game.away_team,
            'reasons': signal.reasons,
            'opened_at': datetime.now().isoformat()
        }

        self.positions[game.game_id] = position
        self.bankroll -= stake

        print(f"\n💰 POSITION OPENED")
        print(f"   Game: {game.away_team} @ {game.home_team}")
        print(f"   Direction: {signal.signal_type.name}")
        print(f"   Stake: ${stake:.2f}")
        print(f"   Confidence: {signal.confidence_score:.1%}")

    def close_position(self, game_id: str, won: bool, final_score_diff: int):
        """Close an existing position"""
        if game_id not in self.positions:
            return

        position = self.positions[game_id]
        stake = position['stake']

        # Calculate profit (assuming even money)
        profit = stake if won else -stake
        self.bankroll += stake + profit

        position['won'] = won
        position['profit'] = profit
        position['final_score_diff'] = final_score_diff
        position['closed_at'] = datetime.now().isoformat()

        self.closed_trades.append(position)
        del self.positions[game_id]

        status = "✅ WON" if won else "❌ LOST"
        print(f"\n{status} POSITION CLOSED")
        print(f"   Game: {position['away_team']} @ {position['home_team']}")
        print(f"   Profit: ${profit:+.2f}")
        print(f"   Bankroll: ${self.bankroll:.2f}")

    def get_performance_summary(self) -> Dict:
        """Get current performance metrics"""
        if not self.closed_trades:
            return {
                'total_trades': 0,
                'wins': 0,
                'accuracy': 0,
                'total_profit': 0,
                'bankroll': self.bankroll,
                'roi': 0
            }

        wins = sum(1 for t in self.closed_trades if t.get('won'))
        total_profit = sum(t.get('profit', 0) for t in self.closed_trades)

        return {
            'total_trades': len(self.closed_trades),
            'wins': wins,
            'losses': len(self.closed_trades) - wins,
            'accuracy': wins / len(self.closed_trades),
            'total_profit': total_profit,
            'bankroll': self.bankroll,
            'roi': (self.bankroll - self.initial_bankroll) / self.initial_bankroll
        }

    def print_status(self):
        """Print current trading desk status"""
        perf = self.get_performance_summary()

        print("\n" + "=" * 50)
        print("TRADING DESK STATUS")
        print("=" * 50)
        print(f"Bankroll: ${self.bankroll:.2f}")
        print(f"Active Positions: {len(self.positions)}")
        print(f"Closed Trades: {perf['total_trades']}")
        if perf['total_trades'] > 0:
            print(f"Accuracy: {perf['accuracy']:.1%}")
            print(f"Total Profit: ${perf['total_profit']:+.2f}")
            print(f"ROI: {perf['roi']:+.1%}")
        print("=" * 50)
