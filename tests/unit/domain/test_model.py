import math

import numpy as np
import pytest
from numpy.typing import NDArray

from portfolio_optimizer.domain.errors import InvalidMaxWeight, InvalidReturnsData, InvalidRiskLevel
from portfolio_optimizer.domain.model import AssetReturns, MaxWeight, RiskLevel, Weights


@pytest.mark.parametrize("value", [0.0, -0.1, math.nan, math.inf])
def test_risk_level_rejects(value: float) -> None:
    with pytest.raises(InvalidRiskLevel):
        RiskLevel(value)


@pytest.mark.parametrize("value", [1e-9, 0.15, 1e9])
def test_risk_level_accepts(value: float) -> None:
    assert RiskLevel(value).value == value


@pytest.mark.parametrize("value", [0.0, -0.1, 1.0000001, math.nan, math.inf])
def test_max_weight_rejects(value: float) -> None:
    with pytest.raises(InvalidMaxWeight):
        MaxWeight(value)


@pytest.mark.parametrize("value", [1e-9, 0.15, 1.0])
def test_max_weight_accepts(value: float) -> None:
    assert MaxWeight(value).value == value


@pytest.mark.parametrize(
    ("tickers", "values"),
    [
        (("A",), np.zeros((3, 1))),  # fewer than 2 assets
        (("A", "A"), np.zeros((3, 2))),  # repeated tickers
        (("A", ""), np.zeros((3, 2))),  # empty ticker
        (("A", "B"), np.zeros((0, 2))),  # no rows
        (("A", "B"), np.zeros((3, 3))),  # columns do not match tickers
        (("A", "B"), np.zeros(6)),  # not a matrix
        (("A", "B"), np.array([[0.1, np.nan]])),  # NaN
        (("A", "B"), np.array([[0.1, np.inf]])),  # infinite
    ],
)
def test_asset_returns_rejects(tickers: tuple[str, ...], values: NDArray[np.float64]) -> None:
    with pytest.raises(InvalidReturnsData):
        AssetReturns(tickers, values)


def test_asset_returns_exposes_shape() -> None:
    returns = AssetReturns(("A", "B"), np.zeros((5, 2)))
    assert (returns.n_observations, returns.n_assets) == (5, 2)


def test_weights_from_raw_clips_negatives_and_rounds_to_six_decimals() -> None:
    weights = Weights.from_raw(("A", "B"), np.array([-1e-9, 0.12345649]))
    assert weights.values == (0.0, 0.123456)
    assert weights.as_dict() == {"A": 0.0, "B": 0.123456}
    assert list(weights.as_dict()) == ["A", "B"]


def test_weights_requires_one_value_per_ticker() -> None:
    with pytest.raises(ValueError):
        Weights(("A", "B"), (1.0,))


@pytest.mark.parametrize("value", [-1.0000001, 10.0000001, 1e12, 1e307])
def test_asset_returns_rejects_implausible_daily_returns(value: float) -> None:
    with pytest.raises(InvalidReturnsData, match="prices"):
        AssetReturns(("A", "B"), np.array([[0.01, value], [0.02, 0.01]]))


@pytest.mark.parametrize("value", [-1.0, 10.0])
def test_asset_returns_accepts_extreme_but_possible_returns(value: float) -> None:
    assert AssetReturns(("A", "B"), np.array([[0.01, value]])).n_assets == 2
