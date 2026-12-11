import math

import numpy as np
import pytest

from portfolio_optimizer.adapters.outbound.optimizers.markowitz import MarkowitzOptimizer
from portfolio_optimizer.domain.errors import InfeasiblePortfolio
from portfolio_optimizer.domain.metrics import annualized_risk_factor
from portfolio_optimizer.domain.model import AssetReturns, Weights
from tests.support import GOLDEN_MARKOWITZ, problem

TOL = 1e-4


def volatility(returns: AssetReturns, weights: Weights) -> float:
    return float(np.linalg.norm(annualized_risk_factor(returns) @ np.array(weights.values)))


def test_without_binding_risk_everything_goes_to_the_best_asset(
    two_asset_returns: AssetReturns,
) -> None:
    weights = MarkowitzOptimizer().optimize(problem(two_asset_returns, 10, 1.0))
    assert weights.values == pytest.approx((1.0, 0.0), abs=TOL)


def test_cap_splits_between_the_two_best_assets(two_asset_returns: AssetReturns) -> None:
    weights = MarkowitzOptimizer().optimize(problem(two_asset_returns, 10, 0.5))
    assert weights.values == pytest.approx((0.5, 0.5), abs=TOL)


def test_binding_risk_matches_the_analytic_solution(two_asset_returns: AssetReturns) -> None:
    var_a, var_b = 252 * np.var(two_asset_returns.values, axis=0, ddof=1)
    a, b, c = var_a + var_b, -2 * var_b, var_b - 0.2**2
    expected = (-b + math.sqrt(b * b - 4 * a * c)) / (2 * a)  # ≈ 0.699206
    weights = MarkowitzOptimizer().optimize(problem(two_asset_returns, 0.2, 1.0))
    assert weights.values == pytest.approx((expected, 1 - expected), abs=TOL)


def test_risk_below_the_minimum_is_infeasible(two_asset_returns: AssetReturns) -> None:
    with pytest.raises(InfeasiblePortfolio):  # minimum achievable ≈ 0.1525
        MarkowitzOptimizer().optimize(problem(two_asset_returns, 0.07, 1.0))


def test_extreme_risk_level_gives_the_same_portfolio(sample_returns: AssetReturns) -> None:
    normal = MarkowitzOptimizer().optimize(problem(sample_returns, 10, 0.15))
    extreme = MarkowitzOptimizer().optimize(problem(sample_returns, 1e9, 0.15))
    assert extreme.values == pytest.approx(normal.values, abs=TOL)


def test_challenge_example_matches_the_reference(sample_returns: AssetReturns) -> None:
    weights = MarkowitzOptimizer().optimize(problem(sample_returns, 1.0, 0.15))
    assert weights.as_dict() == pytest.approx(GOLDEN_MARKOWITZ, abs=TOL)


@pytest.mark.parametrize("risk_level", [1.0, 0.15, 0.12])
def test_invariants_on_sample_data(sample_returns: AssetReturns, risk_level: float) -> None:
    weights = MarkowitzOptimizer().optimize(problem(sample_returns, risk_level, 0.15))
    assert sum(weights.values) == pytest.approx(1.0, abs=TOL)
    assert all(0.0 <= value <= 0.15 + TOL for value in weights.values)
    assert volatility(sample_returns, weights) <= risk_level + TOL


def test_binding_risk_on_sample_data_uses_the_whole_budget(sample_returns: AssetReturns) -> None:
    weights = MarkowitzOptimizer().optimize(problem(sample_returns, 0.15, 0.15))
    assert volatility(sample_returns, weights) == pytest.approx(0.15, abs=TOL)


def test_singular_covariance_still_gives_a_valid_portfolio() -> None:
    a = [0.02, -0.01, 0.02, -0.01]
    b = [0.012, 0.012, -0.008, -0.008]
    values = np.column_stack([a, a, b, [0.0001] * 4])  # duplicated column and constant column
    returns = AssetReturns(("A", "A2", "B", "CASH"), values)
    weights = MarkowitzOptimizer().optimize(problem(returns, 0.2, 0.5))
    assert sum(weights.values) == pytest.approx(1.0, abs=TOL)
    assert all(0.0 <= value <= 0.5 + TOL for value in weights.values)
