import re

import pandas as pd

from constants import (
    FUEL_MAPPING,
    AREA_CODES,
)


_THOUSAND_MWH_TO_MWH = 1000

_MONTHLY_PERIOD = re.compile(r"^\d{4}-\d{2}$")

_REQUIRED_COLUMNS = {
    "period",
    "location",
    "fueltypeid",
    "generation",
}

_OUTPUT_COLUMNS = [
    "DATETIME_LOCAL",
    "SUBNATIONAL_AREA_CODE",
    "FUEL_CODE_INTERNAL",
    "GENERATION_MWH",
]


def transform_data(
    raw_records: list[dict[str, str | None]],
) -> pd.DataFrame:
    """
    Transform EIA API records into the required
    output schema.

    Output columns:
        DATETIME_LOCAL, SUBNATIONAL_AREA_CODE,
        FUEL_CODE_INTERNAL, GENERATION_MWH
    """
    if not raw_records:
        return pd.DataFrame(columns=_OUTPUT_COLUMNS)

    df = (
        pd.DataFrame(raw_records)
        .drop_duplicates()
    )

    missing_columns = (
        _REQUIRED_COLUMNS
        - set(df.columns)
    )
    if missing_columns:
        raise ValueError(
            "Missing expected columns: "
            f"{sorted(missing_columns)}"
        )

    df = df[df["location"].isin(AREA_CODES)]

    if df.empty:
        raise ValueError(
            "No state-level rows remained after "
            "filtering; check the extraction query "
            "and location codes."
        )

    bad_periods = (
        df.loc[
            ~df["period"]
            .fillna("")
            .str.match(_MONTHLY_PERIOD),
            "period",
        ]
        .unique()
    )
    if len(bad_periods):
        raise ValueError(
            "Expected monthly 'YYYY-MM' periods, got: "
            f"{sorted(map(str, bad_periods))}"
        )

    unknown_fuels = (
        set(df["fueltypeid"])
        - set(FUEL_MAPPING)
    )
    if unknown_fuels:
        raise ValueError(
            "Unknown fuel types: "
            f"{sorted(str(f) for f in unknown_fuels)}"
        )

    df["FUEL_CODE_INTERNAL"] = (
        df["fueltypeid"]
        .map(FUEL_MAPPING)
    )

    df["GENERATION_MWH"] = (
        pd.to_numeric(
            df["generation"],
            errors="coerce",
        )
        .fillna(0)
        * _THOUSAND_MWH_TO_MWH
    )

    df["DATETIME_LOCAL"] = (
        df["period"]
        + "-01T00:00:00"
    )

    df["SUBNATIONAL_AREA_CODE"] = (
        df["location"]
    )

    # Aggregate source fuel types that map to the same
    # internal fuel code.
    df = (
        df.groupby(
            [
                "DATETIME_LOCAL",
                "SUBNATIONAL_AREA_CODE",
                "FUEL_CODE_INTERNAL",
            ],
            as_index=False,
        )[["GENERATION_MWH"]]
        .sum()
    )

    df = df[_OUTPUT_COLUMNS]

    df = (
        df.sort_values(
            by=[
                "DATETIME_LOCAL",
                "SUBNATIONAL_AREA_CODE",
                "FUEL_CODE_INTERNAL",
            ]
        )
        .reset_index(drop=True)
    )

    return df