"""
Machine Learning Enhanced Signal Generation

Uses historical data to learn patterns that indicate high-conviction opportunities
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.metrics import accuracy_score, precision_score, classification_report
from sklearn.preprocessing import StandardScaler
import joblib
import os


class WinProbabilityModel:
    """
    Machine learning model to predict win probability

    Features:
    - Score differential
    - Period and time remaining
    - Recent momentum
    - Historical patterns
    """

    def __init__(self, model_path: str = "models"):
        self.model = None
        self.scaler = StandardScaler()
        self.model_path = model_path
        self.feature_names = []
        os.makedirs(model_path, exist_ok=True)

    def create_features(self, game_states: pd.DataFrame) -> pd.DataFrame:
        """
        Create features from game states for ML model

        Args:
            game_states: DataFrame with processed game states

        Returns:
            Feature DataFrame
        """
        df = game_states.copy()

        features = pd.DataFrame()

        # Basic features
        features['score_diff'] = df['score_diff']
        features['score_diff_abs'] = abs(df['score_diff'])
        features['period'] = df['period']
        features['game_progress'] = df['game_progress']

        # Time features
        def parse_time(t):
            try:
                parts = str(t).split(':')
                return int(parts[0]) * 60 + int(parts[1])
            except:
                return 720

        features['time_remaining_seconds'] = df['time_remaining_period'].apply(parse_time)
        features['total_time_elapsed'] = df.get('total_time_elapsed', 0)

        # Momentum features
        features['home_run'] = df.get('home_run', 0)
        features['away_run'] = df.get('away_run', 0)
        features['run_diff'] = features['home_run'] - features['away_run']
        features['run_diff_abs'] = abs(features['run_diff'])
        features['momentum'] = df.get('momentum', 0)

        # Score velocity
        features['score_diff_velocity'] = df.get('score_diff_velocity', 0)

        # Interaction features
        features['lead_x_time'] = features['score_diff_abs'] * (1 - features['game_progress'])
        features['late_lead'] = (features['game_progress'] > 0.8) & (features['score_diff_abs'] > 10)
        features['late_close'] = (features['game_progress'] > 0.85) & (features['score_diff_abs'] <= 6)

        # Blowout indicators
        features['is_blowout'] = features['score_diff_abs'] > 20
        features['q4_safe_lead'] = (df['period'] >= 4) & (features['score_diff_abs'] >= 15)

        self.feature_names = features.columns.tolist()

        return features

    def create_labels(self, game_states: pd.DataFrame) -> pd.Series:
        """
        Create labels: 1 if home team won, 0 if away won

        Need to propagate final result back to all states in the game
        """
        labels = pd.Series(index=game_states.index, dtype=float)

        for game_id in game_states['game_id'].unique():
            game_mask = game_states['game_id'] == game_id
            game_data = game_states[game_mask]

            if game_data.empty:
                continue

            # Get final score
            final_state = game_data.iloc[-1]
            final_diff = final_state.get('score_diff', 0)

            # Home won = 1, Away won = 0
            if final_diff > 0:
                labels.loc[game_mask] = 1
            elif final_diff < 0:
                labels.loc[game_mask] = 0
            else:
                labels.loc[game_mask] = 0.5  # Tie (shouldn't happen in NBA)

        return labels

    def train(
        self,
        game_states: pd.DataFrame,
        min_game_progress: float = 0.5,
        test_size: float = 0.2
    ) -> Dict:
        """
        Train the win probability model

        Args:
            game_states: Processed game states
            min_game_progress: Only train on states after this progress (e.g., 0.5 = halftime)
            test_size: Fraction for test set

        Returns:
            Training metrics
        """
        print("Creating features...")
        features = self.create_features(game_states)
        labels = self.create_labels(game_states)

        # Filter to relevant game states
        mask = (
            (game_states['game_progress'] >= min_game_progress) &
            (labels.notna()) &
            (labels != 0.5)
        )

        X = features[mask]
        y = labels[mask]

        print(f"Training on {len(X)} samples...")

        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, random_state=42
        )

        # Scale features
        X_train_scaled = self.scaler.fit_transform(X_train)
        X_test_scaled = self.scaler.transform(X_test)

        # Train model
        self.model = GradientBoostingClassifier(
            n_estimators=100,
            max_depth=6,
            min_samples_leaf=50,
            random_state=42
        )

        self.model.fit(X_train_scaled, y_train)

        # Evaluate
        y_pred = self.model.predict(X_test_scaled)
        y_prob = self.model.predict_proba(X_test_scaled)[:, 1]

        accuracy = accuracy_score(y_test, y_pred)

        # High confidence accuracy (only predictions > 0.9 or < 0.1)
        high_conf_mask = (y_prob >= 0.9) | (y_prob <= 0.1)
        if high_conf_mask.sum() > 0:
            high_conf_preds = (y_prob[high_conf_mask] >= 0.5).astype(int)
            high_conf_accuracy = accuracy_score(y_test[high_conf_mask], high_conf_preds)
            high_conf_count = high_conf_mask.sum()
        else:
            high_conf_accuracy = 0
            high_conf_count = 0

        # Feature importance
        importance = dict(zip(self.feature_names, self.model.feature_importances_))
        importance = dict(sorted(importance.items(), key=lambda x: -x[1])[:10])

        metrics = {
            'accuracy': accuracy,
            'high_confidence_accuracy': high_conf_accuracy,
            'high_confidence_samples': high_conf_count,
            'total_samples': len(y_test),
            'feature_importance': importance
        }

        print(f"\n📊 MODEL TRAINING COMPLETE")
        print(f"   Overall Accuracy: {accuracy:.2%}")
        print(f"   High Confidence (>90%) Accuracy: {high_conf_accuracy:.2%}")
        print(f"   High Confidence Samples: {high_conf_count}")

        return metrics

    def predict_proba(self, game_state: pd.DataFrame) -> float:
        """
        Predict win probability for a game state

        Args:
            game_state: Single row or DataFrame with game state

        Returns:
            Probability that home team wins
        """
        if self.model is None:
            raise ValueError("Model not trained")

        features = self.create_features(game_state)
        features_scaled = self.scaler.transform(features)

        proba = self.model.predict_proba(features_scaled)[:, 1]

        return proba[0] if len(proba) == 1 else proba

    def save(self, filename: str = "win_prob_model"):
        """Save model to disk"""
        path = f"{self.model_path}/{filename}"
        joblib.dump({
            'model': self.model,
            'scaler': self.scaler,
            'feature_names': self.feature_names
        }, f"{path}.joblib")
        print(f"Model saved to {path}.joblib")

    def load(self, filename: str = "win_prob_model"):
        """Load model from disk"""
        path = f"{self.model_path}/{filename}.joblib"
        if os.path.exists(path):
            data = joblib.load(path)
            self.model = data['model']
            self.scaler = data['scaler']
            self.feature_names = data['feature_names']
            print(f"Model loaded from {path}")
            return True
        return False


class HighConvictionClassifier:
    """
    Classifier specifically trained to identify high-conviction opportunities

    Only predicts when confidence is very high (>90%)
    """

    def __init__(self):
        self.model = None
        self.scaler = StandardScaler()
        self.confidence_threshold = 0.90

    def create_training_data(
        self,
        game_states: pd.DataFrame
    ) -> Tuple[pd.DataFrame, pd.Series, pd.Series]:
        """
        Create training data focused on high-conviction situations

        Returns:
            (features, labels, sample_weights)
        """
        # Get features from WinProbabilityModel logic
        df = game_states.copy()

        features = pd.DataFrame()
        features['score_diff'] = df['score_diff']
        features['score_diff_abs'] = abs(df['score_diff'])
        features['period'] = df['period']
        features['game_progress'] = df.get('game_progress', 0)

        def parse_time(t):
            try:
                parts = str(t).split(':')
                return int(parts[0]) * 60 + int(parts[1])
            except:
                return 720

        features['time_remaining_seconds'] = df['time_remaining_period'].apply(parse_time)
        features['home_run'] = df.get('home_run', 0)
        features['away_run'] = df.get('away_run', 0)
        features['run_diff'] = features['home_run'] - features['away_run']

        # Derived features that correlate with high conviction
        features['late_big_lead'] = (
            (features['game_progress'] > 0.75) &
            (features['score_diff_abs'] >= 15)
        ).astype(int)

        features['garbage_time'] = (
            (features['period'] >= 4) &
            (features['score_diff_abs'] > 3 * features['time_remaining_seconds'] / 60 + 8)
        ).astype(int)

        features['safe_lead_q4'] = (
            (features['period'] >= 4) &
            (features['time_remaining_seconds'] <= 300) &
            (features['score_diff_abs'] >= 15)
        ).astype(int)

        # Labels: 1 = leader won, 0 = leader lost (comeback happened)
        labels = pd.Series(index=df.index, dtype=int)

        for game_id in df['game_id'].unique():
            mask = df['game_id'] == game_id
            game_data = df[mask]

            if game_data.empty:
                continue

            final_diff = game_data.iloc[-1]['score_diff']

            for idx in game_data.index:
                current_diff = game_data.loc[idx, 'score_diff']
                if current_diff == 0:
                    labels.loc[idx] = -1  # Skip ties
                elif (current_diff > 0 and final_diff > 0) or (current_diff < 0 and final_diff < 0):
                    labels.loc[idx] = 1  # Leader held on
                else:
                    labels.loc[idx] = 0  # Comeback happened

        # Weight by situation importance
        weights = pd.Series(1.0, index=df.index)
        weights[features['late_big_lead'] == 1] = 2.0
        weights[features['garbage_time'] == 1] = 3.0

        # Filter out tied situations
        valid_mask = labels >= 0
        features = features[valid_mask]
        labels = labels[valid_mask]
        weights = weights[valid_mask]

        return features, labels, weights

    def train(self, game_states: pd.DataFrame) -> Dict:
        """Train the high-conviction classifier"""
        print("Creating high-conviction training data...")
        X, y, weights = self.create_training_data(game_states)

        # Only train on situations where there was a significant lead
        lead_mask = X['score_diff_abs'] >= 10
        X = X[lead_mask]
        y = y[lead_mask]
        weights = weights[lead_mask]

        print(f"Training on {len(X)} high-lead situations...")

        X_train, X_test, y_train, y_test, w_train, w_test = train_test_split(
            X, y, weights, test_size=0.2, random_state=42
        )

        X_train_scaled = self.scaler.fit_transform(X_train)
        X_test_scaled = self.scaler.transform(X_test)

        self.model = GradientBoostingClassifier(
            n_estimators=150,
            max_depth=5,
            min_samples_leaf=30,
            random_state=42
        )

        self.model.fit(X_train_scaled, y_train, sample_weight=w_train)

        # Evaluate with focus on high-confidence predictions
        y_prob = self.model.predict_proba(X_test_scaled)[:, 1]

        results = {}

        for threshold in [0.90, 0.92, 0.95, 0.98]:
            high_conf = y_prob >= threshold
            if high_conf.sum() > 0:
                preds = (y_prob[high_conf] >= 0.5).astype(int)
                acc = accuracy_score(y_test[high_conf], preds)
                results[f'accuracy_{threshold}'] = acc
                results[f'samples_{threshold}'] = high_conf.sum()
                print(f"   Threshold {threshold}: {acc:.2%} ({high_conf.sum()} samples)")

        return results

    def predict(self, features: pd.DataFrame) -> Tuple[bool, float]:
        """
        Predict if this is a high-conviction opportunity

        Returns:
            (should_trade, confidence)
        """
        if self.model is None:
            return False, 0.0

        scaled = self.scaler.transform(features)
        proba = self.model.predict_proba(scaled)[:, 1]
        confidence = proba[0] if len(proba) == 1 else proba.max()

        should_trade = confidence >= self.confidence_threshold

        return should_trade, confidence


class EnsembleSignalGenerator:
    """
    Ensemble of multiple models for robust signal generation

    Combines:
    - Rule-based signals (from signals.py)
    - Win probability ML model
    - High conviction classifier
    """

    def __init__(self):
        from ..trading.signals import HighConvictionSignalGenerator
        self.rule_based = HighConvictionSignalGenerator()
        self.win_prob_model = WinProbabilityModel()
        self.high_conv_model = HighConvictionClassifier()

        self.min_agreement = 2  # Minimum models that must agree

    def train_all(self, game_states: pd.DataFrame):
        """Train all ML models"""
        print("\n" + "=" * 50)
        print("TRAINING ENSEMBLE MODELS")
        print("=" * 50)

        print("\n1. Training Win Probability Model...")
        self.win_prob_model.train(game_states)

        print("\n2. Training High Conviction Classifier...")
        self.high_conv_model.train(game_states)

        print("\n✅ All models trained")

    def generate_signal(self, game_state: pd.Series) -> Dict:
        """
        Generate signal using all models

        Returns:
            Dict with signal info and model agreement
        """
        # Get rule-based signal
        rule_signal = self.rule_based.generate_signal(game_state)

        # Get ML predictions if models are trained
        ml_confidence = 0.5
        high_conv_confidence = 0.5

        if self.win_prob_model.model is not None:
            try:
                state_df = pd.DataFrame([game_state])
                ml_confidence = self.win_prob_model.predict_proba(state_df)
            except:
                pass

        votes = {
            'rule_based': rule_signal.signal_type.name != 'NO_TRADE',
            'rule_confidence': rule_signal.confidence_score,
            'ml_confidence': ml_confidence,
            'ensemble_agrees': False
        }

        # Check agreement
        agreement_count = 0

        if rule_signal.confidence_score >= 0.90:
            agreement_count += 1
        if ml_confidence >= 0.90 or ml_confidence <= 0.10:
            agreement_count += 1

        votes['ensemble_agrees'] = agreement_count >= self.min_agreement
        votes['agreement_count'] = agreement_count
        votes['final_signal'] = rule_signal if votes['ensemble_agrees'] else None

        return votes
