# EIA Electricity Generation ETL Pipeline

## Overview

This project implements a small ETL (Extract, Transform, Load) pipeline that downloads monthly electricity generation data from the U.S. Energy Information Administration (EIA) API, transforms it into a standardized schema, and exports the results to a CSV file.

The pipeline was designed with production-oriented engineering principles in mind, including:

* Retry handling for transient API failures
* Request timeouts
* Pagination support
* Schema validation
* Data quality handling
* Separation of concerns
* CLI-based configuration
* Structured application logging
* Automated unit testing

---

## Project Structure

```text
.
├── constants.py           # Static mappings and configuration
├── extract.py             # Data extraction logic
├── transform.py           # Data transformation logic
├── main.py                # Pipeline orchestration and CLI
├── pyproject.toml         # Project and dependency configuration
├── uv.lock                # Dependency lock file
├── README.md
└── tests
    ├── test_extract.py
    └── test_transform.py
```

---

## Architecture

The pipeline follows a simple ETL architecture:

```text
                    ┌──────────────────────┐
                    │      CLI INPUT       │
                    │                      │
                    │ --start              │
                    │ --end                │
                    │ --output             │
                    └──────────┬───────────┘
                               │
                               ▼
                    ┌──────────────────────┐
                    │       main.py        │
                    │                      │
                    │ Pipeline Orchestrator│
                    │ Logging              │
                    │ Error Handling       │
                    └──────────┬───────────┘
                               │
                               ▼
                    ┌──────────────────────┐
                    │     extract.py       │
                    │                      │
                    │ Retry Strategy       │
                    │ Pagination           │
                    │ Schema Validation    │
                    └──────────┬───────────┘
                               │
                               ▼
                    ┌──────────────────────┐
                    │      EIA API         │
                    │                      │
                    │ Monthly Generation   │
                    │ Data (Sector 99)     │
                    └──────────┬───────────┘
                               │
                               ▼
                    ┌──────────────────────┐
                    │    transform.py      │
                    │                      │
                    │ Fuel Mapping         │
                    │ Unit Conversion      │
                    │ Data Cleaning        │
                    │ Validation           │
                    └──────────┬───────────┘
                               │
                               ▼
                    ┌──────────────────────┐
                    │      CSV FILE        │
                    │                      │
                    │ generation.csv       │
                    └──────────────────────┘
```

---

## Data Flow

The pipeline performs the following operations:

### Extract

* Downloads monthly generation data from the EIA API.
* Retrieves only the `All Sectors (99)` aggregation.
* Supports pagination using the API's `total` record count.
* Implements retry logic with exponential backoff.
* Validates that the API response schema matches expectations.

### Transform

* Maps EIA fuel codes to internal fuel codes.
* Converts values from:

```text
thousand megawatthours
```

to:

```text
megawatthours (MWh)
```

* Handles missing generation values.
* Removes duplicate records.
* Produces the required output schema.

### Load

* Writes the transformed data to a CSV file.

---

## Installation

This project uses `uv` for dependency management.

Install `uv` if it is not already available:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Create a virtual environment:

```bash
uv venv
```

Activate the environment:

```bash
source .venv/bin/activate
```

Install project dependencies:

```bash
uv sync
```

---

## Configuration

Create a `.env` file:

```bash
EIA_API_KEY=your_api_key
```

Alternatively, export the environment variable directly:

```bash
export EIA_API_KEY=your_api_key
```

---

## Usage

Run the pipeline:

```bash
uv run python main.py \
    --start 2025-01 \
    --end 2025-12 \
    --output generation.csv
```

### Arguments

| Argument   | Description            | Example          |
| ---------- | ---------------------- | ---------------- |
| `--start`  | Start period (YYYY-MM) | `2025-01`        |
| `--end`    | End period (YYYY-MM)   | `2025-12`        |
| `--output` | Output CSV path        | `generation.csv` |

---

## Running Tests

The project includes unit tests for extraction and transformation logic.

Run all tests:

```bash
uv run pytest
```

Run a specific test module:

```bash
uv run pytest tests/test_transform.py
```

---

## Output Schema

| Column                  | Description                      |
| ----------------------- | -------------------------------- |
| `DATETIME_LOCAL`        | First day of the reporting month |
| `SUBNATIONAL_AREA_CODE` | US state abbreviation            |
| `FUEL_CODE_INTERNAL`    | Internal fuel mapping            |
| `GENERATION_MWH`        | Electricity generation in MWh    |

Example:

```csv
DATETIME_LOCAL,SUBNATIONAL_AREA_CODE,FUEL_CODE_INTERNAL,GENERATION_MWH
2025-01-01T00:00:00,AK,COAL_UNKNOWN,65628.18
2025-01-01T00:00:00,AK,GAS_UNKNOWN,219242.16
```

---

## Engineering Considerations

The implementation includes several production-oriented considerations.

### Reliability

* HTTP retries with exponential backoff
* Request timeouts
* Pagination support
* API error handling

### Data Quality

* API schema validation
* Fuel code validation
* Null value handling
* Duplicate removal

### Separation of Concerns

* `extract.py` handles data extraction
* `transform.py` handles data transformation
* `main.py` handles orchestration and logging

### Error Handling

* Domain modules raise exceptions
* Logging occurs at the application boundary (`main.py`)
* Pipeline failures are surfaced clearly to the user

### Testing

* Unit tests for extraction logic
* Unit tests for transformation logic
* Validation of fuel mapping
* Validation of unit conversion
* Validation of duplicate handling

---

## Assumptions

* The pipeline uses EIA `sectorid=99` ("All Sectors"), which matches the provided sample dataset.
* Generation values returned by the API are expressed in **thousand megawatthours** and are converted to **megawatthours (MWh)**.
* Missing generation values are treated as missing observations rather than pipeline failures.
* The pipeline is designed for historical monthly data extraction and therefore does not implement incremental loading or watermarking strategies.

---

## Notes

During development, several assumptions were validated against the live EIA API:

* Initially, generation values were assumed to always be non-negative. Testing against the live API revealed legitimate negative generation values for certain fuel types due to corrections and accounting methodologies. This validation rule was subsequently removed to preserve source system semantics.
* The sample output dataset was discovered to use `sectorid=99` ("All Sectors") rather than the default utility sector.
* The EIA API reports generation in **thousand megawatthours**, requiring conversion to **megawatthours** to match the expected output schema.

These findings reinforced the importance of validating assumptions against actual source data rather than relying solely on domain intuition.

---

## Future Improvements

Potential enhancements for a production deployment include:

* Parallel state extraction
* Checkpointing and resumability
* Data quality reporting
* Containerization
* Workflow orchestration (e.g., Airflow)
* Cloud object storage support
* Export to Parquet
* CI/CD integration
* Integration testing against a mocked EIA API
