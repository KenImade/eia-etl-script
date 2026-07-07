import pytest

from argparse import Namespace, ArgumentTypeError

from main import validate_args, parse_period


def test_start_after_end():
    args = Namespace(
        start="2025-12",
        end="2025-01",
        output="out.csv",
    )

    with pytest.raises(ValueError):
        validate_args(args)


def test_empty_period_args():
    args = Namespace(
        start="",
        end="",
        output="test.csv",
    )

    with pytest.raises(ValueError):
        validate_args(args)


def test_valid_args_do_not_raise():
    args = Namespace(
        start="2025-01",
        end="2025-12",
        output="out.csv",
    )

    validate_args(args)


def test_equal_start_and_end_allowed():
    args = Namespace(
        start="2025-06",
        end="2025-06",
        output="out.csv",
    )

    validate_args(args)

def test_parse_period_accepts_valid():
    assert parse_period("2025-06") == "2025-06"


def test_parse_period_rejects_bad_month():
    with pytest.raises(ArgumentTypeError):
        parse_period("2025-13")


def test_parse_period_rejects_garbage():
    with pytest.raises(ArgumentTypeError):
        parse_period("not-a-date")