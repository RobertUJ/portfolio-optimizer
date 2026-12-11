"""FastAPI application. Uvicorn target: portfolio_optimizer.adapters.inbound.http.app:app"""

import logging
import sys

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from portfolio_optimizer.adapters.inbound.http import api, ui
from portfolio_optimizer.adapters.inbound.http.errors import register_error_handlers


def _configure_logging() -> None:
    """Uvicorn only configures its own loggers; without this our JSON lines never reach stdout."""
    logger = logging.getLogger("portfolio_optimizer")
    logger.setLevel(logging.INFO)
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(logging.Formatter("%(message)s"))
        logger.addHandler(handler)


def create_app() -> FastAPI:
    _configure_logging()
    app = FastAPI(
        title="Portfolio Optimizer",
        description="Optimal long-only portfolios from daily returns (Markowitz or CVaR).",
        version="0.1.0",
    )
    register_error_handlers(app)
    app.include_router(api.router)
    app.include_router(ui.router)
    app.mount("/static", StaticFiles(directory=ui.STATIC_DIRECTORY), name="static")
    return app


app = create_app()
