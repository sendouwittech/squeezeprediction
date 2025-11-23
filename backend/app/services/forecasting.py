"""Advanced forecasting with confidence intervals"""
from typing import Dict, List
import numpy as np
import pandas as pd
from datetime import datetime, timedelta

from app.services import data_fetch, features, scoring


async def generate_forecast(ticker: str, days_ahead: int = 5) -> Dict:
    """
    Generate squeeze probability forecast with confidence intervals

    Args:
        ticker: Stock ticker symbol
        days_ahead: Number of days to forecast

    Returns:
        Dictionary with forecast data and confidence intervals
    """

    # Get current data
    ohlcv = await data_fetch.get_daily_ohlcv_yf(ticker)
    stats = await data_fetch.get_stats_yf(ticker)

    if ohlcv is None or stats is None:
        raise ValueError(f"Could not fetch data for {ticker}")

    # Compute current features
    current_features = features.compute_features(ohlcv, stats)

    # Get base probability
    base_prob = scoring.predict_squeeze_probability(current_features)

    # Generate forecast scenarios
    forecast_points = []

    for day in range(days_ahead + 1):
        # Simulate different scenarios
        scenarios = _generate_scenarios(current_features, day)

        probabilities = [
            scoring.predict_squeeze_probability(scenario)
            for scenario in scenarios
        ]

        forecast_points.append({
            'day': day,
            'date': (datetime.now() + timedelta(days=day)).strftime('%Y-%m-%d'),
            'probability': float(np.mean(probabilities)),
            'lower_bound': float(np.percentile(probabilities, 10)),
            'upper_bound': float(np.percentile(probabilities, 90)),
            'std_dev': float(np.std(probabilities))
        })

    # Identify key risk factors
    risk_factors = _identify_risk_factors(current_features)

    # Generate recommendation
    recommendation = _generate_recommendation(base_prob, forecast_points, risk_factors)

    return {
        'ticker': ticker,
        'current_probability': round(base_prob * 100, 2),
        'forecast': forecast_points,
        'risk_factors': risk_factors,
        'recommendation': recommendation,
        'generated_at': datetime.now().isoformat()
    }


def _generate_scenarios(base_features: Dict, days_ahead: int) -> List[Dict]:
    """Generate multiple feature scenarios for Monte Carlo simulation"""
    scenarios = []

    # Generate scenarios with varying conditions
    for _ in range(100):
        scenario = base_features.copy()

        # Simulate potential changes over days_ahead
        # Volume scenarios
        vol_multiplier = np.random.lognormal(0, 0.3)  # Log-normal distribution
        scenario['vol_ratio_5d'] = scenario.get('vol_ratio_5d', 1) * vol_multiplier
        scenario['vol_ratio_20d'] = scenario.get('vol_ratio_20d', 1) * vol_multiplier

        # Price momentum scenarios
        price_change = np.random.normal(0, 2) * days_ahead  # % change
        scenario['return_1d'] = scenario.get('return_1d', 0) + price_change
        scenario['return_5d'] = scenario.get('return_5d', 0) + price_change

        # Volatility scenarios
        vol_multiplier = np.random.uniform(0.8, 1.5)
        scenario['volatility_20d'] = scenario.get('volatility_20d', 0) * vol_multiplier

        # Short interest scenarios (changes more slowly)
        si_change = np.random.normal(0, 1) if days_ahead > 2 else 0
        scenario['short_percent_float'] = max(0, scenario.get('short_percent_float', 0) + si_change)

        scenarios.append(scenario)

    return scenarios


def _identify_risk_factors(features: Dict) -> List[Dict]:
    """Identify key risk factors from current features"""
    risk_factors = []

    # High short interest
    short_pct = features.get('short_percent_float', 0)
    if short_pct > 20:
        risk_factors.append({
            'factor': 'High Short Interest',
            'severity': 'high',
            'value': f"{short_pct:.1f}%",
            'description': 'Significant short interest increases squeeze potential'
        })
    elif short_pct > 10:
        risk_factors.append({
            'factor': 'Moderate Short Interest',
            'severity': 'medium',
            'value': f"{short_pct:.1f}%",
            'description': 'Moderate short interest present'
        })

    # Days to cover
    dtc = features.get('days_to_cover', 0)
    if dtc > 5:
        risk_factors.append({
            'factor': 'High Days to Cover',
            'severity': 'high',
            'value': f"{dtc:.1f} days",
            'description': 'Would take significant time for shorts to cover'
        })

    # Volume surge
    vol_ratio = features.get('vol_ratio_5d', 1)
    if vol_ratio > 2:
        risk_factors.append({
            'factor': 'Volume Surge',
            'severity': 'high',
            'value': f"{vol_ratio:.1f}x",
            'description': 'Abnormal trading volume detected'
        })

    # High volatility
    volatility = features.get('volatility_20d', 0)
    if volatility > 5:
        risk_factors.append({
            'factor': 'High Volatility',
            'severity': 'medium',
            'value': f"{volatility:.1f}%",
            'description': 'Price experiencing significant volatility'
        })

    # Recent price momentum
    return_5d = features.get('return_5d', 0)
    if return_5d > 20:
        risk_factors.append({
            'factor': 'Strong Upward Momentum',
            'severity': 'high',
            'value': f"+{return_5d:.1f}%",
            'description': 'Significant recent price appreciation'
        })
    elif return_5d < -20:
        risk_factors.append({
            'factor': 'Strong Downward Momentum',
            'severity': 'medium',
            'value': f"{return_5d:.1f}%",
            'description': 'Recent price decline may attract buyers'
        })

    return risk_factors


def _generate_recommendation(base_prob: float, forecast: List[Dict], risk_factors: List[Dict]) -> Dict:
    """Generate trading recommendation based on analysis"""

    prob_pct = base_prob * 100
    avg_future_prob = np.mean([f['probability'] for f in forecast[1:]])
    trend = "increasing" if avg_future_prob > prob_pct else "decreasing"

    # Risk level
    high_risks = len([r for r in risk_factors if r['severity'] == 'high'])

    if prob_pct >= 70:
        action = "High Squeeze Risk"
        color = "red"
        description = f"Very high squeeze probability ({prob_pct:.1f}%). Monitor closely."
    elif prob_pct >= 40:
        action = "Moderate Squeeze Risk"
        color = "yellow"
        description = f"Moderate squeeze probability ({prob_pct:.1f}%). Watch for catalysts."
    else:
        action = "Low Squeeze Risk"
        color = "green"
        description = f"Low squeeze probability ({prob_pct:.1f}%). Limited immediate risk."

    return {
        'action': action,
        'color': color,
        'description': description,
        'trend': trend,
        'confidence': 'high' if high_risks >= 2 else 'medium' if high_risks >= 1 else 'low',
        'key_risks': high_risks
    }
