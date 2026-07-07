import pytest

from transform import transform_data


def test_transform_record():
    raw: list[dict[str, str | None]] = [
        {
            "period": "2026-06",
            "location": "TX",
            "fueltypeid": "COW",
            "generation": "76.23451",
        }
    ]

    df = transform_data(raw)

    assert len(df) == 1

    record = df.iloc[0]

    assert (
        record["DATETIME_LOCAL"]
        == "2026-06-01T00:00:00"
    )

    assert (
        record["SUBNATIONAL_AREA_CODE"]
        == "TX"
    )

    assert (
        record["FUEL_CODE_INTERNAL"]
        == "COAL_UNKNOWN"
    )

    assert (
        record["GENERATION_MWH"]
        == 76234.51
    )


def test_null_generation_becomes_zero():
    raw: list[dict[str, str | None]] = [
        {
            "period": "2025-01",
            "location": "AK",
            "fueltypeid": "WND",
            "generation": None,
        }
    ]

    df = transform_data(raw)

    assert (
        df.iloc[0]["GENERATION_MWH"]
        == 0
    )


def test_unknown_fuel_raises():
    raw: list[dict[str, str | None]] = [
        {
            "period": "2025-01",
            "location": "AK",
            "fueltypeid": "INVALID",
            "generation": "100",
        }
    ]

    with pytest.raises(ValueError):
        transform_data(raw)


def test_duplicates_removed():
    record: dict[str, str | None] = {
        "period": "2025-01",
        "location": "AK",
        "fueltypeid": "COW",
        "generation": "65.62818",
    }

    df = transform_data(
        [record, record]
    )

    assert len(df) == 1


def test_distinct_fuels_collapsing_to_same_code_are_summed():
    # SPV and DPV are different source fuels that BOTH map
    # to SOLAR_PV.
    raw: list[dict[str, str | None]] = [
        {
            "period": "2026-06",
            "location": "TX",
            "fueltypeid": "SPV",
            "generation": "1.0",
        },
        {
            "period": "2026-06",
            "location": "TX",
            "fueltypeid": "DPV",
            "generation": "2.0",
        },
    ]

    df = transform_data(raw)

    assert len(df) == 1

    record = df.iloc[0]

    assert (
        record["FUEL_CODE_INTERNAL"]
        == "SOLAR_PV"
    )

    assert (
        record["GENERATION_MWH"]
        == 3000.0
    )


def test_same_key_generation_is_summed():
    # Two non-identical rows sharing the full grouping key
    # must sum, not deduplicate (drop_duplicates only kills
    # exact dupes).
    raw: list[dict[str, str | None]] = [
        {
            "period": "2026-06",
            "location": "TX",
            "fueltypeid": "COW",
            "generation": "10",
        },
        {
            "period": "2026-06",
            "location": "TX",
            "fueltypeid": "COW",
            "generation": "20",
        },
    ]

    df = transform_data(raw)

    assert len(df) == 1

    assert (
        df.iloc[0]["GENERATION_MWH"]
        == 30000.0
    )


# --- Coercion beyond None ---

def test_non_numeric_generation_becomes_zero():
    # Existing suite covers None; a malformed non-null string
    # is a different code path through to_numeric(coerce).
    raw: list[dict[str, str | None]] = [
        {
            "period": "2025-01",
            "location": "AK",
            "fueltypeid": "COW",
            "generation": "N/A",
        }
    ]

    df = transform_data(raw)

    assert (
        df.iloc[0]["GENERATION_MWH"]
        == 0
    )


# --- Multi-row shape, ordering, and schema ---

def test_output_is_sorted_and_schema_is_stable():
    raw: list[dict[str, str | None]] = [
        {
            "period": "2026-06",
            "location": "TX",
            "fueltypeid": "NG",
            "generation": "1",
        },
        {
            "period": "2026-06",
            "location": "TX",
            "fueltypeid": "COW",
            "generation": "3",
        },
        {
            "period": "2026-06",
            "location": "CA",
            "fueltypeid": "COW",
            "generation": "2",
        },
    ]

    df = transform_data(raw)

    assert list(df.columns) == [
        "DATETIME_LOCAL",
        "SUBNATIONAL_AREA_CODE",
        "FUEL_CODE_INTERNAL",
        "GENERATION_MWH",
    ]

    # Sorted by datetime, then area (CA < TX), then fuel.
    assert (
        list(df["SUBNATIONAL_AREA_CODE"])
        == ["CA", "TX", "TX"]
    )

    assert (
        list(df["FUEL_CODE_INTERNAL"])
        == ["COAL_UNKNOWN", "COAL_UNKNOWN", "GAS_UNKNOWN"]
    )