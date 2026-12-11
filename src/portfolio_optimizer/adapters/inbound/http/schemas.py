from pydantic import BaseModel


class OptimalPortfolioResponse(BaseModel):
    optimal_portfolio: dict[str, float]


class ErrorDetail(BaseModel):
    code: str
    message: str


class ErrorResponse(BaseModel):
    error: ErrorDetail
