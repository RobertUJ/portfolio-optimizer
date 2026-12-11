from typing import Annotated

from fastapi import APIRouter, Depends, Form, UploadFile

from portfolio_optimizer.adapters.inbound.http.schemas import OptimalPortfolioResponse
from portfolio_optimizer.adapters.inbound.http.uploads import read_upload
from portfolio_optimizer.application.optimize_portfolio import (
    OptimizePortfolio,
    OptimizePortfolioCommand,
)
from portfolio_optimizer.bootstrap import DEFAULT_MODEL, get_use_case

router = APIRouter()


# Plain def, not async def: the solver is CPU bound and would block the event loop.
@router.post("/optimize-portfolio", response_model=OptimalPortfolioResponse)
def optimize_portfolio(
    file: UploadFile,
    risk_level: Annotated[float, Form()],
    max_weight: Annotated[float, Form()],
    use_case: Annotated[OptimizePortfolio, Depends(get_use_case)],
    model: Annotated[str, Form()] = DEFAULT_MODEL,
) -> OptimalPortfolioResponse:
    command = OptimizePortfolioCommand(read_upload(file), risk_level, max_weight, model)
    result = use_case.execute(command)
    return OptimalPortfolioResponse(optimal_portfolio=result.weights.as_dict())


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
