import pytest

from portfolio_optimizer.adapters.outbound.csv_reader import PandasCsvReturnsReader
from portfolio_optimizer.domain.errors import InvalidReturnsData
from portfolio_optimizer.domain.model import AssetReturns

SMALL = b",A,B\n2024-01-01,0.01,0.02\n2024-01-02,,0.01\n2024-01-03,0.03,-0.01\n"


def read(content: bytes) -> AssetReturns:
    return PandasCsvReturnsReader().read(content)


def test_reads_the_challenge_file(sample_csv_bytes: bytes) -> None:
    returns = read(sample_csv_bytes)
    assert (returns.n_assets, returns.n_observations) == (12, 501)
    assert returns.tickers[0] == "SPY US Equity"
    assert returns.tickers[-1] == "CEMB US Equity"


def test_drops_rows_with_a_missing_value() -> None:
    returns = read(SMALL)
    assert returns.tickers == ("A", "B")
    assert returns.values.tolist() == [[0.01, 0.02], [0.03, -0.01]]


def test_excel_export_reads_the_same() -> None:
    excel = b"\xef\xbb\xbf" + SMALL.replace(b"\n", b"\r\n")
    assert read(excel).tickers == ("A", "B")
    assert read(excel).values.tolist() == read(SMALL).values.tolist()


@pytest.mark.parametrize("marker", [b"NaN", b"#N/A", b"NA"])
def test_missing_markers_drop_the_row(marker: bytes) -> None:
    content = (
        b",A,B\n2024-01-01,0.01,0.02\n2024-01-02," + marker + b",0.01\n2024-01-03,0.03,-0.01\n"
    )
    assert read(content).n_observations == 2


@pytest.mark.parametrize(
    "content",
    [
        b"",  # empty
        b"\x89PNG\r\n\x1a\n\x00\xff\xfe\x00",  # binary
        b"PK\x03\x04\x14\x00\x06\x00\x08\x00",  # .xlsx
        b",A,B\n",  # header only
        b",A\n2024-01-01,0.01\n",  # a single asset
        b",A,A\n2024-01-01,0.01,0.02\n",  # repeated tickers
        b",A,\n2024-01-01,0.01,0.02\n",  # empty ticker
        b",A,B\n2024-01-01,abc,0.02\n",  # text
        b",A,B\n2024-01-01,inf,0.02\n",  # not finite
        b",A,B\n2024-01-01,,0.02\n2024-01-02,0.01,\n",  # no row left
        b";A;B\n2024-01-01;0.01;0.02\n",  # another separator
        b",A,B\n2024-01-01,0.01,0.02,0.03,0.04\n",  # more values than tickers
        b"," + b"x" * 200_000 + b",B\n2024-01-01,0.01,0.02\n",  # header field over the csv limit
    ],
)
def test_rejects_invalid_files(content: bytes) -> None:
    with pytest.raises(InvalidReturnsData):
        read(content)
