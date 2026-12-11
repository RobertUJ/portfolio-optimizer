"""Immutable value objects that validate themselves on construction."""

import math
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from portfolio_optimizer.domain.errors import InvalidMaxWeight, InvalidReturnsData, InvalidRiskLevel

WEIGHT_DECIMALS = 6
# A simple daily return cannot lose more than everything, and +1000 % in a day means prices.
MIN_DAILY_RETURN = -1.0
MAX_DAILY_RETURN = 10.0


@dataclass(frozen=True, slots=True)
class RiskLevel:
    value: float

    def __post_init__(self) -> None:
        if not (math.isfinite(self.value) and self.value > 0):
            raise InvalidRiskLevel(
                f"risk_level must be a finite number greater than 0, got {self.value}"
            )


@dataclass(frozen=True, slots=True)
class MaxWeight:
    value: float

    def __post_init__(self) -> None:
        if not (math.isfinite(self.value) and 0 < self.value <= 1):
            raise InvalidMaxWeight(f"max_weight must be in (0, 1], got {self.value}")


@dataclass(frozen=True, slots=True, eq=False)
class AssetReturns:
    """Daily simple returns: one row per day, one column per ticker."""

    tickers: tuple[str, ...]
    values: NDArray[np.float64]

    def __post_init__(self) -> None:
        _check_tickers(self.tickers)
        _check_values(self.values, len(self.tickers))

    @property
    def n_assets(self) -> int:
        return len(self.tickers)

    @property
    def n_observations(self) -> int:
        return int(self.values.shape[0])


def _check_tickers(tickers: tuple[str, ...]) -> None:
    if len(tickers) < 2:
        raise InvalidReturnsData(f"at least 2 assets are required, got {len(tickers)}")
    if any(not ticker.strip() for ticker in tickers):
        raise InvalidReturnsData("every asset column needs a ticker in the header")
    if len(set(tickers)) != len(tickers):
        raise InvalidReturnsData("tickers in the header must be unique")


def _check_values(values: NDArray[np.float64], n_assets: int) -> None:
    if values.ndim != 2 or values.shape[1] != n_assets:
        raise InvalidReturnsData(f"returns must be a matrix with {n_assets} columns")
    if values.shape[0] == 0:
        raise InvalidReturnsData("no complete rows of returns were found")
    if not np.isfinite(values).all():
        raise InvalidReturnsData("returns must be finite numbers")
    if values.min() < MIN_DAILY_RETURN or values.max() > MAX_DAILY_RETURN:
        raise InvalidReturnsData(
            f"daily returns must be decimals between {MIN_DAILY_RETURN} and {MAX_DAILY_RETURN} "
            "(0.01 = 1 %); the file looks like prices or percentages, not returns"
        )


@dataclass(frozen=True, slots=True)
class OptimizationProblem:
    returns: AssetReturns
    risk_level: RiskLevel
    max_weight: MaxWeight


@dataclass(frozen=True, slots=True)
class Weights:
    tickers: tuple[str, ...]
    values: tuple[float, ...]

    def __post_init__(self) -> None:
        if len(self.tickers) != len(self.values):
            raise ValueError("weights need exactly one value per ticker")

    @classmethod
    def from_raw(cls, tickers: tuple[str, ...], raw: NDArray[np.float64]) -> "Weights":
        """Clip solver noise below zero, then round, keeping plain Python floats."""
        cleaned = np.round(np.clip(raw, 0.0, None), WEIGHT_DECIMALS)
        return cls(tickers, tuple(float(value) for value in cleaned))

    def as_dict(self) -> dict[str, float]:
        return dict(zip(self.tickers, self.values, strict=True))


@dataclass(frozen=True, slots=True)
class PortfolioMetrics:
    expected_annual_return: float
    annual_volatility: float
    daily_cvar_95: float


@dataclass(frozen=True, slots=True)
class OptimizationResult:
    weights: Weights
    model: str
    metrics: PortfolioMetrics
