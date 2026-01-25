#!/usr/bin/env python3
"""
NBA Trading Model - Main Entry Point

A professional-grade trading system for NBA games that operates like a stock trader:
- Only trades on high-conviction setups (90%+ historical accuracy)
- Uses momentum, mean reversion, and statistical patterns
- Backtested extensively on historical data
- Real-time monitoring and signal generation

Usage:
    python main.py load_data          # Load historical play-by-play data
    python main.py backtest           # Run backtest on historical data
    python main.py optimize           # Find optimal parameters for 90%+ accuracy
    python main.py train_ml           # Train ML models
    python main.py live               # Start live monitoring
    python main.py demo               # Run demo with sample data
"""

import argparse
import sys
import os

# Add src to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.data.loader import NBADataLoader, PlayByPlayProcessor
from src.trading.signals import (
    HighConvictionSignalGenerator,
    TradingStrategy,
    TradingSignal,
    SignalType,
    ConvictionLevel
)
from src.trading.backtest import BacktestEngine, StrategyOptimizer
from src.trading.live import LiveGameMonitor, LiveTradingDesk


def load_data(args):
    """Load extensive historical NBA data"""
    print("=" * 60)
    print("NBA DATA LOADER")
    print("=" * 60)

    loader = NBADataLoader(data_dir=args.data_dir)

    seasons = args.seasons.split(',') if args.seasons else None
    max_games = args.max_games

    print(f"\nLoading data for seasons: {seasons or 'last 5 seasons'}")
    print(f"Max games per season: {max_games or 'all'}")

    data = loader.load_extensive_historical_data(
        seasons=seasons,
        max_games_per_season=max_games
    )

    print(f"\n✅ Data loaded successfully!")
    print(f"   Games: {len(data['games'])}")
    print(f"   Play-by-play events: {len(data['playbyplay'])}")

    # Process into game states
    print("\nProcessing play-by-play into trading features...")
    processor = PlayByPlayProcessor()
    game_states = processor.process_all_games(data['playbyplay'])

    if not game_states.empty:
        game_states.to_parquet(f"{args.data_dir}/game_states.parquet")
        print(f"✅ Processed {len(game_states)} game states")
        print(f"   Saved to {args.data_dir}/game_states.parquet")


def backtest(args):
    """Run backtest on historical data"""
    print("=" * 60)
    print("NBA TRADING BACKTEST")
    print("=" * 60)

    import pandas as pd

    # Load processed data
    states_path = f"{args.data_dir}/game_states.parquet"
    if not os.path.exists(states_path):
        print(f"❌ No processed data found at {states_path}")
        print("   Run 'python main.py load_data' first")
        return

    print(f"\nLoading game states from {states_path}...")
    game_states = pd.read_parquet(states_path)
    print(f"Loaded {len(game_states)} game states from {game_states['game_id'].nunique()} games")

    # Run backtest
    engine = BacktestEngine(min_confidence=args.min_confidence)
    result = engine.run_backtest(game_states, verbose=True)

    # Print results
    engine.print_results(result)

    # Save results
    if args.output:
        import json
        output_data = {
            'accuracy': result.accuracy,
            'total_trades': result.total_trades,
            'wins': result.wins,
            'losses': result.losses,
            'accuracy_by_conviction': result.accuracy_by_conviction,
            'total_profit': result.total_profit
        }
        with open(args.output, 'w') as f:
            json.dump(output_data, f, indent=2)
        print(f"\n✅ Results saved to {args.output}")


def optimize(args):
    """Optimize strategy parameters to achieve 90%+ accuracy"""
    print("=" * 60)
    print("STRATEGY OPTIMIZATION")
    print("=" * 60)

    import pandas as pd

    # Load processed data
    states_path = f"{args.data_dir}/game_states.parquet"
    if not os.path.exists(states_path):
        print(f"❌ No processed data found at {states_path}")
        print("   Run 'python main.py load_data' first")
        return

    print(f"\nLoading game states...")
    game_states = pd.read_parquet(states_path)

    optimizer = StrategyOptimizer()

    thresholds = [float(x) for x in args.thresholds.split(',')]

    print(f"\nSearching for optimal threshold...")
    print(f"Testing: {thresholds}")

    results = optimizer.grid_search(game_states, thresholds, verbose=True)

    print(f"\n{'='*50}")
    print("OPTIMIZATION RESULTS")
    print("=" * 50)
    print(f"Optimal Threshold: {results['optimal_threshold']}")
    print(f"Accuracy at Optimal: {results['optimal_accuracy']*100:.2f}%")

    print("\nAll Results:")
    for r in results['all_results']:
        status = "✅" if r['accuracy'] >= 0.90 else "❌"
        print(f"   {status} Threshold {r['threshold']}: {r['accuracy']*100:.2f}% "
              f"({r['total_trades']} trades)")


