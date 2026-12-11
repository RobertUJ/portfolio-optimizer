import pytest
from fastapi.testclient import TestClient
from httpx2 import Response

from portfolio_optimizer.adapters.inbound.http.app import create_app
from portfolio_optimizer.application.optimize_portfolio import OptimizePortfolioCommand
from portfolio_optimizer.bootstrap import get_use_case
from portfolio_optimizer.domain.errors import OptimizationFailed
from portfolio_optimizer.domain.model import OptimizationResult
from tests.support import GOLDEN_MARKOWITZ


@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app())


def post(client: TestClient, content: bytes, **fields: str) -> Response:
    return client.post(
        "/optimize-portfolio", files={"file": ("returns.csv", content, "text/csv")}, data=fields
    )


def test_challenge_curl_equivalent(client: TestClient, sample_csv_bytes: bytes) -> None:
    response = post(client, sample_csv_bytes, risk_level="1.0", max_weight="0.15")
    body = response.json()
    assert response.status_code == 200
    assert set(body) == {"optimal_portfolio"}
    assert list(body["optimal_portfolio"]) == list(GOLDEN_MARKOWITZ)  # all 12, in CSV order
    assert body["optimal_portfolio"] == pytest.approx(GOLDEN_MARKOWITZ, abs=1e-4)


def test_cvar_model_can_be_selected(client: TestClient, sample_csv_bytes: bytes) -> None:
    response = post(client, sample_csv_bytes, risk_level="0.025", max_weight="0.15", model="cvar")
    assert response.status_code == 200
    assert sum(response.json()["optimal_portfolio"].values()) == pytest.approx(1.0, abs=1e-4)


@pytest.mark.parametrize(
    ("fields", "code"),
    [
        ({"max_weight": "0.15"}, "INVALID_REQUEST"),  # risk_level is missing
        ({"risk_level": "abc", "max_weight": "0.15"}, "INVALID_REQUEST"),
        ({"risk_level": "0", "max_weight": "0.15"}, "INVALID_RISK_LEVEL"),
        ({"risk_level": "nan", "max_weight": "0.15"}, "INVALID_RISK_LEVEL"),
        ({"risk_level": "1.0", "max_weight": "1.5"}, "INVALID_MAX_WEIGHT"),
        ({"risk_level": "1.0", "max_weight": "0.15", "model": "nope"}, "UNKNOWN_MODEL"),
        ({"risk_level": "1.0", "max_weight": "0.05"}, "INFEASIBLE_CONSTRAINTS"),
        ({"risk_level": "0.047", "max_weight": "0.15"}, "INFEASIBLE_PORTFOLIO"),
    ],
)
def test_business_errors_are_422_with_a_code(
    client: TestClient, sample_csv_bytes: bytes, fields: dict[str, str], code: str
) -> None:
    response = post(client, sample_csv_bytes, **fields)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == code
    assert response.json()["error"]["message"]
    assert set(response.json()) == {"error"}


def test_unreadable_file_is_422(client: TestClient) -> None:
    response = post(client, b"\x89PNG\r\n\x1a\n", risk_level="1.0", max_weight="0.15")
    assert (response.status_code, response.json()["error"]["code"]) == (
        422,
        "INVALID_RETURNS_DATA",
    )


def test_too_few_rows_is_422(client: TestClient, sample_csv_bytes: bytes) -> None:
    short = b"\n".join(sample_csv_bytes.splitlines()[:12])
    response = post(client, short, risk_level="1.0", max_weight="0.15")
    assert (response.status_code, response.json()["error"]["code"]) == (
        422,
        "INSUFFICIENT_OBSERVATIONS",
    )


def test_missing_file_is_422(client: TestClient) -> None:
    response = client.post("/optimize-portfolio", data={"risk_level": "1.0", "max_weight": "0.15"})
    assert (response.status_code, response.json()["error"]["code"]) == (422, "INVALID_REQUEST")


def test_file_over_four_megabytes_is_413(client: TestClient) -> None:
    response = post(client, b"x" * (4 * 1024 * 1024 + 1), risk_level="1.0", max_weight="0.15")
    assert (response.status_code, response.json()["error"]["code"]) == (413, "FILE_TOO_LARGE")


def test_solver_failure_is_500(sample_csv_bytes: bytes) -> None:
    class Failing:
        models = ("markowitz",)

        def execute(self, command: OptimizePortfolioCommand) -> OptimizationResult:
            raise OptimizationFailed("solver exploded")

    app = create_app()
    app.dependency_overrides[get_use_case] = Failing
    response = post(TestClient(app), sample_csv_bytes, risk_level="1.0", max_weight="0.15")
    assert (response.status_code, response.json()["error"]["code"]) == (500, "OPTIMIZATION_FAILED")


def test_health(client: TestClient) -> None:
    response = client.get("/health")
    assert (response.status_code, response.json()) == (200, {"status": "ok"})


def test_unknown_route_uses_the_error_format(client: TestClient) -> None:
    response = client.get("/nope")
    assert (response.status_code, response.json()["error"]["code"]) == (404, "HTTP_ERROR")


@pytest.mark.parametrize("value", ["1e307", "101.25"])  # overflow, and prices instead of returns
def test_implausible_returns_are_422(client: TestClient, value: str) -> None:
    rows = "".join(f"2024-01-{d:02d},{value},0.001\n" for d in range(1, 31))
    response = post(client, (",A,B\n" + rows).encode(), risk_level="1.0", max_weight="1.0")
    assert (response.status_code, response.json()["error"]["code"]) == (
        422,
        "INVALID_RETURNS_DATA",
    )


def test_unexpected_errors_keep_the_error_format(sample_csv_bytes: bytes) -> None:
    class Broken:
        models = ("markowitz",)

        def execute(self, command: OptimizePortfolioCommand) -> OptimizationResult:
            raise ValueError("boom")

    app = create_app()
    app.dependency_overrides[get_use_case] = Broken
    client = TestClient(app, raise_server_exceptions=False)
    response = post(client, sample_csv_bytes, risk_level="1.0", max_weight="0.15")
    assert (response.status_code, response.json()["error"]["code"]) == (500, "INTERNAL_ERROR")
    assert "boom" not in response.text
    ui = client.post(
        "/ui/optimize",
        files={"file": ("r.csv", sample_csv_bytes, "text/csv")},
        data={"risk_level": "1.0", "max_weight": "0.15"},
    )
    assert ui.status_code == 500 and 'role="alert"' in ui.text
