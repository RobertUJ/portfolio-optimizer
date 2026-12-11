import json
import logging

import pytest

from portfolio_optimizer.adapters.outbound.optimizers.observed import LOGGER_NAME, ObservedOptimizer
from portfolio_optimizer.domain.errors import InfeasiblePortfolio, OptimizationFailed
from portfolio_optimizer.domain.model import AssetReturns, OptimizationProblem, Weights
from tests.support import problem


class Stub:
    def __init__(self, result: Weights | Exception) -> None:
        self.result = result

    def optimize(self, problem: OptimizationProblem) -> Weights:
        if isinstance(self.result, Exception):
            raise self.result
        return self.result


def logged(caplog: pytest.LogCaptureFixture) -> dict[str, object]:
    (record,) = [r for r in caplog.records if r.name == LOGGER_NAME]
    entry: dict[str, object] = json.loads(record.getMessage())
    return entry


def test_returns_the_inner_result_and_logs_ok(
    two_asset_returns: AssetReturns, caplog: pytest.LogCaptureFixture
) -> None:
    expected = Weights(("A", "B"), (0.5, 0.5))
    with caplog.at_level(logging.INFO, logger=LOGGER_NAME):
        result = ObservedOptimizer(Stub(expected), "markowitz").optimize(
            problem(two_asset_returns, 1.0, 1.0)
        )
    entry = logged(caplog)
    assert result is expected
    assert set(entry) == {"event", "model", "n_assets", "n_observations", "duration_ms", "outcome"}
    assert (entry["event"], entry["model"], entry["outcome"]) == (
        "portfolio_optimization",
        "markowitz",
        "ok",
    )
    assert (entry["n_assets"], entry["n_observations"]) == (2, 4)


@pytest.mark.parametrize(
    ("error", "outcome"),
    [
        (InfeasiblePortfolio("x"), "infeasible"),
        (OptimizationFailed("x"), "failed"),
        (RuntimeError("x"), "failed"),
    ],
)
def test_reraises_the_original_error_and_logs_the_outcome(
    two_asset_returns: AssetReturns,
    caplog: pytest.LogCaptureFixture,
    error: Exception,
    outcome: str,
) -> None:
    with caplog.at_level(logging.INFO, logger=LOGGER_NAME), pytest.raises(type(error)) as raised:
        ObservedOptimizer(Stub(error), "cvar").optimize(problem(two_asset_returns, 1.0, 1.0))
    assert raised.value is error
    assert logged(caplog)["outcome"] == outcome
