from argparse import Namespace, ArgumentParser, ArgumentTypeError
from datetime import datetime
import logging
import os
import sys

from dotenv import load_dotenv

from extract import extract_data
from transform import transform_data


load_dotenv()

def configure_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format=(
            "%(asctime)s "
            "%(levelname)s "
            "%(message)s"
        ),
        handlers=[
            logging.StreamHandler(
                sys.stdout
            ),
        ],
    )

def parse_period(value: str) -> str:
    try:
        datetime.strptime(value, "%Y-%m")
    except ValueError as exc:
        raise ArgumentTypeError(
            f"{value} is not a valid YYYY-MM date."
        ) from exc

    return value

def validate_args(args: Namespace) -> None:
    start = datetime.strptime(args.start, "%Y-%m")
    end = datetime.strptime(args.end, "%Y-%m")

    if start > end:
        raise ValueError(
            "Start period cannot "
            "be after end period."
        )

def parse_args() -> Namespace:
    parser = ArgumentParser(
        description=(
            "Download and transform "
            "EIA electricity generation data."
        )
    )

    parser.add_argument(
        "--start",
        required=True,
        type=parse_period,
        help="Start period (YYYY-MM)",
    )

    parser.add_argument(
        "--end",
        required=True,
        type=parse_period,
        help="End period (YYYY-MM)",
    )

    parser.add_argument(
        "--output",
        required=False,
        default="output.csv",
        help="Output CSV file path",
    )

    return parser.parse_args()


def main() -> None:
    configure_logging()

    logger = logging.getLogger(__name__)

    args = parse_args()

    validate_args(args)

    api_key = os.getenv("EIA_API_KEY")

    if api_key is None:
        raise EnvironmentError(
            "EIA_API_KEY environment "
            "variable not set."
        )

    try:
        logger.info(
            "Starting extraction."
        )

        raw_data = extract_data(
            period_start=args.start,
            period_end=args.end,
            api_key=api_key,
        )

        logger.info(
            "Starting transformation."
        )

        df = transform_data(
            raw_data
        )

        logger.info(
            "Writing output to %s",
            args.output,
        )

        df.to_csv(
            args.output,
            index=False,
        )

        logger.info(
            "Pipeline completed "
            "successfully."
        )

    except Exception:
        logger.exception(
            "Pipeline execution failed."
        )
        raise


if __name__ == "__main__":
    main()