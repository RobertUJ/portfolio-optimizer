from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from portfolio_optimizer.domain.model import AssetReturns

SAMPLE_CSV = Path(__file__).resolve().parent.parent / "data" / "returns.csv"


@pytest.fixture
def two_asset_returns() -> AssetReturns:
    """Two uncorrelated assets: annual variances 0.0756 and 0.0336."""
    a = [0.02, -0.01, 0.02, -0.01]
    b = [0.012, 0.012, -0.008, -0.008]
    return AssetReturns(("A", "B"), np.column_stack([a, b]))


@pytest.fixture(scope="session")
def sample_csv_bytes() -> bytes:
    return SAMPLE_CSV.read_bytes()


@pytest.fixture(scope="session")
def sample_returns() -> AssetReturns:
    frame = pd.read_csv(SAMPLE_CSV, index_col=0).dropna(how="any")
    return AssetReturns(tuple(str(c) for c in frame.columns), frame.to_numpy(dtype=np.float64))
