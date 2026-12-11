import numpy as np
import pytest

from portfolio_optimizer.adapters.outbound.optimizers.cvar import CvarOptimizer
from portfolio_optimizer.domain.errors import InfeasiblePortfolio
from portfolio_optimizer.domain.metrics import historical_cvar
from portfolio_optimizer.domain.model import AssetReturns, Weights
from tests.support import GOLDEN_MARKOWITZ, problem

TOL = 1e-4


def cvar_of(returns: AssetReturns, weights: Weights) -> float:
    return historical_cvar(-(returns.values @ np.array(weights.values)))


def test_without_binding_risk_everything_goes_to_the_best_asset(
    two_asset_returns: AssetReturns,
) -> None:
    weights = CvarOptimizer().optimize(problem(two_asset_returns, 10, 1.0))
    assert weights.values == pytest.approx((1.0, 0.0), abs=TOL)


def test_risk_below_the_minimum_is_infeasible(two_asset_returns: AssetReturns) -> None:
    with pytest.raises(InfeasiblePortfolio):  # the worst day loses at least 0.008
        CvarOptimizer().optimize(problem(two_asset_returns, 0.001, 1.0))


def test_without_binding_risk_matches_markowitz(sample_returns: AssetReturns) -> None:
    weights = CvarOptimizer().optimize(problem(sample_returns, 10, 0.15))
    assert weights.as_dict() == pytest.approx(GOLDEN_MARKOWITZ, abs=TOL)


def test_binding_risk_is_respected_and_used(sample_returns: AssetReturns) -> None:
    weights = CvarOptimizer().optimize(
        problem(sample_returns, 0.025, 0.15)
    )  # unconstrained: 0.0284
    assert cvar_of(sample_returns, weights) == pytest.approx(0.025, abs=TOL)


@pytest.mark.parametrize("risk_level", [10, 0.025, 0.015])
def test_invariants_on_sample_data(sample_returns: AssetReturns, risk_level: float) -> None:
    weights = CvarOptimizer().optimize(problem(sample_returns, risk_level, 0.15))
    assert sum(weights.values) == pytest.approx(1.0, abs=TOL)
    assert all(0.0 <= value <= 0.15 + TOL for value in weights.values)
    assert cvar_of(sample_returns, weights) <= risk_level + TOL
