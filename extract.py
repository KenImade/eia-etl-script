from typing import Any

import requests
from requests import Session
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from constants import (
    BASE_URL,
    FUEL_MAPPING,
    AREA_CODES,
)


def create_session() -> Session:
    """
    Create a requests session with retry logic.
    """
    retry_strategy = Retry(
        total=5,
        connect=5,
        read=5,
        backoff_factor=2,
        status_forcelist=[
            429,
            500,
            502,
            503,
            504,
        ],
        allowed_methods=["GET"],
    )

    adapter = HTTPAdapter(
        max_retries=retry_strategy,
    )

    session = requests.Session()

    session.mount("https://", adapter)
    session.mount("http://", adapter)

    return session


def get_params(
    state: str,
    start: str,
    end: str,
    api_key: str,
    offset: int = 0,
    length: int = 5000,
) -> dict[str, Any]:
    return {
        "frequency": "monthly",
        "data[]": "generation",
        "facets[location][]": state,
        "facets[fueltypeid][]": list(
            FUEL_MAPPING.keys()
        ),
        "facets[sectorid][]": "99",
        "start": start,
        "end": end,
        "offset": offset,
        "length": length,
        "api_key": api_key,
    }


def validate_record(record: dict[str, str]) -> None:
    required_fields = {
        "period",
        "generation",
        "fueltypeid",
        "location",
    }

    missing = required_fields - record.keys()

    if missing:
        raise ValueError(
            f"Missing required fields: {missing}"
        )


def extract_state_data(
    session: Session,
    state: str,
    period_start: str,
    period_end: str,
    api_key: str,
) -> list[dict[str, str | None]]:
    print(f"Extracting data for {state}...")

    records: list[dict[str, str | None]] = []

    offset = 0
    page_size = 5000
    total = None

    while True:
        response = session.get(
            BASE_URL,
            params=get_params(
                state=state,
                start=period_start,
                end=period_end,
                api_key=api_key,
                offset=offset,
                length=page_size,
            ),
            timeout=30,
        )

        response.raise_for_status()

        payload = response.json()["response"]

        if total is None:
            total = int(payload["total"])
            print(f"{state}: {total} records available")

        batch = payload["data"]

        # Validate the schema of every record
        for record in batch:
            try:
                validate_record(record)
            except Exception:
                print(record)
                raise

        records.extend(batch)

        print(
            f"{state}: "
            f"{len(records)}/{total} records downloaded"
        )

        if len(records) >= total:
            break

        offset += page_size

    # Validate that pagination completed successfully
    if len(records) != total:
        raise RuntimeError(
            f"Incomplete extraction for {state}. "
            f"Expected {total}, got {len(records)}."
        )

    return records


def extract_data(
    period_start: str,
    period_end: str,
    api_key: str,
) -> list[dict[str, str | None]]:
    """
    Extract generation data for all US states.
    """
    session = create_session()

    all_records:list[dict[str, str | None]] = []

    for code in AREA_CODES:
        records = extract_state_data(
            session=session,
            state=code,
            period_start=period_start,
            period_end=period_end,
            api_key=api_key,
        )

        all_records.extend(records)

    print(
        f"Successfully extracted "
        f"{len(all_records)} records"
    )

    return all_records