"""Portfolio statistics shared by the optimizers and the result shown to users."""

import math
from typing import Final

import numpy as np
from numpy.typing import NDArray

from portfolio_optimizer.domain.model import AssetReturns, PortfolioMetrics, Weights

TRADING_DAYS: Final = 252
CVAR_CONFIDENCE: Final = 0.95


def annualized_mean_returns(returns: AssetReturns) -> NDArray[np.float64]:
    return TRADING_DAYS * returns.values.mean(axis=0)


def annualized_risk_factor(returns: AssetReturns) -> NDArray[np.float64]:
    """Matrix A with AᵀA equal to the annualized sample covariance (ddof=1)."""
    centered = returns.values - returns.values.mean(axis=0)
    return math.sqrt(TRADING_DAYS / (returns.n_observations - 1)) * centered


def historical_cvar(losses: NDArray[np.float64], confidence: float = CVAR_CONFIDENCE) -> float:
    """Rockafellar-Uryasev estimator at its minimum: VaR plus the mean excess over VaR."""
    position = math.ceil(confidence * len(losses))  # order statistic, 1-based
    alpha = float(np.sort(losses)[position - 1])
    excess = np.maximum(losses - alpha, 0.0).mean()
    return alpha + float(excess) / (1.0 - confidence)


def portfolio_metrics(returns: AssetReturns, weights: Weights) -> PortfolioMetrics:
    w = np.array(weights.values)
    daily = returns.values @ w
    return PortfolioMetrics(
        expected_annual_return=float(TRADING_DAYS * daily.mean()),
        annual_volatility=float(np.linalg.norm(annualized_risk_factor(returns) @ w)),
        daily_cvar_95=historical_cvar(-daily),
    )
