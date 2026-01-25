"""
NBA Trading Backtesting Engine

Validates trading strategy on historical data
Goal: Achieve 90%+ accuracy on high-conviction trades
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass, field
from collections import defaultdict
import json

from .signals import (
    TradingSignal, SignalType, ConvictionLevel,
    HighConvictionSignalGenerator, TradingStrategy
)


@dataclass
class TradeResult:
    """Result of a single trade"""
    game_id: str
    signal_type: SignalType
    conviction: ConvictionLevel
    confidence: float
    entry_time: int
    entry_score_diff: int
    final_score_diff: int
    won: bool
    profit: float
    reasons: List[str]


@dataclass
class BacktestResult:
    """Complete backtest results"""
    total_games: int
    games_with_signals: int
    total_signals: int
    total_trades: int

    # Accuracy metrics
    wins: int
    losses: int
    accuracy: float

    # By conviction level
    accuracy_by_conviction: Dict[str, float]
    trades_by_conviction: Dict[str, int]

    # By signal type
    accuracy_by_signal: Dict[str, float]
    trades_by_signal: Dict[str, int]

    # Financial metrics
    total_profit: float
    avg_profit_per_trade: float
    max_drawdown: float
    sharpe_ratio: float

    # Trade list
    trades: List[TradeResult] = field(default_factory=list)

    # Detailed breakdown
    monthly_accuracy: Dict[str, float] = field(default_factory=dict)


class BacktestEngine:
    """
    Backtesting engine for NBA trading strategies

    Validates strategy performance on historical data
    """

    def __init__(self, min_confidence: float = 0.90):
        self.signal_generator = HighConvictionSignalGenerator()
        self.signal_generator.min_confidence = min_confidence
        self.strategy = TradingStrategy()

    def determine_game_winner(self, game_states: pd.DataFrame) -> Dict:
        """Determine the final winner of a game"""
        if game_states.empty:
            return {'home_won': None, 'final_diff': 0}

        final_state = game_states.iloc[-1]
        final_diff = final_state.get('score_diff', 0)

        return {
            'home_won': final_diff > 0 if final_diff != 0 else None,
            'final_diff': final_diff,
            'home_score': final_state.get('home_score', 0),
            'away_score': final_state.get('away_score', 0)
        }

    def evaluate_signal(
        self,
        signal: TradingSignal,
        game_outcome: Dict
    ) -> TradeResult:
        """
        Evaluate if a signal was correct

        Args:
            signal: The trading signal
            game_outcome: Final game result

        Returns:
            TradeResult with win/loss determination
        """
        won = False
        profit = 0.0

        if signal.signal_type == SignalType.BACK_HOME:
            won = game_outcome['home_won'] == True
        elif signal.signal_type == SignalType.BACK_AWAY:
            won = game_outcome['home_won'] == False
        else:
            # Other signal types need different evaluation
            won = None

        if won is not None:
            # Simple profit calculation (even money bets)
            profit = 1.0 if won else -1.0

        state = signal.game_state or {}

        return TradeResult(
            game_id=signal.game_id,
            signal_type=signal.signal_type,
            conviction=signal.conviction,
            confidence=signal.confidence_score,
            entry_time=signal.timestamp,
            entry_score_diff=state.get('score_diff', 0),
            final_score_diff=game_outcome['final_diff'],
            won=won if won is not None else False,
            profit=profit,
            reasons=signal.reasons
        )

    def backtest_game(self, game_states: pd.DataFrame) -> List[TradeResult]:
        """
        Backtest strategy on a single game

        Args:
            game_states: DataFrame with processed game states

        Returns:
            List of trade results from this game
        """
        if game_states.empty:
            return []

        # Get signals for this game
        signals = self.signal_generator.scan_game_for_signals(game_states)

        if not signals:
            return []

        # Get game outcome
        outcome = self.determine_game_winner(game_states)

        if outcome['home_won'] is None:
            return []  # Tie or invalid game

        # Evaluate each signal
        results = []
        for signal in signals:
            if signal.signal_type in [SignalType.BACK_HOME, SignalType.BACK_AWAY]:
                # Only evaluate directional bets
                if signal.confidence_score >= self.signal_generator.min_confidence:
                    result = self.evaluate_signal(signal, outcome)
                    results.append(result)

        return results

    def run_backtest(
        self,
        all_game_states: pd.DataFrame,
        verbose: bool = True
    ) -> BacktestResult:
        """
        Run backtest on all games

        Args:
            all_game_states: DataFrame with all processed game states
            verbose: Print progress

        Returns:
            BacktestResult with all metrics
        """
        all_trades = []
        games_processed = 0
        games_with_signals = 0

        game_ids = all_game_states['game_id'].unique()
        total_games = len(game_ids)

        if verbose:
            print(f"Running backtest on {total_games} games...")

        for game_id in game_ids:
            game_states = all_game_states[all_game_states['game_id'] == game_id]

            results = self.backtest_game(game_states)

            if results:
                games_with_signals += 1
                all_trades.extend(results)

            games_processed += 1

            if verbose and games_processed % 500 == 0:
                print(f"Processed {games_processed}/{total_games} games, "
                      f"found {len(all_trades)} trades")

        # Calculate metrics
        return self._calculate_metrics(all_trades, total_games, games_with_signals)

    def _calculate_metrics(
        self,
        trades: List[TradeResult],
        total_games: int,
        games_with_signals: int
    ) -> BacktestResult:
        """Calculate comprehensive backtest metrics"""

        if not trades:
            return BacktestResult(
                total_games=total_games,
                games_with_signals=0,
                total_signals=0,
                total_trades=0,
                wins=0,
                losses=0,
                accuracy=0.0,
                accuracy_by_conviction={},
                trades_by_conviction={},
                accuracy_by_signal={},
                trades_by_signal={},
                total_profit=0.0,
                avg_profit_per_trade=0.0,
                max_drawdown=0.0,
                sharpe_ratio=0.0,
                trades=[]
            )

        # Basic counts
        wins = sum(1 for t in trades if t.won)
        losses = len(trades) - wins
        accuracy = wins / len(trades) if trades else 0

        # By conviction level
        conviction_stats = defaultdict(lambda: {'wins': 0, 'total': 0})
        for trade in trades:
            key = trade.conviction.name
            conviction_stats[key]['total'] += 1
            if trade.won:
                conviction_stats[key]['wins'] += 1

        accuracy_by_conviction = {
            k: v['wins'] / v['total'] if v['total'] > 0 else 0
            for k, v in conviction_stats.items()
        }
        trades_by_conviction = {k: v['total'] for k, v in conviction_stats.items()}

        # By signal type
        signal_stats = defaultdict(lambda: {'wins': 0, 'total': 0})
        for trade in trades:
            key = trade.signal_type.name
            signal_stats[key]['total'] += 1
            if trade.won:
                signal_stats[key]['wins'] += 1

        accuracy_by_signal = {
            k: v['wins'] / v['total'] if v['total'] > 0 else 0
            for k, v in signal_stats.items()
        }
        trades_by_signal = {k: v['total'] for k, v in signal_stats.items()}

        # Financial metrics
        total_profit = sum(t.profit for t in trades)
        avg_profit = total_profit / len(trades) if trades else 0

        # Max drawdown calculation
        cumulative = 0
        peak = 0
        max_drawdown = 0
        for trade in trades:
            cumulative += trade.profit
            if cumulative > peak:
                peak = cumulative
            drawdown = peak - cumulative
            if drawdown > max_drawdown:
                max_drawdown = drawdown

        # Sharpe ratio (simplified)
        returns = [t.profit for t in trades]
        if len(returns) > 1:
            sharpe = np.mean(returns) / np.std(returns) if np.std(returns) > 0 else 0
        else:
            sharpe = 0

        return BacktestResult(
            total_games=total_games,
            games_with_signals=games_with_signals,
            total_signals=len(trades),
            total_trades=len(trades),
            wins=wins,
            losses=losses,
            accuracy=accuracy,
            accuracy_by_conviction=accuracy_by_conviction,
            trades_by_conviction=trades_by_conviction,
            accuracy_by_signal=accuracy_by_signal,
            trades_by_signal=trades_by_signal,
            total_profit=total_profit,
            avg_profit_per_trade=avg_profit,
            max_drawdown=max_drawdown,
            sharpe_ratio=sharpe,
            trades=trades
        )

    def print_results(self, result: BacktestResult):
        """Print formatted backtest results"""
        print("\n" + "=" * 60)
        print("BACKTEST RESULTS")
        print("=" * 60)

        print(f"\n📊 OVERVIEW:")
        print(f"   Total Games Analyzed: {result.total_games}")
        print(f"   Games with Signals: {result.games_with_signals}")
        print(f"   Total Trades Taken: {result.total_trades}")

        print(f"\n🎯 ACCURACY:")
        print(f"   Overall Accuracy: {result.accuracy*100:.2f}%")
        print(f"   Wins: {result.wins} | Losses: {result.losses}")

        print(f"\n📈 BY CONVICTION LEVEL:")
        for conv, acc in sorted(result.accuracy_by_conviction.items()):
            count = result.trades_by_conviction.get(conv, 0)
            print(f"   {conv}: {acc*100:.2f}% ({count} trades)")

        print(f"\n📊 BY SIGNAL TYPE:")
        for sig, acc in sorted(result.accuracy_by_signal.items()):
            count = result.trades_by_signal.get(sig, 0)
            print(f"   {sig}: {acc*100:.2f}% ({count} trades)")

        print(f"\n💰 FINANCIAL METRICS:")
        print(f"   Total Profit (units): {result.total_profit:.2f}")
        print(f"   Avg Profit/Trade: {result.avg_profit_per_trade:.4f}")
        print(f"   Max Drawdown: {result.max_drawdown:.2f}")
        print(f"   Sharpe Ratio: {result.sharpe_ratio:.2f}")

        print("\n" + "=" * 60)

        # Show some example winning and losing trades
        if result.trades:
            print("\n📝 SAMPLE TRADES:")

            winning = [t for t in result.trades if t.won][:3]
            losing = [t for t in result.trades if not t.won][:3]

            if winning:
                print("\n   WINNING TRADES:")
                for t in winning:
                    print(f"   - Game {t.game_id}: {t.signal_type.name}")
                    print(f"     Entry diff: {t.entry_score_diff}, Final: {t.final_score_diff}")
                    print(f"     Confidence: {t.confidence:.2%}")
                    print(f"     Reasons: {', '.join(t.reasons[:2])}")

            if losing:
                print("\n   LOSING TRADES (for analysis):")
                for t in losing:
                    print(f"   - Game {t.game_id}: {t.signal_type.name}")
                    print(f"     Entry diff: {t.entry_score_diff}, Final: {t.final_score_diff}")
                    print(f"     Confidence: {t.confidence:.2%}")
                    print(f"     Reasons: {', '.join(t.reasons[:2])}")


class StrategyOptimizer:
    """
    Optimize strategy parameters to achieve 90%+ accuracy

    Uses historical data to find optimal thresholds
    """

    def __init__(self):
        pass

    def grid_search(
        self,
        game_states: pd.DataFrame,
        confidence_thresholds: List[float] = None,
        verbose: bool = True
    ) -> Dict:
        """
        Search for optimal confidence threshold

        Args:
            game_states: Processed game states
            confidence_thresholds: List of thresholds to try

        Returns:
            Dict with optimal parameters and results
        """
        if confidence_thresholds is None:
            confidence_thresholds = [0.85, 0.88, 0.90, 0.92, 0.94, 0.96, 0.98]

        results = []

        for threshold in confidence_thresholds:
            if verbose:
                print(f"\nTesting threshold: {threshold}")

            engine = BacktestEngine(min_confidence=threshold)
            result = engine.run_backtest(game_states, verbose=False)

            results.append({
                'threshold': threshold,
                'accuracy': result.accuracy,
                'total_trades': result.total_trades,
                'profit': result.total_profit,
                'sharpe': result.sharpe_ratio
            })

            if verbose:
                print(f"  Accuracy: {result.accuracy*100:.2f}%")
                print(f"  Trades: {result.total_trades}")

        # Find optimal - balance accuracy and volume
        best = None
        for r in results:
            if r['accuracy'] >= 0.90 and r['total_trades'] >= 10:
                if best is None or r['total_trades'] > best['total_trades']:
                    best = r

        if best is None:
            # Fall back to highest accuracy
            best = max(results, key=lambda x: x['accuracy'])

        return {
            'optimal_threshold': best['threshold'],
            'optimal_accuracy': best['accuracy'],
            'all_results': results
        }

    def analyze_losing_trades(
        self,
        result: BacktestResult
    ) -> Dict:
        """
        Analyze losing trades to find patterns for improvement

        Returns:
            Analysis of why trades lost
        """
        losses = [t for t in result.trades if not t.won]

        if not losses:
            return {'message': 'No losing trades to analyze'}

        analysis = {
            'total_losses': len(losses),
            'by_conviction': defaultdict(int),
            'by_confidence_band': defaultdict(int),
            'comeback_losses': 0,
            'late_game_losses': 0,
            'entry_diffs': [],
            'final_diffs': []
        }

        for loss in losses:
            analysis['by_conviction'][loss.conviction.name] += 1

            # Confidence band
            if loss.confidence >= 0.98:
                analysis['by_confidence_band']['98-100%'] += 1
            elif loss.confidence >= 0.95:
                analysis['by_confidence_band']['95-98%'] += 1
            elif loss.confidence >= 0.92:
                analysis['by_confidence_band']['92-95%'] += 1
            else:
                analysis['by_confidence_band']['<92%'] += 1

            # Did they come from behind?
            entry = loss.entry_score_diff
            final = loss.final_score_diff
            if (entry > 0 and final < 0) or (entry < 0 and final > 0):
                analysis['comeback_losses'] += 1

            analysis['entry_diffs'].append(entry)
            analysis['final_diffs'].append(final)

        analysis['avg_entry_diff'] = np.mean(analysis['entry_diffs'])
        analysis['avg_final_diff'] = np.mean(analysis['final_diffs'])

        return analysis
