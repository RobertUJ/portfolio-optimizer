"""Domain exceptions. Each business error carries a stable code the API exposes."""

from typing import ClassVar


class DomainError(Exception):
    code: ClassVar[str]


class InvalidRiskLevel(DomainError):
    code = "INVALID_RISK_LEVEL"


class InvalidMaxWeight(DomainError):
    code = "INVALID_MAX_WEIGHT"


class UnknownModel(DomainError):
    code = "UNKNOWN_MODEL"


class InvalidReturnsData(DomainError):
    code = "INVALID_RETURNS_DATA"


class InsufficientObservations(DomainError):
    code = "INSUFFICIENT_OBSERVATIONS"


class InfeasibleConstraints(DomainError):
    code = "INFEASIBLE_CONSTRAINTS"


class InfeasiblePortfolio(DomainError):
    code = "INFEASIBLE_PORTFOLIO"


class OptimizationFailed(Exception):
    """Technical failure of the solver: not the client's fault, so it is not a DomainError."""

    code: ClassVar[str] = "OPTIMIZATION_FAILED"