def train_ml(args):
    """Train ML models on historical data"""
    print("=" * 60)
    print("ML MODEL TRAINING")
    print("=" * 60)

    import pandas as pd
    from src.models.ml_signals import WinProbabilityModel, HighConvictionClassifier

    # Load processed data
    states_path = f"{args.data_dir}/game_states.parquet"
    if not os.path.exists(states_path):
        print(f"❌ No processed data found at {states_path}")
        print("   Run 'python main.py load_data' first")
        return

    print(f"\nLoading game states...")
    game_states = pd.read_parquet(states_path)

    # Train win probability model
    print("\n" + "-" * 40)
    print("Training Win Probability Model")
    print("-" * 40)
    win_model = WinProbabilityModel(model_path=args.data_dir)
    metrics = win_model.train(game_states)
    win_model.save()

    # Train high conviction classifier
    print("\n" + "-" * 40)
    print("Training High Conviction Classifier")
    print("-" * 40)
    hc_model = HighConvictionClassifier()
    hc_metrics = hc_model.train(game_states)

    print("\n✅ ML Models trained successfully!")


def live_monitor(args):
    """Start live game monitoring"""
    print("=" * 60)
    print("LIVE TRADING MONITOR")
    print("=" * 60)

    if args.trading_desk:
        desk = LiveTradingDesk(
            bankroll=args.bankroll,
            min_confidence=args.min_confidence
        )
        print(f"Starting trading desk with ${args.bankroll} bankroll")
        desk.monitor.run_monitoring_loop(
            interval_seconds=args.interval,
            max_iterations=args.max_scans
        )
    else:
        monitor = LiveGameMonitor(min_confidence=args.min_confidence)
        monitor.run_monitoring_loop(
            interval_seconds=args.interval,
            max_iterations=args.max_scans
        )


def demo(args):
    """Run demo with simulated data to show how the system works"""
    print("=" * 60)
    print("NBA TRADING MODEL DEMO")
    print("=" * 60)

    import pandas as pd
    import numpy as np

    print("\n📊 Demonstrating trading signal generation...")

    # Create simulated game states
    generator = HighConvictionSignalGenerator()

    scenarios = [
        {
            'name': 'Blowout Q4',
            'state': pd.Series({
                'game_id': 'DEMO001',
                'period': 4,
                'time_remaining_period': '5:30',
                'home_score': 112,
                'away_score': 88,
                'score_diff': 24,
                'home_run': 8,
                'away_run': 2,
                'game_progress': 0.90
            })
        },
        {
            'name': 'Close Game Q4',
            'state': pd.Series({
                'game_id': 'DEMO002',
                'period': 4,
                'time_remaining_period': '2:00',
                'home_score': 105,
                'away_score': 102,
                'score_diff': 3,
                'home_run': 6,
                'away_run': 2,
                'game_progress': 0.95
            })
        },
        {
            'name': 'Early Game Lead',
            'state': pd.Series({
                'game_id': 'DEMO003',
                'period': 2,
                'time_remaining_period': '8:00',
                'home_score': 55,
                'away_score': 42,
                'score_diff': 13,
                'home_run': 10,
                'away_run': 4,
                'game_progress': 0.35
            })
        },
        {
            'name': 'Garbage Time',
            'state': pd.Series({
                'game_id': 'DEMO004',
                'period': 4,
                'time_remaining_period': '1:30',
                'home_score': 118,
                'away_score': 95,
                'score_diff': 23,
                'home_run': 4,
                'away_run': 3,
                'game_progress': 0.97
            })
        },
        {
            'name': 'Q3 Large Lead',
            'state': pd.Series({
                'game_id': 'DEMO005',
                'period': 3,
                'time_remaining_period': '6:00',
                'home_score': 78,
                'away_score': 52,
                'score_diff': 26,
                'home_run': 12,
                'away_run': 2,
                'game_progress': 0.62
            })
        }
    ]

    print("\n" + "-" * 60)
    for scenario in scenarios:
        signal = generator.generate_signal(scenario['state'])

        print(f"\n🏀 Scenario: {scenario['name']}")
        print(f"   Score: {int(scenario['state']['away_score'])} - {int(scenario['state']['home_score'])}")
        print(f"   Q{scenario['state']['period']} | {scenario['state']['time_remaining_period']}")

        if signal.signal_type != SignalType.NO_TRADE:
            print(f"\n   ⚡ SIGNAL: {signal.signal_type.name}")
            print(f"   📈 Conviction: {signal.conviction.name}")
            print(f"   🎯 Confidence: {signal.confidence_score:.1%}")
            print(f"   💡 Reasons:")
            for reason in signal.reasons:
                print(f"      - {reason}")
        else:
            print(f"\n   ❌ NO TRADE - Confidence too low")
            print(f"      Reasons: {signal.reasons}")

    print("\n" + "-" * 60)
    print("\n✅ Demo complete!")
    print("\nKey Trading Principles:")
    print("  1. Only trade when confidence > 90%")
    print("  2. Late game + large lead = highest conviction")
    print("  3. Garbage time = nearly guaranteed outcomes")
    print("  4. Early game leads = too much uncertainty")
    print("  5. Wait for clear setups, avoid marginal situations")


