# DuckLake on S3 and PostgreSQL

This project sets up DuckDB with DuckLake on S3 using PostgreSQL (RDS) as the metadata database. DuckLake stores metadata in PostgreSQL and actual data in Parquet format on S3.

## Setup

### Prerequisites

- Python 3.12+
- DuckDB installed (via dependencies)
- PostgreSQL database (RDS instance)
- AWS account with S3 access and write permissions

### Credentials Configuration

You need to provide credentials for both PostgreSQL and AWS. You can do this in two ways:

#### Option 1: Environment Variables (Recommended)

Set the following environment variables:

```bash
export POSTGRES_USER=your_postgres_username
export POSTGRES_PASSWORD=your_postgres_password
export AWS_ACCESS_KEY_ID=your_aws_access_key
export AWS_SECRET_ACCESS_KEY=your_aws_secret_key
export AWS_REGION=us-east-1  # Optional, defaults to us-east-1
export S3_BUCKET=s3://confessions-of-a-data-guy/ducklakemotherpluker  # Optional
export OVERRIDE_DATA_PATH=False  # Optional, set to True to override existing DATA_PATH
```

**Note:** The code will try to use AWS credential chain (environment variables or IAM roles) first, and fall back to explicit credentials if needed.

#### Option 2: Pass Credentials Directly

You can also pass credentials directly to the `setup_ducklake()` function:

```python
conn = setup_ducklake(
    postgres_host="networth.cyzjezowcawd.us-east-1.rds.amazonaws.com",
    postgres_user="your_username",
    postgres_password="your_password",
    aws_access_key_id="your_access_key",
    aws_secret_access_key="your_secret_key",
    s3_bucket="s3://confessions-of-a-data-guy/ducklakemotherpluker",
    override_data_path=False,
)
```

## Usage

### 1. Set Up DuckLake Connection

Run the main script to set up the DuckLake connection:

```bash
python main.py
```

The script will:
1. Install and load the `ducklake` and `postgres` extensions
2. Configure AWS credentials using `CREATE SECRET` (tries credential_chain first)
3. Attach your PostgreSQL database as a DuckLake with the specified S3 data path
4. Set the DuckLake as the active database

### 2. Ingest CSV Data into DuckLake

To ingest a CSV file into DuckLake:

```bash
python ingest_data_to_ducklake.py
```

This script will:
1. Set up the DuckLake connection
2. Read the CSV file from `data/202511-divvy-tripdata.csv`
3. Create a table in DuckLake directly from the CSV (DuckLake handles S3 writes automatically)
4. Run summary queries to verify the data

You can customize the ingestion by modifying the script or calling the function directly:

```python
from ingest_data_to_ducklake import ingest_csv_to_ducklake

conn = ingest_csv_to_ducklake(
    csv_path="data/your_file.csv",
    table_name="your_table_name",
    postgres_host="your-postgres-host",
    s3_bucket="s3://your-bucket/path",
)
```

## How It Works

### DuckLake Architecture

- **Metadata Storage**: PostgreSQL database stores all table schemas, snapshots, and metadata
- **Data Storage**: Actual data is stored in Parquet format on S3
- **Query Interface**: DuckDB provides SQL interface to query data seamlessly

### Key Features

- **ACID Transactions**: All metadata changes are transactional SQL operations
- **Open Formats**: Data is stored in Parquet, accessible by any tool
- **Versioning**: DuckLake supports snapshots and time travel queries
- **Automatic S3 Management**: DuckLake handles writing data files to S3 automatically

## Troubleshooting

### DATA_PATH Mismatch Error

If you see an error like:
```
DATA_PATH parameter "s3://..." does not match existing data path in the catalog "s3://..."
```

This means the PostgreSQL catalog has a different S3 path stored. The code will automatically retry with `OVERRIDE_DATA_PATH=true`, or you can set it manually:

```bash
export OVERRIDE_DATA_PATH=True
```

### S3 Write Permissions

Ensure your AWS credentials have write permissions to the S3 bucket. The code uses `CREATE SECRET` with credential_chain first, which will use:
1. AWS environment variables (`AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`)
2. IAM role credentials (if running on EC2/ECS/Lambda)
3. Explicit credentials (if credential_chain fails)

## What is DuckLake?

DuckLake is a DuckDB extension that reimagines the lakehouse architecture. Instead of complex file-based metadata systems (like Iceberg or Delta Lake), DuckLake uses a standard SQL database (PostgreSQL or DuckDB) to store all metadata. Actual data lives in open formats like Parquet on object storage (S3).

**Benefits:**
- **Reliability**: All metadata changes are ACID-compliant SQL transactions
- **Simplicity**: No more wrangling with JSON, Avro, or manifest files
- **Performance**: Metadata operations are fast and transactional
- **Open Data**: Your data is always in open formats, ready for any tool

## Project Structure

```
.
├── main.py                      # DuckLake setup and connection
├── ingest_data_to_ducklake.py   # CSV ingestion script
├── data/                        # CSV data files
│   └── 202511-divvy-tripdata.csv
├── pyproject.toml               # Dependencies
└── README.md                    # This file
```

## References

- [DuckLake Documentation](https://ducklake.select/docs/)
- [DuckDB Documentation](https://duckdb.org/docs/)
- [DuckLake GitHub](https://github.com/duckdb/ducklake)
