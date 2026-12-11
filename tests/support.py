"""Shared test helpers."""

import numpy as np

from portfolio_optimizer.domain.model import AssetReturns, MaxWeight, OptimizationProblem, RiskLevel

# Markowitz on data/returns.csv with risk_level=1.0 and max_weight=0.15 (verified with Clarabel).
GOLDEN_MARKOWITZ: dict[str, float] = {
    "SPY US Equity": 0.10,
    "FTEC US Equity": 0.15,
    "KOMP US Equity": 0.0,
    "QQQM US Equity": 0.15,
    "SOXX US Equity": 0.15,
    "FLCH US Equity": 0.0,
    "VUG US Equity": 0.15,
    "IAUM US Equity": 0.15,
    "FLIN US Equity": 0.0,
    "XLY US Equity": 0.15,
    "BIL US Equity": 0.0,
    "CEMB US Equity": 0.0,
}


def problem(returns: AssetReturns, risk_level: float, max_weight: float) -> OptimizationProblem:
    return OptimizationProblem(returns, RiskLevel(risk_level), MaxWeight(max_weight))


def random_returns(n_observations: int, n_assets: int, seed: int = 0) -> AssetReturns:
    values = np.random.default_rng(seed).normal(0.0005, 0.01, size=(n_observations, n_assets))
    return AssetReturns(tuple(f"A{i}" for i in range(n_assets)), values)
