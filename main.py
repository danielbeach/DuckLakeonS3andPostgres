import os
import duckdb


def setup_ducklake(
    postgres_host: str,
    postgres_dbname: str = "postgres",
    postgres_user: str = None,
    postgres_password: str = None,
    s3_bucket: str = None,
    aws_access_key_id: str = None,
    aws_secret_access_key: str = None,
    aws_region: str = None,
    override_data_path: bool = False,
):
    # Get credentials from parameters or environment variables
    postgres_user = postgres_user or os.getenv("POSTGRES_USER")
    postgres_password = postgres_password or os.getenv("POSTGRES_PASSWORD")
    aws_access_key_id = (
        aws_access_key_id or os.getenv("AWS_ACCESS_KEY_ID")
    )
    aws_secret_access_key = (
        aws_secret_access_key or os.getenv("AWS_SECRET_ACCESS_KEY")
    )
    aws_region = aws_region or os.getenv("AWS_REGION", "us-east-1")
    default_s3_bucket = "s3://confessions-of-a-data-guy/ducklakemotherpluker"
    s3_bucket = s3_bucket or os.getenv("S3_BUCKET", default_s3_bucket)
    override_data_path = (
        override_data_path
        or os.getenv("OVERRIDE_DATA_PATH", "False").lower() == "true"
    )
    
    # Validate required credentials
    if not postgres_user:
        msg = (
            "PostgreSQL username is required "
            "(set POSTGRES_USER env var or pass postgres_user)"
        )
        raise ValueError(msg)
    if not postgres_password:
        msg = (
            "PostgreSQL password is required "
            "(set POSTGRES_PASSWORD env var or pass postgres_password)"
        )
        raise ValueError(msg)
    if not aws_access_key_id:
        msg = (
            "AWS access key ID is required "
            "(set AWS_ACCESS_KEY_ID env var or pass aws_access_key_id)"
        )
        raise ValueError(msg)
    if not aws_secret_access_key:
        msg = (
            "AWS secret access key is required "
            "(set AWS_SECRET_ACCESS_KEY env var or pass aws_secret_access_key)"
        )
        raise ValueError(msg)
    
    conn = duckdb.connect()
    
    print("Installing ducklake extension...")
    conn.execute("INSTALL ducklake;")
    conn.execute("LOAD ducklake;")
    
    conn.execute("INSTALL postgres;")
    conn.execute("LOAD postgres;")
    
    print("Configuring AWS credentials...")
    # Try using credential_chain first (uses AWS env vars or IAM roles)
    # If that doesn't work, fall back to explicit credentials
    try:
        conn.execute("DROP SECRET IF EXISTS s3_secret;")
    except Exception:
        pass
    
    try:
        # First try credential_chain (uses AWS credentials from environment)
        create_s3_secret_sql = """
        CREATE SECRET s3_secret(
            TYPE s3,
            PROVIDER credential_chain
        );
        """
        conn.execute(create_s3_secret_sql)
        print("Using AWS credential_chain (environment/IAM)")
    except Exception:
        # Fall back to explicit credentials
        print("Using explicit AWS credentials")
        create_s3_secret_sql = f"""
        CREATE SECRET s3_secret(
            TYPE s3,
            KEY_ID '{aws_access_key_id}',
            SECRET '{aws_secret_access_key}',
            REGION '{aws_region}'
        );
        """
        conn.execute(create_s3_secret_sql)
    
    # Also set the region for S3 operations (for backward compatibility)
    conn.execute(f"SET s3_region='{aws_region}';")
    
    postgres_conn_str = (
        f"ducklake:postgres:dbname={postgres_dbname} "
        f"host={postgres_host} "
        f"user={postgres_user} "
        f"password={postgres_password}"
    )
    
    print("Attaching PostgreSQL database as DuckLake...")
    # Build ATTACH statement with optional OVERRIDE_DATA_PATH
    override_clause = (
        ", OVERRIDE_DATA_PATH true" if override_data_path else ""
    )
    attach_sql = f"""
    ATTACH '{postgres_conn_str}'
        AS my_ducklake
        (DATA_PATH '{s3_bucket}'{override_clause});
    """
    
    try:
        conn.execute(attach_sql)
    except Exception as attach_error:
        error_msg = str(attach_error)
        if "does not match existing data path" in error_msg:
            print(
                "\n⚠️  DATA_PATH mismatch detected. "
                "The catalog has a different S3 path stored.\n"
                "Retrying with OVERRIDE_DATA_PATH=true..."
            )
            attach_sql_override = f"""
            ATTACH '{postgres_conn_str}'
                AS my_ducklake
                (DATA_PATH '{s3_bucket}', OVERRIDE_DATA_PATH true);
            """
            conn.execute(attach_sql_override)
            print("✓ Successfully attached with OVERRIDE_DATA_PATH")
        else:
            raise
    
    conn.execute("USE my_ducklake;")
    
    print("DuckLake setup complete!")
    print(f"PostgreSQL: {postgres_host}/{postgres_dbname}")
    print(f"S3 Bucket: {s3_bucket}")
    
    return conn


def main():
    # Example usage - credentials can be passed directly or via environment variables
    # For security, prefer using environment variables:
    # export POSTGRES_USER=your_username
    # export POSTGRES_PASSWORD=your_password
    # export AWS_ACCESS_KEY_ID=your_access_key
    # export AWS_SECRET_ACCESS_KEY=your_secret_key
    # export AWS_REGION=us-east-1
    
    postgres_host = "networth.cyzjezowcawd.us-east-1.rds.amazonaws.com"
    s3_bucket = "s3://confessions-of-a-data-guy/ducklakemotherpluker"
    
    try:
        conn = setup_ducklake(
            postgres_host=postgres_host,
            s3_bucket=s3_bucket,
            # Credentials will be read from environment variables if not provided here
        )
        
        # Example: Run a query
        # result = conn.execute("SELECT * FROM some_table LIMIT 10;").fetchall()
        # print(result)
        
        conn.close()
        
    except Exception as e:
        print(f"Error setting up DuckLake: {e}")
        raise


if __name__ == "__main__":
    main()
