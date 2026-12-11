"""Rockafellar-Uryasev CVaR: maximize expected return subject to a daily CVaR cap."""

import cvxpy as cp

from portfolio_optimizer.adapters.outbound.optimizers.common import (
    budget_and_cap_constraints,
    solve_for_weights,
)
from portfolio_optimizer.domain.metrics import CVAR_CONFIDENCE
from portfolio_optimizer.domain.model import OptimizationProblem, Weights


class CvarOptimizer:
    """risk_level is the maximum daily CVaR at 95 %, as a decimal (0.02 = 2 %).

    Linear program over the historical scenarios: alpha plays the role of VaR and u holds
    each day's loss in excess of it.
    """

    def optimize(self, problem: OptimizationProblem) -> Weights:
        returns = problem.returns
        weights = cp.Variable(returns.n_assets)
        alpha = cp.Variable()
        excess = cp.Variable(returns.n_observations, nonneg=True)
        tail_scale = (1.0 - CVAR_CONFIDENCE) * returns.n_observations
        program = cp.Problem(
            cp.Maximize(returns.values.mean(axis=0) @ weights),
            [
                *budget_and_cap_constraints(weights, problem.max_weight.value),
                excess >= -(returns.values @ weights) - alpha,
                alpha + cp.sum(excess) / tail_scale <= problem.risk_level.value,
            ],
        )
        return solve_for_weights(program, weights, returns.tickers)
