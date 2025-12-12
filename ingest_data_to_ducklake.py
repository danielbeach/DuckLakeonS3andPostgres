import os
from main import setup_ducklake


def ingest_csv_to_ducklake(
    csv_path: str,
    table_name: str = "divvy_trips",
    postgres_host: str = None,
    postgres_dbname: str = "postgres",
    s3_bucket: str = None,
):
    if postgres_host is None:
        postgres_host = (
            "networth.cyzjezowcawd.us-east-1.rds.amazonaws.com"
        )
    if s3_bucket is None:
        s3_bucket = "s3://confessions-of-a-data-guy/ducklakemotherpluker"
    
    print("Setting up DuckLake connection...")
    conn = setup_ducklake(
        postgres_host=postgres_host,
        postgres_dbname=postgres_dbname,
        s3_bucket=s3_bucket,
    )
    
    try:
        csv_file = os.path.abspath(csv_path)
        if not os.path.exists(csv_file):
            raise FileNotFoundError(f"CSV file not found: {csv_file}")
        
        print(f"\nCreating table '{table_name}' in DuckLake from CSV...")
        conn.execute(f"DROP TABLE IF EXISTS {table_name};")
        
        # Create DuckLake table directly from CSV - DuckLake handles S3 writes
        create_table_sql = f"""
        CREATE TABLE {table_name} AS
        SELECT * FROM read_csv_auto('{csv_file}');
        """
        conn.execute(create_table_sql)
        
        row_count = conn.execute(
            f"SELECT COUNT(*) FROM {table_name}"
        ).fetchone()[0]
        print(f"✓ Successfully created table '{table_name}' with {row_count:,} rows")
        
        print("\n" + "="*60)
        print("SUMMARY QUERIES")
        print("="*60)
        
        print("\n1. Total number of trips:")
        result = conn.execute(
            f"SELECT COUNT(*) as total_trips FROM {table_name}"
        ).fetchone()
        print(f"   Total trips: {result[0]:,}")
        
        print("\n2. Trips by bike type:")
        result = conn.execute(
            f"""
            SELECT rideable_type, COUNT(*) as count
            FROM {table_name}
            GROUP BY rideable_type
            ORDER BY count DESC
            """
        ).fetchdf()
        print(result.to_string(index=False))
        
        print("\n3. Trips by member type:")
        result = conn.execute(
            f"""
            SELECT member_casual, COUNT(*) as count
            FROM {table_name}
            GROUP BY member_casual
            ORDER BY count DESC
            """
        ).fetchdf()
        print(result.to_string(index=False))
        
        print("\n4. Trip date range:")
        result = conn.execute(
            f"""
            SELECT 
                MIN(started_at) as earliest_trip,
                MAX(started_at) as latest_trip
            FROM {table_name}
            """
        ).fetchdf()
        print(result.to_string(index=False))
        
        print("\n5. Top 10 start stations:")
        result = conn.execute(
            f"""
            SELECT 
                start_station_name,
                COUNT(*) as trip_count
            FROM {table_name}
            WHERE start_station_name IS NOT NULL
            GROUP BY start_station_name
            ORDER BY trip_count DESC
            LIMIT 10
            """
        ).fetchdf()
        print(result.to_string(index=False))
        
        print("\n6. Sample of recent trips (last 5):")
        result = conn.execute(
            f"""
            SELECT 
                ride_id,
                rideable_type,
                started_at,
                member_casual
            FROM {table_name}
            ORDER BY started_at DESC
            LIMIT 5
            """
        ).fetchdf()
        print(result.to_string(index=False))
        
        print("\n" + "="*60)
        print("Data ingestion complete!")
        print("="*60)
        
        return conn
        
    except Exception as e:
        print(f"Error during ingestion: {e}")
        raise
    finally:
        pass


def main():
    # Path to CSV file
    csv_path = "data/202511-divvy-tripdata.csv"
    
    try:
        conn = ingest_csv_to_ducklake(csv_path)
        conn.close()
        
    except Exception as e:
        print(f"Error: {e}")
        raise


if __name__ == "__main__":
    main()

