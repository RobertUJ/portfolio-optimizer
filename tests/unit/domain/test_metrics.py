import math

import numpy as np
import pytest

from portfolio_optimizer.domain.metrics import (
    annualized_mean_returns,
    annualized_risk_factor,
    historical_cvar,
    portfolio_metrics,
)
from portfolio_optimizer.domain.model import AssetReturns, Weights

HAND = AssetReturns(
    ("A", "B"), np.array([[0.01, 0.02], [0.03, -0.02], [-0.01, 0.00], [0.01, 0.04]])
)


def test_annualized_mean_returns(two_asset_returns: AssetReturns) -> None:
    assert annualized_mean_returns(two_asset_returns) == pytest.approx([252 * 0.005, 252 * 0.002])


def test_risk_factor_reproduces_annualized_covariance(sample_returns: AssetReturns) -> None:
    factor = annualized_risk_factor(sample_returns)
    expected = 252 * np.cov(sample_returns.values, rowvar=False, ddof=1)
    assert factor.shape == sample_returns.values.shape
    assert factor.T @ factor == pytest.approx(expected)


def test_historical_cvar_averages_the_worst_five_percent() -> None:
    assert historical_cvar(np.arange(1.0, 101.0)) == pytest.approx(98.0)


def test_historical_cvar_with_few_scenarios_is_the_worst_loss() -> None:
    assert historical_cvar(np.array([-0.015, -0.005, 0.005, -0.025])) == pytest.approx(0.005)


def test_portfolio_metrics_match_hand_computation() -> None:
    metrics = portfolio_metrics(HAND, Weights(("A", "B"), (0.5, 0.5)))
    assert metrics.expected_annual_return == pytest.approx(2.52)
    assert metrics.annual_volatility == pytest.approx(math.sqrt(0.042))
    assert metrics.daily_cvar_95 == pytest.approx(0.005)
