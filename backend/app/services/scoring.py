"""ML model scoring service with lazy loading"""
from typing import Dict, Optional
import joblib
import numpy as np
from pathlib import Path

from app.config import settings


class SqueezeScorer:
    """Lazy-loaded ML model for squeeze prediction"""

    def __init__(self):
        self._model = None
        self._feature_names = None

    def _load_model(self):
        """Load model from disk (lazy loading)"""
        if self._model is not None:
            return

        model_path = settings.model_path

        if not model_path.exists():
            print(f"Warning: Model not found at {model_path}")
            print("Using dummy model (returns random scores)")
            self._model = None
            return

        try:
            model_data = joblib.load(model_path)

            # Handle different save formats
            if isinstance(model_data, dict):
                self._model = model_data.get('model')
                self._feature_names = model_data.get('feature_names')
            else:
                self._model = model_data
                self._feature_names = None

            print(f"✓ Model loaded from {model_path}")

        except Exception as e:
            print(f"Error loading model: {e}")
            self._model = None

    def predict(self, features: Dict[str, float]) -> float:
        """
        Predict squeeze probability

        Args:
            features: Dictionary of feature values

        Returns:
            Probability between 0 and 1
        """
        self._load_model()

        # If no model, return dummy score based on short interest
        if self._model is None:
            return self._dummy_score(features)

        try:
            # Prepare feature vector
            if self._feature_names:
                # Use saved feature order
                feature_vector = [features.get(name, 0.0) for name in self._feature_names]
            else:
                # Use sorted keys for consistency
                sorted_keys = sorted(features.keys())
                feature_vector = [features[k] for k in sorted_keys]

            X = np.array([feature_vector])

            # Predict probability
            if hasattr(self._model, 'predict_proba'):
                proba = self._model.predict_proba(X)[0]
                return float(proba[1])  # Probability of class 1 (squeeze)
            else:
                # For models without predict_proba, use decision function
                score = self._model.predict(X)[0]
                return float(score) if 0 <= score <= 1 else min(max(score, 0), 1)

        except Exception as e:
            print(f"Error during prediction: {e}")
            return self._dummy_score(features)

    def _dummy_score(self, features: Dict[str, float]) -> float:
        """
        Generate dummy score when model is unavailable

        Uses simple heuristic based on short interest and volume
        """
        short_pct = features.get('short_percent_float', 0)
        days_to_cover = features.get('days_to_cover', 0)
        vol_ratio = features.get('vol_ratio_5d', 1)

        # Simple weighted score
        score = 0

        # Short interest component (0-0.4)
        if short_pct > 20:
            score += 0.4
        elif short_pct > 10:
            score += 0.2

        # Days to cover component (0-0.3)
        if days_to_cover > 5:
            score += 0.3
        elif days_to_cover > 2:
            score += 0.15

        # Volume spike component (0-0.3)
        if vol_ratio > 3:
            score += 0.3
        elif vol_ratio > 1.5:
            score += 0.15

        return min(score, 1.0)


# Global scorer instance (lazy loaded)
_scorer = SqueezeScorer()


def predict_squeeze_probability(features: Dict[str, float]) -> float:
    """
    Predict squeeze probability using the global model

    Args:
        features: Dictionary of computed features

    Returns:
        Probability between 0 and 1
    """
    return _scorer.predict(features)


def reload_model():
    """Force reload of the model (useful after retraining)"""
    global _scorer
    _scorer = SqueezeScorer()
    _scorer._load_model()
