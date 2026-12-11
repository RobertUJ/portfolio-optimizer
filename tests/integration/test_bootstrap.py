import pytest

from portfolio_optimizer.application.optimize_portfolio import OptimizePortfolioCommand
from portfolio_optimizer.bootstrap import DEFAULT_MODEL, build_use_case
from portfolio_optimizer.domain.errors import InfeasibleConstraints, InsufficientObservations
from tests.support import GOLDEN_MARKOWITZ


def test_real_wiring_solves_the_challenge_example(sample_csv_bytes: bytes) -> None:
    use_case = build_use_case()
    assert use_case.models == ("markowitz", "cvar")
    result = use_case.execute(OptimizePortfolioCommand(sample_csv_bytes, 1.0, 0.15, DEFAULT_MODEL))
    assert result.weights.as_dict() == pytest.approx(GOLDEN_MARKOWITZ, abs=1e-4)
    assert result.metrics.annual_volatility == pytest.approx(0.2, abs=1e-3)


def test_real_wiring_applies_both_specifications(sample_csv_bytes: bytes) -> None:
    with pytest.raises(InfeasibleConstraints):
        build_use_case().execute(
            OptimizePortfolioCommand(sample_csv_bytes, 1.0, 0.05, DEFAULT_MODEL)
        )
    short = b"\n".join(sample_csv_bytes.splitlines()[:12])
    with pytest.raises(InsufficientObservations):
        build_use_case().execute(OptimizePortfolioCommand(short, 1.0, 0.15, DEFAULT_MODEL))
