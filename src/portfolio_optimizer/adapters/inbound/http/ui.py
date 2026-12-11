"""HTML adapter over the same use case: a form that posts with htmx and shows the result."""

from pathlib import Path
from typing import Annotated, Final

from fastapi import APIRouter, Depends, Form, Request, Response, UploadFile
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from portfolio_optimizer.adapters.inbound.http.uploads import read_upload
from portfolio_optimizer.application.optimize_portfolio import (
    OptimizePortfolio,
    OptimizePortfolioCommand,
)
from portfolio_optimizer.bootstrap import DEFAULT_MODEL, get_use_case

HERE = Path(__file__).resolve().parent
STATIC_DIRECTORY: Final = HERE / "static"
TEMPLATES: Final = Jinja2Templates(directory=HERE / "templates")
MODEL_LABELS: Final = {"markowitz": "Markowitz", "cvar": "CVaR"}

router = APIRouter()


@router.get("/", response_class=HTMLResponse, include_in_schema=False)
def index(
    request: Request, use_case: Annotated[OptimizePortfolio, Depends(get_use_case)]
) -> Response:
    context = {"models": use_case.models, "labels": MODEL_LABELS, "default_model": DEFAULT_MODEL}
    return TEMPLATES.TemplateResponse(request, "index.html", context)


@router.post("/ui/optimize", response_class=HTMLResponse, include_in_schema=False)
def optimize(
    request: Request,
    file: UploadFile,
    risk_level: Annotated[float, Form()],
    max_weight: Annotated[float, Form()],
    use_case: Annotated[OptimizePortfolio, Depends(get_use_case)],
    model: Annotated[str, Form()] = DEFAULT_MODEL,
) -> Response:
    command = OptimizePortfolioCommand(read_upload(file), risk_level, max_weight, model)
    result = use_case.execute(command)
    rows = sorted(result.weights.as_dict().items(), key=lambda row: row[1], reverse=True)
    context = {
        "result": result,
        "rows": rows,
        "top": rows[0][1],
        "label": MODEL_LABELS.get(result.model, result.model),
    }
    return TEMPLATES.TemplateResponse(request, "_result.html", context)


def render_error(request: Request, status_code: int, message: str) -> Response:
    """htmx 4 swaps error responses too, so the fragment keeps the real status code."""
    return TEMPLATES.TemplateResponse(
        request, "_error.html", {"message": message}, status_code=status_code
    )
