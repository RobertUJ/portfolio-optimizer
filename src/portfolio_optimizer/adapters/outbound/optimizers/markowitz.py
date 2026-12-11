"""Mean-variance (Markowitz): maximize expected return subject to an annual volatility cap."""

import cvxpy as cp

from portfolio_optimizer.adapters.outbound.optimizers.common import (
    budget_and_cap_constraints,
    solve_for_weights,
)
from portfolio_optimizer.domain.metrics import annualized_mean_returns, annualized_risk_factor
from portfolio_optimizer.domain.model import OptimizationProblem, Weights


class MarkowitzOptimizer:
    """risk_level is the maximum annualized volatility, as a decimal (0.15 = 15 %)."""

    def optimize(self, problem: OptimizationProblem) -> Weights:
        returns = problem.returns
        weights = cp.Variable(returns.n_assets)
        # Norm form instead of wᵀΣw ≤ risk²: squaring large risk levels breaks the solver.
        risk = cp.norm(annualized_risk_factor(returns) @ weights, 2)
        program = cp.Problem(
            cp.Maximize(annualized_mean_returns(returns) @ weights),
            [
                *budget_and_cap_constraints(weights, problem.max_weight.value),
                risk <= problem.risk_level.value,
            ],
        )
        return solve_for_weights(program, weights, returns.tickers)
