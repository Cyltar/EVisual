import pandas as pd
import pytest

from izev.config import Resource
from izev.validate import validate

SOURCE = Resource("test", "a", (), "%Y-%m-%d")


def classify(*rows):
    return validate([pd.DataFrame(rows)], [SOURCE])


def test_aliases_boundaries_and_identical_records():
    row = ["2022-01-01", " ACHAT ", "québec", "bmw", " i4  x ", "vhr"]
    batch = classify(row, row, ["2024-12-31", "purchase", "", "mini", "", "VÉ"])
    assert batch.facts.source_row.tolist() == [2, 3, 4]
    assert batch.facts.make.tolist() == ["BMW", "BMW", "MINI"]
    assert batch.facts.model.tolist() == ["I4 X", "I4 X", "Unknown"]
    assert batch.facts.province.tolist() == ["Quebec", "Quebec", "Unknown"]
    assert batch.facts.powertrain.tolist() == ["PHEV", "PHEV", "BEV"]
    assert batch.counts["purchases"] == 3
    assert list(batch.facts) == ["resource_id", "source_row", "request_date", "province",
                                 "make", "model", "powertrain"]
    assert batch.errors == ["Incomplete purchase coverage"]


@pytest.mark.parametrize("index,value,reason", [
    (0, "2021-12-31", None), (0, "2025-01-01", None), (5, "FCEV", None),
    (0, "2024-02-30", "invalid_date"), (3, " ", "missing_make"),
    (1, "Lease", None), (1, " LOCATION ", None),
    (1, "other", "unknown_transaction"), (5, "other", "unknown_engine")
])
def test_classification(index, value, reason):
    row = ["2023-01-07", "Purchase", "Ontario", "Tesla", "Model Y", "BEV"]
    row[index] = value
    batch = classify(row)
    assert batch.facts.empty
    assert batch.counts["outside"] == int(reason is None)
    assert batch.rejected.reason.tolist() == ([reason] if reason else [])
