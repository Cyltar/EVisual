from dataclasses import dataclass

import pandas as pd

from .transform import normalize


@dataclass
class Batch:
    facts: pd.DataFrame
    rejected: pd.DataFrame
    counts: dict
    errors: list[str]


def validate(frames, resources):
    data = pd.concat([normalize(f, r) for f, r in zip(frames, resources, strict=True)],
                     ignore_index=True)
    reason = pd.Series("", index=data.index)
    reason[data.powertrain.isna()] = "unknown_engine"
    reason[data.transaction_type.isna()] = "unknown_transaction"
    reason[data.make.eq("")] = "missing_make"
    reason[data.request_date.isna()] = "invalid_date"
    rejected = data.loc[reason.ne(""), ["resource_id", "source_row"]].copy()
    rejected["reason"] = reason.loc[rejected.index]
    outside = reason.eq("") & (
        ~data.request_date.between("2022-01-01", "2024-12-31")
        | data.powertrain.eq("FCEV")
        | data.transaction_type.ne("Purchase")
    )
    facts = data.loc[reason.eq("") & ~outside].drop(columns="transaction_type")
    counts = dict(inputs=len(data), rejected=len(rejected), outside=int(outside.sum()),
                  purchases=len(facts), makes=facts.make.nunique(),
                  months=facts.request_date.dt.to_period("M").nunique())
    errors = []
    if counts["months"] != 36 or len(facts) < 100000:
        errors.append("Incomplete purchase coverage")
    if facts.duplicated(["resource_id", "source_row"]).any():
        errors.append("Duplicate source keys")
    if len(data) != len(facts) + len(rejected) + counts["outside"]:
        errors.append("Unbalanced input")
    for key, target in [("purchases", 300000), ("makes", 24)]:
        counts[key + "_shortfall"] = max(0, target - counts[key])
    return Batch(facts, rejected, counts, errors)
