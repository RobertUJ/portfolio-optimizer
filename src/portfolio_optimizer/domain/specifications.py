"""Business rules that combine several inputs, checked before the solver runs (fail fast)."""

from typing import Protocol

from portfolio_optimizer.domain.errors import (
    DomainError,
    InfeasibleConstraints,
    InsufficientObservations,
)
from portfolio_optimizer.domain.model import OptimizationProblem

MIN_OBSERVATIONS = 30
_CAP_TOLERANCE = 1e-9


class Specification(Protocol):
    def is_satisfied_by(self, problem: OptimizationProblem) -> bool: ...

    def violation(self, problem: OptimizationProblem) -> DomainError: ...


class WeightCapIsFeasible:
    """n assets capped at max_weight each can only be fully invested if n × cap ≥ 1."""

    def is_satisfied_by(self, problem: OptimizationProblem) -> bool:
        reachable = problem.returns.n_assets * problem.max_weight.value
        return reachable >= 1.0 - _CAP_TOLERANCE

    def violation(self, problem: OptimizationProblem) -> DomainError:
        n_assets, cap = problem.returns.n_assets, problem.max_weight.value
        return InfeasibleConstraints(
            f"{n_assets} assets with max_weight={cap} can invest at most "
            f"{n_assets * cap:.2%}; max_weight must be at least {1 / n_assets:.6f}"
        )


class SufficientObservations:
    """Covariance estimates need more days than assets, and at least a month of data."""

    def is_satisfied_by(self, problem: OptimizationProblem) -> bool:
        return problem.returns.n_observations >= _required(problem)

    def violation(self, problem: OptimizationProblem) -> DomainError:
        return InsufficientObservations(
            f"{problem.returns.n_observations} complete days of returns found; "
            f"at least {_required(problem)} are required for {problem.returns.n_assets} assets"
        )


def _required(problem: OptimizationProblem) -> int:
    return max(MIN_OBSERVATIONS, problem.returns.n_assets + 1)
