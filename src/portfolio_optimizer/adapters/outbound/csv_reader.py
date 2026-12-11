"""Reads the uploaded CSV of daily returns: first column is the date, the rest are tickers."""

import csv
import io

import numpy as np
import pandas as pd
from numpy.typing import NDArray

from portfolio_optimizer.domain.errors import InvalidReturnsData
from portfolio_optimizer.domain.model import AssetReturns


class PandasCsvReturnsReader:
    def read(self, content: bytes) -> AssetReturns:
        text = _decode(content)
        tickers = _header_tickers(text)
        frame = _parse(text, len(tickers))
        return AssetReturns(tickers, _numeric_values(frame, tickers))


def _decode(content: bytes) -> str:
    try:
        return content.decode("utf-8-sig")  # utf-8-sig drops the BOM Excel adds
    except UnicodeDecodeError as error:
        raise InvalidReturnsData("the file is not a UTF-8 text CSV") from error


def _header_tickers(text: str) -> tuple[str, ...]:
    """Read the header raw: pandas silently renames repeated ('A.1') and empty columns."""
    try:
        header = next(csv.reader(io.StringIO(text)), [])
    except csv.Error as error:
        raise InvalidReturnsData(f"the file is not a valid CSV: {error}") from error
    tickers = tuple(header[1:])
    if len(tickers) < 2:
        raise InvalidReturnsData("the header needs a date column followed by at least 2 tickers")
    return tickers


def _parse(text: str, n_assets: int) -> pd.DataFrame:
    try:
        frame = pd.read_csv(io.StringIO(text), index_col=0)
    except (ValueError, csv.Error) as error:  # pandas parser errors subclass ValueError
        raise InvalidReturnsData(f"the file is not a valid CSV: {error}") from error
    if frame.shape[1] != n_assets:
        raise InvalidReturnsData("every row must have one value per ticker in the header")
    complete = frame.dropna(how="any")
    if complete.empty:
        raise InvalidReturnsData("no complete rows of returns were found")
    return complete


def _numeric_values(frame: pd.DataFrame, tickers: tuple[str, ...]) -> NDArray[np.float64]:
    for ticker, dtype in zip(tickers, frame.dtypes, strict=True):
        if not pd.api.types.is_numeric_dtype(dtype) or pd.api.types.is_bool_dtype(dtype):
            raise InvalidReturnsData(f"column '{ticker}' contains values that are not numbers")
    return frame.to_numpy(dtype=np.float64)
