"""Composition root: the only place that knows the concrete classes.

To add a model, write a class that satisfies PortfolioOptimizer and register it here.
"""

from functools import lru_cache
from typing import Final

from portfolio_optimizer.adapters.outbound.csv_reader import PandasCsvReturnsReader
from portfolio_optimizer.adapters.outbound.optimizers.cvar import CvarOptimizer
from portfolio_optimizer.adapters.outbound.optimizers.markowitz import MarkowitzOptimizer
from portfolio_optimizer.adapters.outbound.optimizers.observed import ObservedOptimizer
from portfolio_optimizer.application.optimize_portfolio import OptimizePortfolio
from portfolio_optimizer.domain.ports import PortfolioOptimizer
from portfolio_optimizer.domain.specifications import SufficientObservations, WeightCapIsFeasible

DEFAULT_MODEL: Final = "markowitz"


def build_optimizers() -> dict[str, PortfolioOptimizer]:
    return {
        "markowitz": ObservedOptimizer(MarkowitzOptimizer(), name="markowitz"),
        "cvar": ObservedOptimizer(CvarOptimizer(), name="cvar"),
    }


def build_use_case() -> OptimizePortfolio:
    return OptimizePortfolio(
        PandasCsvReturnsReader(),
        build_optimizers(),
        [WeightCapIsFeasible(), SufficientObservations()],
    )


@lru_cache
def get_use_case() -> OptimizePortfolio:
    return build_use_case()
