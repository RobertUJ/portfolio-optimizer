import pytest
from fastapi.testclient import TestClient
from httpx2 import Response

from portfolio_optimizer.adapters.inbound.http.app import create_app
from portfolio_optimizer.bootstrap import get_use_case


@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app())


def post_ui(client: TestClient, content: bytes, **fields: str) -> Response:
    return client.post(
        "/ui/optimize", files={"file": ("returns.csv", content, "text/csv")}, data=fields
    )


def test_page_has_an_accessible_htmx_form(client: TestClient) -> None:
    response = client.get("/")
    html = response.text
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert 'hx-post="/ui/optimize"' in html and 'hx-encoding="multipart/form-data"' in html
    for name in ("file", "risk_level", "max_weight", "model"):
        assert f'name="{name}"' in html and f'for="{name}"' in html
    assert '<option value="markowitz"' in html and '<option value="cvar"' in html
    assert 'aria-live="polite"' in html and '<html lang="es"' in html
    assert "/static/htmx.min.js" in html


def test_page_ships_htmx_4(client: TestClient) -> None:
    assert 'version="4.' in client.get("/static/htmx.min.js").text


def test_static_assets_are_served(client: TestClient) -> None:
    assert client.get("/static/htmx.min.js").status_code == 200
    assert client.get("/static/styles.css").status_code == 200


def test_result_fragment_shows_metrics_and_sorted_weights(
    client: TestClient, sample_csv_bytes: bytes
) -> None:
    html = post_ui(
        client, sample_csv_bytes, risk_level="1.0", max_weight="0.15", model="markowitz"
    ).text
    assert "<table" in html and "<th" in html
    for label in ("Retorno esperado anual", "Volatilidad anual", "CVaR diario 95 %"):
        assert label in html
    assert "15.00 %" in html and "10.00 %" in html
    assert html.index("FTEC US Equity") < html.index("SPY US Equity") < html.index("BIL US Equity")
    assert "<html" not in html  # it is a fragment


def test_business_error_is_a_fragment_with_its_real_status(
    client: TestClient, sample_csv_bytes: bytes
) -> None:
    response = post_ui(
        client, sample_csv_bytes, risk_level="1.0", max_weight="0.05", model="markowitz"
    )
    assert response.status_code == 422  # htmx 4 swaps 4xx responses
    assert 'role="alert"' in response.text and "<table" not in response.text


def test_tickers_are_html_escaped(client: TestClient) -> None:
    rows = "".join(f"2024-01-{d:02d},{0.001 * d},{-0.001 * d}\n" for d in range(1, 31))
    content = (",<b>x</b>,B\n" + rows).encode()
    html = post_ui(client, content, risk_level="10", max_weight="1.0", model="markowitz").text
    assert "&lt;b&gt;x&lt;/b&gt;" in html and "<b>x</b>" not in html


def test_a_new_model_shows_up_without_touching_the_routes() -> None:
    class Extended:
        models = ("markowitz", "cvar", "equal")

    app = create_app()
    app.dependency_overrides[get_use_case] = Extended
    assert '<option value="equal"' in TestClient(app).get("/").text