def main():
    parser = argparse.ArgumentParser(
        description='NBA Trading Model - Trade games like stocks with 90%+ accuracy'
    )
    subparsers = parser.add_subparsers(dest='command', help='Commands')

    # Load data command
    load_parser = subparsers.add_parser('load_data', help='Load historical NBA data')
    load_parser.add_argument('--data-dir', default='data', help='Data directory')
    load_parser.add_argument('--seasons', help='Comma-separated seasons (e.g., 2022-23,2023-24)')
    load_parser.add_argument('--max-games', type=int, help='Max games per season')

    # Backtest command
    backtest_parser = subparsers.add_parser('backtest', help='Run backtest')
    backtest_parser.add_argument('--data-dir', default='data', help='Data directory')
    backtest_parser.add_argument('--min-confidence', type=float, default=0.90,
                                  help='Minimum confidence threshold')
    backtest_parser.add_argument('--output', help='Output file for results')

    # Optimize command
    optimize_parser = subparsers.add_parser('optimize', help='Optimize parameters')
    optimize_parser.add_argument('--data-dir', default='data', help='Data directory')
    optimize_parser.add_argument('--thresholds', default='0.85,0.88,0.90,0.92,0.94,0.96,0.98',
                                  help='Comma-separated confidence thresholds to test')

    # Train ML command
    train_parser = subparsers.add_parser('train_ml', help='Train ML models')
    train_parser.add_argument('--data-dir', default='data', help='Data directory')

    # Live monitoring command
    live_parser = subparsers.add_parser('live', help='Start live monitoring')
    live_parser.add_argument('--min-confidence', type=float, default=0.90,
                              help='Minimum confidence threshold')
    live_parser.add_argument('--interval', type=int, default=30,
                              help='Scan interval in seconds')
    live_parser.add_argument('--max-scans', type=int, help='Max number of scans')
    live_parser.add_argument('--trading-desk', action='store_true',
                              help='Enable full trading desk mode')
    live_parser.add_argument('--bankroll', type=float, default=1000,
                              help='Starting bankroll for trading desk')

    # Demo command
    demo_parser = subparsers.add_parser('demo', help='Run demo')

    args = parser.parse_args()

    if args.command == 'load_data':
        load_data(args)
    elif args.command == 'backtest':
        backtest(args)
    elif args.command == 'optimize':
        optimize(args)
    elif args.command == 'train_ml':
        train_ml(args)
    elif args.command == 'live':
        live_monitor(args)
    elif args.command == 'demo':
        demo(args)
    else:
        parser.print_help()


if __name__ == '__main__':
    main()
