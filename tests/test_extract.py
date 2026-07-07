import pytest

from unittest.mock import Mock

import requests

from constants import BASE_URL, FUEL_MAPPING
from extract import (
    get_params,
    extract_state_data,
)


def _page(fuel: str, total: str = "1") -> Mock:
    response = Mock()
    response.json.return_value = {
        "response": {
            "total": total,
            "data": [
                {
                    "period": "2025-01",
                    "location": "AK",
                    "fueltypeid": fuel,
                    "generation": "1",
                }
            ],
        }
    }
    return response


def test_extract_single_page():
    response = Mock()

    response.json.return_value = {
        "response": {
            "total": "1",
            "data": [
                {
                    "period": "2025-01",
                    "location": "AK",
                    "fueltypeid": "COW",
                    "generation": "10",
                }
            ],
        }
    }

    session = Mock()

    session.get.return_value = response

    records = extract_state_data(
        session=session,
        state="AK",
        period_start="2025-01",
        period_end="2025-01",
        api_key="fake",
    )

    assert len(records) == 1


def test_extract_pagination():
    first = Mock()
    first.json.return_value = {
        "response": {
            "total": "2",
            "data": [
                {
                    "period": "2025-01",
                    "location": "AK",
                    "fueltypeid": "COW",
                    "generation": "1",
                }
            ],
        }
    }

    second = Mock()
    second.json.return_value = {
        "response": {
            "total": "2",
            "data": [
                {
                    "period": "2025-01",
                    "location": "AK",
                    "fueltypeid": "NG",
                    "generation": "2",
                }
            ],
        }
    }

    session = Mock()
    session.get.side_effect = [
        first,
        second,
    ]

    records = extract_state_data(
        session,
        "AK",
        "2025-01",
        "2025-01",
        "fake",
    )

    assert len(records) == 2


# --- Query construction: the untested contract with EIA ---

def test_get_params_builds_expected_query():
    params = get_params(
        state="TX",
        start="2025-01",
        end="2025-03",
        api_key="secret",
    )

    assert params["frequency"] == "monthly"
    assert params["data[]"] == "generation"
    assert params["facets[location][]"] == "TX"
    assert (
        params["facets[fueltypeid][]"]
        == list(FUEL_MAPPING.keys())
    )
    assert params["facets[sectorid][]"] == "99"
    assert params["start"] == "2025-01"
    assert params["end"] == "2025-03"
    assert params["api_key"] == "secret"


def test_request_targets_base_url_with_timeout():
    session = Mock()
    session.get.return_value = _page("COW")

    extract_state_data(session, "AK", "2025-01", "2025-01", "fake")

    args, kwargs = session.get.call_args
    assert args[0] == BASE_URL
    assert kwargs["timeout"] == 30
    assert kwargs["params"]["facets[location][]"] == "AK"
    assert kwargs["params"]["offset"] == 0


def test_offset_advances_between_pages():
    session = Mock()
    session.get.side_effect = [
        _page("COW", total="2"),
        _page("NG", total="2"),
    ]

    extract_state_data(session, "AK", "2025-01", "2025-01", "fake")

    second_call = session.get.call_args_list[1]
    assert second_call.kwargs["params"]["offset"] == 5000


def test_http_error_propagates():
    response = Mock()
    response.raise_for_status.side_effect = requests.HTTPError("500")

    session = Mock()
    session.get.return_value = response

    with pytest.raises(requests.HTTPError):
        extract_state_data(session, "AK", "2025-01", "2025-01", "fake")


def test_record_missing_field_raises():
    response = Mock()
    response.json.return_value = {
        "response": {
            "total": "1",
            "data": [
                {
                    "period": "2025-01",
                    "location": "AK",
                    "generation": "10",  # no fueltypeid
                }
            ],
        }
    }

    session = Mock()
    session.get.return_value = response

    with pytest.raises(ValueError):
        extract_state_data(session, "AK", "2025-01", "2025-01", "fake")


def test_empty_response_returns_empty():
    response = Mock()
    response.json.return_value = {
        "response": {"total": "0", "data": []}
    }

    session = Mock()
    session.get.return_value = response

    records = extract_state_data(
        session, "AK", "2025-01", "2025-01", "fake"
    )

    assert records == []