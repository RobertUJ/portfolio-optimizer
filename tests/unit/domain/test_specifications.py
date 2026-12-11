import pytest

from portfolio_optimizer.domain.errors import InfeasibleConstraints, InsufficientObservations
from portfolio_optimizer.domain.specifications import SufficientObservations, WeightCapIsFeasible
from tests.support import problem, random_returns


@pytest.mark.parametrize(
    ("n_assets", "max_weight", "expected"),
    [(4, 0.25, True), (3, 1 / 3, True), (3, 0.3333, False), (12, 0.15, True), (12, 0.05, False)],
)
def test_weight_cap_is_feasible(n_assets: int, max_weight: float, expected: bool) -> None:
    candidate = problem(random_returns(40, n_assets), 1.0, max_weight)
    assert WeightCapIsFeasible().is_satisfied_by(candidate) is expected


@pytest.mark.parametrize(
    ("n_observations", "n_assets", "expected"),
    [(30, 2, True), (29, 2, False), (41, 40, True), (40, 40, False)],
)
def test_sufficient_observations(n_observations: int, n_assets: int, expected: bool) -> None:
    candidate = problem(random_returns(n_observations, n_assets), 1.0, 1.0)
    assert SufficientObservations().is_satisfied_by(candidate) is expected


def test_violations_are_domain_errors_with_a_message() -> None:
    candidate = problem(random_returns(10, 12), 1.0, 0.05)
    cap = WeightCapIsFeasible().violation(candidate)
    observations = SufficientObservations().violation(candidate)
    assert isinstance(cap, InfeasibleConstraints) and "12" in str(cap)
    assert isinstance(observations, InsufficientObservations) and "10" in str(observations)
