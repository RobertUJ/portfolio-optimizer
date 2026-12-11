"""Use case: turn an uploaded returns file and two limits into an optimal portfolio."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from portfolio_optimizer.domain.errors import UnknownModel
from portfolio_optimizer.domain.metrics import portfolio_metrics
from portfolio_optimizer.domain.model import (
    MaxWeight,
    OptimizationProblem,
    OptimizationResult,
    RiskLevel,
)
from portfolio_optimizer.domain.ports import PortfolioOptimizer, ReturnsReader
from portfolio_optimizer.domain.specifications import Specification


@dataclass(frozen=True, slots=True)
class OptimizePortfolioCommand:
    content: bytes
    risk_level: float
    max_weight: float
    model: str


class OptimizePortfolio:
    """Knows the steps, not the models: any PortfolioOptimizer in the registry can run."""

    def __init__(
        self,
        reader: ReturnsReader,
        optimizers: Mapping[str, PortfolioOptimizer],
        specifications: Sequence[Specification],
    ) -> None:
        self._reader = reader
        self._optimizers = dict(optimizers)
        self._specifications = tuple(specifications)

    @property
    def models(self) -> tuple[str, ...]:
        return tuple(self._optimizers)

    def execute(self, command: OptimizePortfolioCommand) -> OptimizationResult:
        returns = self._reader.read(command.content)
        problem = OptimizationProblem(
            returns, RiskLevel(command.risk_level), MaxWeight(command.max_weight)
        )
        for specification in self._specifications:
            if not specification.is_satisfied_by(problem):
                raise specification.violation(problem)
        weights = self._optimizer(command.model).optimize(problem)
        return OptimizationResult(weights, command.model, portfolio_metrics(returns, weights))

    def _optimizer(self, name: str) -> PortfolioOptimizer:
        if name not in self._optimizers:
            available = ", ".join(self._optimizers)
            raise UnknownModel(f"unknown model '{name}'; available models: {available}")
        return self._optimizers[name]
