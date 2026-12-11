import pytest

from portfolio_optimizer.domain.errors import (
    DomainError,
    InfeasibleConstraints,
    InfeasiblePortfolio,
    InsufficientObservations,
    InvalidMaxWeight,
    InvalidReturnsData,
    InvalidRiskLevel,
    OptimizationFailed,
    UnknownModel,
)


@pytest.mark.parametrize(
    ("error", "code"),
    [
        (InvalidRiskLevel, "INVALID_RISK_LEVEL"),
        (InvalidMaxWeight, "INVALID_MAX_WEIGHT"),
        (UnknownModel, "UNKNOWN_MODEL"),
        (InvalidReturnsData, "INVALID_RETURNS_DATA"),
        (InsufficientObservations, "INSUFFICIENT_OBSERVATIONS"),
        (InfeasibleConstraints, "INFEASIBLE_CONSTRAINTS"),
        (InfeasiblePortfolio, "INFEASIBLE_PORTFOLIO"),
    ],
)
def test_domain_errors_carry_their_code(error: type[DomainError], code: str) -> None:
    assert error.code == code
    assert str(error("why")) == "why"


def test_optimization_failed_is_not_a_domain_error() -> None:
    assert not issubclass(OptimizationFailed, DomainError)
    assert OptimizationFailed.code == "OPTIMIZATION_FAILED"
