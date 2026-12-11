"""Decorator that adds a structured log line to any optimizer without touching it."""

import json
import logging
import time
from typing import Final

from portfolio_optimizer.domain.errors import InfeasiblePortfolio
from portfolio_optimizer.domain.model import OptimizationProblem, Weights
from portfolio_optimizer.domain.ports import PortfolioOptimizer

LOGGER_NAME: Final = "portfolio_optimizer.optimization"

_logger = logging.getLogger(LOGGER_NAME)


class ObservedOptimizer:
    def __init__(self, inner: PortfolioOptimizer, name: str) -> None:
        self._inner = inner
        self._name = name

    def optimize(self, problem: OptimizationProblem) -> Weights:
        started = time.perf_counter()
        outcome = "failed"
        try:
            weights = self._inner.optimize(problem)
            outcome = "ok"
            return weights
        except InfeasiblePortfolio:
            outcome = "infeasible"
            raise
        finally:
            self._log(problem, outcome, time.perf_counter() - started)

    def _log(self, problem: OptimizationProblem, outcome: str, elapsed_seconds: float) -> None:
        entry = {
            "event": "portfolio_optimization",
            "model": self._name,
            "n_assets": problem.returns.n_assets,
            "n_observations": problem.returns.n_observations,
            "duration_ms": round(elapsed_seconds * 1000, 1),
            "outcome": outcome,
        }
        _logger.info(json.dumps(entry))
