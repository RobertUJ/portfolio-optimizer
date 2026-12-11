"""Pieces shared by the cvxpy optimizers: common constraints and solver status handling."""

from typing import Final

import cvxpy as cp

from portfolio_optimizer.domain.errors import InfeasiblePortfolio, OptimizationFailed
from portfolio_optimizer.domain.model import Weights

SOLVER_TIME_LIMIT_SECONDS: Final = 20.0

_SOLVED: Final = (cp.OPTIMAL, cp.OPTIMAL_INACCURATE)
_INFEASIBLE: Final = (cp.INFEASIBLE, cp.INFEASIBLE_INACCURATE)


def budget_and_cap_constraints(weights: cp.Variable, max_weight: float) -> list[cp.Constraint]:
    """Fully invested, long only, each asset capped at max_weight."""
    return [cp.sum(weights) == 1, weights >= 0, weights <= max_weight]


def solve_for_weights(
    problem: cp.Problem, weights: cp.Variable, tickers: tuple[str, ...]
) -> Weights:
    try:
        problem.solve(solver=cp.CLARABEL, time_limit=SOLVER_TIME_LIMIT_SECONDS)
    except cp.error.SolverError as error:
        raise OptimizationFailed(f"the solver failed: {error}") from error
    # shortcut: just below the minimum achievable risk Clarabel may fail instead of certifying
    # infeasibility, so that narrow band answers 500 instead of 422; upgrade by solving the
    # minimum-risk problem first and comparing.
    if problem.status in _SOLVED:
        return Weights.from_raw(tickers, weights.value)
    if problem.status in _INFEASIBLE:
        raise InfeasiblePortfolio(
            "no portfolio satisfies risk_level with this max_weight; increase risk_level"
        )
    raise OptimizationFailed(f"the solver ended with status '{problem.status}'")
