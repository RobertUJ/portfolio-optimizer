import cvxpy as cp
import pytest

from portfolio_optimizer.adapters.outbound.optimizers.common import (
    budget_and_cap_constraints,
    solve_for_weights,
)
from portfolio_optimizer.domain.errors import InfeasiblePortfolio, OptimizationFailed


def test_infeasible_problem_raises_infeasible_portfolio() -> None:
    w = cp.Variable(2)
    with pytest.raises(InfeasiblePortfolio):
        solve_for_weights(cp.Problem(cp.Maximize(cp.sum(w)), [w >= 1, w <= 0]), w, ("A", "B"))


def test_unbounded_problem_raises_optimization_failed() -> None:
    w = cp.Variable(2)
    with pytest.raises(OptimizationFailed):
        solve_for_weights(cp.Problem(cp.Maximize(cp.sum(w)), [w >= 0]), w, ("A", "B"))


def test_solver_error_raises_optimization_failed(monkeypatch: pytest.MonkeyPatch) -> None:
    def boom(*args: object, **kwargs: object) -> None:
        raise cp.error.SolverError("boom")

    monkeypatch.setattr(cp.Problem, "solve", boom)
    w = cp.Variable(2)
    with pytest.raises(OptimizationFailed):
        solve_for_weights(cp.Problem(cp.Maximize(cp.sum(w)), [w <= 1]), w, ("A", "B"))


def test_constraints_give_a_fully_invested_capped_portfolio() -> None:
    w = cp.Variable(4)
    weights = solve_for_weights(
        cp.Problem(cp.Maximize(w[0]), budget_and_cap_constraints(w, 0.25)), w, ("A", "B", "C", "D")
    )
    assert weights.values == pytest.approx((0.25, 0.25, 0.25, 0.25), abs=1e-4)
