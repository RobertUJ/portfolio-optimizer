from collections.abc import Mapping, Sequence
from dataclasses import replace

import pytest

from portfolio_optimizer.application.optimize_portfolio import (
    OptimizePortfolio,
    OptimizePortfolioCommand,
)
from portfolio_optimizer.domain.errors import (
    DomainError,
    InfeasibleConstraints,
    InvalidMaxWeight,
    InvalidRiskLevel,
    UnknownModel,
)
from portfolio_optimizer.domain.metrics import portfolio_metrics
from portfolio_optimizer.domain.model import AssetReturns, OptimizationProblem, Weights
from portfolio_optimizer.domain.ports import PortfolioOptimizer
from portfolio_optimizer.domain.specifications import Specification
from tests.support import random_returns

RETURNS = random_returns(40, 4)


class FakeReader:
    def read(self, content: bytes) -> AssetReturns:
        return RETURNS


class EqualWeights:
    def __init__(self) -> None:
        self.calls = 0

    def optimize(self, problem: OptimizationProblem) -> Weights:
        self.calls += 1
        n = problem.returns.n_assets
        return Weights(problem.returns.tickers, (1 / n,) * n)


class Never:
    def is_satisfied_by(self, problem: OptimizationProblem) -> bool:
        return False

    def violation(self, problem: OptimizationProblem) -> DomainError:
        return InfeasibleConstraints("never")


def use_case(
    optimizers: Mapping[str, PortfolioOptimizer] | None = None,
    specifications: Sequence[Specification] = (),
) -> OptimizePortfolio:
    registry = optimizers if optimizers is not None else {"equal": EqualWeights()}
    return OptimizePortfolio(FakeReader(), registry, specifications)


def command(**overrides: float | str) -> OptimizePortfolioCommand:
    base = OptimizePortfolioCommand(content=b"", risk_level=1.0, max_weight=1.0, model="equal")
    return replace(base, **overrides)


def test_returns_weights_model_and_metrics() -> None:
    result = use_case().execute(command(model="equal"))
    assert result.model == "equal"
    assert result.weights.values == (0.25, 0.25, 0.25, 0.25)
    assert result.metrics == portfolio_metrics(RETURNS, result.weights)


def test_unknown_model_is_rejected() -> None:
    with pytest.raises(UnknownModel, match="nope"):
        use_case().execute(command(model="nope"))


def test_invalid_parameters_raise_their_domain_error() -> None:
    with pytest.raises(InvalidRiskLevel):
        use_case().execute(command(risk_level=0.0))
    with pytest.raises(InvalidMaxWeight):
        use_case().execute(command(max_weight=1.5))


def test_a_failed_specification_stops_before_the_solver() -> None:
    optimizer = EqualWeights()
    with pytest.raises(InfeasibleConstraints, match="never"):
        use_case(optimizers={"equal": optimizer}, specifications=[Never()]).execute(
            command(model="equal")
        )
    assert optimizer.calls == 0


def test_a_new_model_runs_without_touching_existing_classes() -> None:
    class AllInFirst:
        def optimize(self, problem: OptimizationProblem) -> Weights:
            n = problem.returns.n_assets
            return Weights(problem.returns.tickers, (1.0,) + (0.0,) * (n - 1))

    extended = use_case(optimizers={"equal": EqualWeights(), "first": AllInFirst()})
    assert extended.models == ("equal", "first")
    assert extended.execute(command(model="first")).weights.values[0] == 1.0
