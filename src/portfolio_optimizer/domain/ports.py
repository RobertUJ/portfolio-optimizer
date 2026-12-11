"""Ports: what the use case needs from the outside world."""

from typing import Protocol

from portfolio_optimizer.domain.model import AssetReturns, OptimizationProblem, Weights


class PortfolioOptimizer(Protocol):
    def optimize(self, problem: OptimizationProblem) -> Weights: ...


class ReturnsReader(Protocol):
    def read(self, content: bytes) -> AssetReturns: ...
