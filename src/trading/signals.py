"""
NBA Trading Signal Generator

High-conviction trading signals based on professional trading principles:
1. Only trade when multiple indicators align
2. Wait for clear setups, avoid marginal situations
3. Trade the extremes where outcomes are more predictable
4. Account for momentum physics and mean reversion
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from enum import Enum


class SignalType(Enum):
    """Types of trading signals"""
    NO_TRADE = 0
    BACK_HOME = 1       # Bet on home team
    BACK_AWAY = 2       # Bet on away team
    BACK_OVER = 3       # Bet on high scoring
    BACK_UNDER = 4      # Bet on low scoring
    CLOSE_POSITION = 5  # Exit current position


class ConvictionLevel(Enum):
    """Conviction levels for trades"""
    NONE = 0
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    EXTREME = 4


@dataclass
class TradingSignal:
    """A trading signal with metadata"""
    signal_type: SignalType
    conviction: ConvictionLevel
    confidence_score: float  # 0.0 to 1.0
    reasons: List[str]
    entry_price: Optional[float] = None
    target_price: Optional[float] = None
    stop_loss: Optional[float] = None
    game_id: str = ""
    timestamp: int = 0
    game_state: Dict = None


class MomentumAnalyzer:
    """
    Analyzes momentum patterns in NBA games

    Key insights from professional trading:
    - Momentum is real but temporary
    - Large runs (10-0, 15-0) are unsustainable
    - Timeouts usually slow/stop runs
    - Teams respond differently to deficits
    """

    def __init__(self):
        # Thresholds calibrated from historical analysis
        self.extreme_run_threshold = 12  # Points in run considered extreme
        self.large_run_threshold = 8
        self.momentum_window = 15  # Events to consider for momentum

    def calculate_run_score(self, home_run: float, away_run: float) -> Tuple[float, str]:
        """
        Calculate a run score indicating who has momentum

        Returns:
            (score, description) where score > 0 means home momentum
        """
        run_diff = home_run - away_run

        if abs(run_diff) < 4:
            return 0.0, "neutral"
        elif run_diff >= self.extreme_run_threshold:
            return 1.0, "extreme_home_run"
        elif run_diff >= self.large_run_threshold:
            return 0.7, "large_home_run"
        elif run_diff <= -self.extreme_run_threshold:
            return -1.0, "extreme_away_run"
        elif run_diff <= -self.large_run_threshold:
            return -0.7, "large_away_run"
        else:
            return run_diff / self.large_run_threshold * 0.5, "moderate_momentum"

    def detect_momentum_exhaustion(
        self,
        run_history: List[float],
        current_run: float
    ) -> float:
        """
        Detect when a run is likely to end (mean reversion signal)

        Returns: 0.0 to 1.0, higher means more likely to reverse
        """
        if len(run_history) < 5:
            return 0.0

        # Check if run has been sustained for too long
        sustained_count = sum(1 for r in run_history[-10:] if r >= self.large_run_threshold)

        # Extreme runs rarely continue beyond 15 points
        if abs(current_run) >= 15:
            return 0.9
        elif abs(current_run) >= 12:
            return 0.7
        elif abs(current_run) >= 10 and sustained_count >= 5:
            return 0.6
        elif abs(current_run) >= 8 and sustained_count >= 3:
            return 0.4

        return 0.2

    def analyze_timeout_impact(
        self,
        events: pd.DataFrame,
        current_idx: int
    ) -> Dict[str, float]:
        """
        Analyze potential timeout impact on momentum

        Timeouts during runs typically:
        - Reduce the running team's momentum by ~40%
        - Give trailing team a scoring boost of 2-3 points avg
        """
        if current_idx < 1:
            return {"timeout_called": False, "momentum_impact": 0.0}

        # Check if timeout was just called
        recent_events = events.iloc[max(0, current_idx-3):current_idx]
        timeout_called = any(recent_events['event_type'] == 9)  # 9 = timeout

        if timeout_called:
            return {"timeout_called": True, "momentum_impact": -0.4}

        return {"timeout_called": False, "momentum_impact": 0.0}


class BlowoutDetector:
    """
    Detects blowout situations where outcome is highly predictable

    Trading principle: Trade the extremes where variance is lowest
    """

    def __init__(self):
        # Thresholds based on historical win probability analysis
        self.q4_safe_lead = 15    # 15+ point lead in Q4 = ~98% win rate
        self.q3_safe_lead = 20    # 20+ point lead in Q3 = ~96% win rate
        self.q2_safe_lead = 25    # 25+ point lead in Q2 = ~94% win rate
        self.garbage_time_lead = 25  # Lead that triggers garbage time

    def calculate_blowout_probability(
        self,
        score_diff: int,
        period: int,
        time_remaining_seconds: int
    ) -> float:
        """
        Calculate probability that current leader wins

        Based on historical data analysis
        """
        if score_diff == 0:
            return 0.5

        # Normalize to positive (leader's perspective)
        lead = abs(score_diff)

        # Time remaining in game (approximate)
        if period <= 4:
            minutes_left = (4 - period) * 12 + time_remaining_seconds / 60
        else:
            minutes_left = time_remaining_seconds / 60  # OT

        # Historical win probability model (simplified)
        # Based on: https://fivethirtyeight.com/features/nba-win-probability/

        if period >= 4:  # 4th quarter or OT
            if lead >= 20:
                return 0.998
            elif lead >= 15:
                return 0.98
            elif lead >= 10:
                # Time-dependent
                if minutes_left <= 2:
                    return 0.95
                elif minutes_left <= 5:
                    return 0.90
                else:
                    return 0.85
            elif lead >= 6:
                if minutes_left <= 1:
                    return 0.92
                elif minutes_left <= 2:
                    return 0.85
                elif minutes_left <= 5:
                    return 0.75
                else:
                    return 0.68
            else:
                if minutes_left <= 0.5:
                    return 0.80 + (lead * 0.03)
                else:
                    return 0.55 + (lead * 0.04)

        elif period == 3:
            if lead >= 25:
                return 0.96
            elif lead >= 20:
                return 0.92
            elif lead >= 15:
                return 0.85
            elif lead >= 10:
                return 0.75
            else:
                return 0.55 + (lead * 0.02)

        elif period == 2:
            if lead >= 30:
                return 0.94
            elif lead >= 25:
                return 0.88
            elif lead >= 20:
                return 0.82
            elif lead >= 15:
                return 0.73
            else:
                return 0.55 + (lead * 0.01)

        else:  # 1st quarter
            if lead >= 20:
                return 0.75
            elif lead >= 15:
                return 0.68
            else:
                return 0.52 + (lead * 0.01)

    def is_garbage_time(
        self,
        score_diff: int,
        period: int,
        time_remaining_seconds: int
    ) -> bool:
        """Detect if game is in garbage time (outcome decided)"""
        if period < 4:
            return False

        minutes_left = time_remaining_seconds / 60
        lead = abs(score_diff)

        # Garbage time formula: need lead > 3 * minutes_left + 8
        return lead > (3 * minutes_left + 8)


class ComebackAnalyzer:
    """
    Analyzes comeback situations

    Trading insight: Some comebacks are predictable based on:
    - Size of deficit at specific game stages
    - Team quality differential
    - Historical comeback rates
    """

    def __init__(self):
        # Historical comeback success rates by deficit
        self.comeback_rates = {
            # (period, deficit_range): success_rate
            (4, range(10, 15)): 0.12,
            (4, range(15, 20)): 0.04,
            (4, range(20, 25)): 0.01,
            (4, range(25, 100)): 0.002,
            (3, range(15, 20)): 0.15,
            (3, range(20, 25)): 0.08,
            (3, range(25, 30)): 0.03,
        }

    def calculate_comeback_probability(
        self,
        deficit: int,
        period: int,
        time_remaining_seconds: int
    ) -> float:
        """Calculate probability of trailing team winning"""
        if deficit <= 0:
            return 0.5  # Not trailing

        # Base rates from historical data
        if period >= 4:
            if deficit >= 25:
                return 0.002
            elif deficit >= 20:
                return 0.01
            elif deficit >= 15:
                base = 0.04
            elif deficit >= 10:
                base = 0.12
            elif deficit >= 6:
                base = 0.25
            else:
                base = 0.35
        elif period == 3:
            if deficit >= 25:
                return 0.03
            elif deficit >= 20:
                return 0.08
            elif deficit >= 15:
                return 0.15
            else:
                return 0.30
        else:
            return 0.35  # Early game, still anyone's game

        # Adjust for time remaining in period
        time_factor = min(1.0, time_remaining_seconds / (12 * 60))

        return base * (0.5 + 0.5 * time_factor)


class HighConvictionSignalGenerator:
    """
    Generates high-conviction trading signals

    Core trading principles:
    1. ONLY trade when conviction is HIGH or EXTREME
    2. Require multiple confirming factors
    3. Trade situations with historical accuracy > 90%
    4. Avoid marginal, uncertain situations
    """

    def __init__(self):
        self.momentum_analyzer = MomentumAnalyzer()
        self.blowout_detector = BlowoutDetector()
        self.comeback_analyzer = ComebackAnalyzer()

        # Minimum confidence threshold for any trade
        self.min_confidence = 0.90

        # Track historical accuracy for calibration
        self.signal_history = []

    def parse_time_remaining(self, time_string: str) -> int:
        """Parse time string to seconds"""
        try:
            parts = str(time_string).split(':')
            if len(parts) == 2:
                return int(parts[0]) * 60 + int(parts[1])
        except:
            pass
        return 720  # Default 12 minutes

    def generate_signal(self, game_state: pd.Series) -> TradingSignal:
        """
        Generate a trading signal from current game state

        Args:
            game_state: Series with game state features

        Returns:
            TradingSignal with signal type and conviction
        """
        reasons = []
        confidence_factors = []

        # Extract state
        score_diff = game_state.get('score_diff', 0)
        period = game_state.get('period', 1)
        time_remaining = self.parse_time_remaining(game_state.get('time_remaining_period', '12:00'))
        home_run = game_state.get('home_run', 0)
        away_run = game_state.get('away_run', 0)
        game_progress = game_state.get('game_progress', 0)

        # Calculate various probabilities
        win_prob = self.blowout_detector.calculate_blowout_probability(
            score_diff, period, time_remaining
        )

        is_garbage = self.blowout_detector.is_garbage_time(
            score_diff, period, time_remaining
        )

        run_score, run_type = self.momentum_analyzer.calculate_run_score(
            home_run, away_run
        )

        # ============================================
        # SIGNAL 1: Late Game Blowout (Highest Conviction)
        # ============================================
        if is_garbage and abs(score_diff) >= 20:
            signal_type = SignalType.BACK_HOME if score_diff > 0 else SignalType.BACK_AWAY
            confidence = min(0.99, win_prob)
            reasons.append(f"Garbage time with {abs(score_diff)} point lead")
            reasons.append(f"Historical win rate: {win_prob*100:.1f}%")

            return TradingSignal(
                signal_type=signal_type,
                conviction=ConvictionLevel.EXTREME,
                confidence_score=confidence,
                reasons=reasons,
                game_state=game_state.to_dict()
            )

        # ============================================
        # SIGNAL 2: Late Game Safe Lead (Very High Conviction)
        # ============================================
        if period >= 4 and abs(score_diff) >= 15 and time_remaining <= 300:
            signal_type = SignalType.BACK_HOME if score_diff > 0 else SignalType.BACK_AWAY
            confidence = win_prob
            reasons.append(f"Q4+ with {abs(score_diff)} point lead, {time_remaining//60}:{time_remaining%60:02d} remaining")
            reasons.append(f"Win probability: {win_prob*100:.1f}%")

            if confidence >= self.min_confidence:
                return TradingSignal(
                    signal_type=signal_type,
                    conviction=ConvictionLevel.EXTREME if confidence > 0.95 else ConvictionLevel.HIGH,
                    confidence_score=confidence,
                    reasons=reasons,
                    game_state=game_state.to_dict()
                )

        # ============================================
        # SIGNAL 3: Q4 Close Game with Strong Momentum (High Conviction)
        # ============================================
        if period == 4 and abs(score_diff) <= 6 and time_remaining <= 180:
            # Close late game - check for momentum advantage
            if abs(run_score) >= 0.7:
                # Strong momentum in close late game
                momentum_team = "home" if run_score > 0 else "away"
                leading_team = "home" if score_diff > 0 else "away" if score_diff < 0 else "tied"

                # Best case: momentum aligns with small lead
                if (run_score > 0 and score_diff > 0) or (run_score < 0 and score_diff < 0):
                    signal_type = SignalType.BACK_HOME if score_diff > 0 else SignalType.BACK_AWAY
                    confidence = 0.75 + abs(run_score) * 0.15
                    reasons.append(f"Momentum + lead alignment in crunch time")
                    reasons.append(f"Run: {home_run:.0f}-{away_run:.0f}, Lead: {abs(score_diff)}")

                    # This is a moderate signal, check if it meets threshold
                    if confidence >= self.min_confidence:
                        return TradingSignal(
                            signal_type=signal_type,
                            conviction=ConvictionLevel.HIGH,
                            confidence_score=confidence,
                            reasons=reasons,
                            game_state=game_state.to_dict()
                        )

        # ============================================
        # SIGNAL 4: Extreme Run Mean Reversion (High Conviction)
        # ============================================
        if abs(home_run - away_run) >= 15:
            # 15-0 or worse runs almost always see some regression
            running_team = "home" if home_run > away_run else "away"
            exhaustion = self.momentum_analyzer.detect_momentum_exhaustion(
                [], home_run - away_run
            )

            if exhaustion >= 0.7:
                # Bet on the trailing team to score next / close gap
                # Note: This is about momentum shift, not game winner
                confidence = 0.85 + (exhaustion * 0.1)
                reasons.append(f"Extreme {abs(home_run - away_run):.0f}-0 run likely to regress")
                reasons.append(f"Exhaustion indicator: {exhaustion:.2f}")

                # This is a momentum play, not a winner play
                # Don't trade unless very confident
                if confidence >= self.min_confidence:
                    return TradingSignal(
                        signal_type=SignalType.NO_TRADE,  # Mark for specialized handling
                        conviction=ConvictionLevel.HIGH,
                        confidence_score=confidence,
                        reasons=reasons + ["MOMENTUM_REVERSION_SIGNAL"],
                        game_state=game_state.to_dict()
                    )

        # ============================================
        # SIGNAL 5: 3rd Quarter Large Lead (High Conviction)
        # ============================================
        if period == 3 and abs(score_diff) >= 22:
            win_prob = self.blowout_detector.calculate_blowout_probability(
                score_diff, period, time_remaining
            )

            if win_prob >= self.min_confidence:
                signal_type = SignalType.BACK_HOME if score_diff > 0 else SignalType.BACK_AWAY
                reasons.append(f"Q3 with {abs(score_diff)} point lead")
                reasons.append(f"Historical win rate: {win_prob*100:.1f}%")

                return TradingSignal(
                    signal_type=signal_type,
                    conviction=ConvictionLevel.HIGH,
                    confidence_score=win_prob,
                    reasons=reasons,
                    game_state=game_state.to_dict()
                )

        # ============================================
        # DEFAULT: No Trade (Uncertainty too high)
        # ============================================
        return TradingSignal(
            signal_type=SignalType.NO_TRADE,
            conviction=ConvictionLevel.NONE,
            confidence_score=0.5,
            reasons=["No high-conviction setup detected"],
            game_state=game_state.to_dict()
        )

    def scan_game_for_signals(self, game_states: pd.DataFrame) -> List[TradingSignal]:
        """
        Scan an entire game for trading signals

        Args:
            game_states: DataFrame with processed game states

        Returns:
            List of trading signals found
        """
        signals = []

        for idx, state in game_states.iterrows():
            signal = self.generate_signal(state)
            if signal.signal_type != SignalType.NO_TRADE:
                signal.timestamp = state.get('total_time_elapsed', idx)
                signal.game_id = state.get('game_id', '')
                signals.append(signal)

        return signals


class TradingStrategy:
    """
    Main trading strategy combining all analysis components

    Strategy principles:
    1. Capital preservation: Only risk on high conviction
    2. Position sizing: Larger size on higher conviction
    3. Exit discipline: Clear rules for closing positions
    4. No overtrading: Wait for the best setups
    """

    def __init__(self):
        self.signal_generator = HighConvictionSignalGenerator()
        self.position = None  # Current position
        self.trade_history = []

        # Strategy parameters
        self.max_position_size = 1.0  # Max 100% of bankroll per trade
        self.min_edge = 0.05  # Minimum expected edge to trade

    def calculate_position_size(self, signal: TradingSignal) -> float:
        """
        Calculate position size based on conviction

        Kelly Criterion-inspired but more conservative
        """
        if signal.conviction == ConvictionLevel.EXTREME:
            return 0.25  # 25% of bankroll
        elif signal.conviction == ConvictionLevel.HIGH:
            return 0.15  # 15% of bankroll
        elif signal.conviction == ConvictionLevel.MEDIUM:
            return 0.05  # 5% of bankroll (rarely used)
        else:
            return 0.0  # No trade

    def calculate_expected_value(
        self,
        signal: TradingSignal,
        market_odds: float = 2.0
    ) -> float:
        """
        Calculate expected value of a trade

        Args:
            signal: Trading signal
            market_odds: Decimal odds offered by market (2.0 = even money)

        Returns:
            Expected value as percentage
        """
        win_prob = signal.confidence_score

        # Expected value = (prob_win * payout) - (prob_lose * stake)
        ev = (win_prob * (market_odds - 1)) - ((1 - win_prob) * 1)

        return ev

    def should_trade(self, signal: TradingSignal, market_odds: float = 2.0) -> bool:
        """Determine if we should take this trade"""
        if signal.signal_type == SignalType.NO_TRADE:
            return False

        if signal.confidence_score < self.signal_generator.min_confidence:
            return False

        ev = self.calculate_expected_value(signal, market_odds)
        if ev < self.min_edge:
            return False

        return True

    def execute_trade(
        self,
        signal: TradingSignal,
        market_odds: float = 2.0
    ) -> Dict:
        """
        Execute a trade based on signal

        Returns:
            Trade record
        """
        if not self.should_trade(signal, market_odds):
            return None

        size = self.calculate_position_size(signal)
        ev = self.calculate_expected_value(signal, market_odds)

        trade = {
            'signal': signal,
            'size': size,
            'expected_value': ev,
            'market_odds': market_odds,
            'entry_time': signal.timestamp,
            'game_id': signal.game_id,
            'direction': signal.signal_type.name,
            'confidence': signal.confidence_score,
            'conviction': signal.conviction.name,
            'reasons': signal.reasons,
            'result': None  # Filled in after game ends
        }

        self.trade_history.append(trade)
        self.position = trade

        return trade
