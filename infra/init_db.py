"""
Database initialization script
Creates the database schema for ITMS
"""
import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv(Path(__file__).parent.parent / ".env.example")

# Database configuration
DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", 5432)),
    "database": os.getenv("DB_NAME", "itms_db"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", "postgres")
}

def create_database_if_not_exists():
    """Create the database if it doesn't exist"""
    # Connect to default postgres database
    conn = psycopg2.connect(
        host=DB_CONFIG["host"],
        port=DB_CONFIG["port"],
        database="postgres",
        user=DB_CONFIG["user"],
        password=DB_CONFIG["password"]
    )
    conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
    cursor = conn.cursor()
    
    # Check if database exists
    cursor.execute(
        "SELECT 1 FROM pg_database WHERE datname = %s",
        (DB_CONFIG["database"],)
    )
    
    if not cursor.fetchone():
        print(f"Creating database: {DB_CONFIG['database']}")
        cursor.execute(f"CREATE DATABASE {DB_CONFIG['database']}")
        print("✓ Database created")
    else:
        print(f"✓ Database {DB_CONFIG['database']} already exists")
    
    cursor.close()
    conn.close()

def run_schema():
    """Execute the schema SQL file"""
    # Read schema file
    schema_file = Path(__file__).parent / "schema.sql"
    
    if not schema_file.exists():
        print(f"❌ Schema file not found: {schema_file}")
        return False
    
    with open(schema_file, 'r') as f:
        schema_sql = f.read()
    
    # Connect to target database
    conn = psycopg2.connect(**DB_CONFIG)
    cursor = conn.cursor()
    
    try:
        print("Running schema creation...")
        cursor.execute(schema_sql)
        conn.commit()
        print("✓ Schema created successfully")
        
        # Verify tables
        cursor.execute("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public' 
            AND table_type = 'BASE TABLE'
        """)
        tables = cursor.fetchall()
        print(f"✓ Tables created: {', '.join([t[0] for t in tables])}")
        
        return True
    except Exception as e:
        print(f"❌ Error creating schema: {e}")
        conn.rollback()
        return False
    finally:
        cursor.close()
        conn.close()

def test_connection():
    """Test database connection"""
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cursor = conn.cursor()
        cursor.execute("SELECT version();")
        version = cursor.fetchone()[0]
        print(f"✓ Connected to PostgreSQL: {version.split(',')[0]}")
        
        # Check PostGIS
        cursor.execute("SELECT PostGIS_version();")
        postgis_version = cursor.fetchone()[0]
        print(f"✓ PostGIS version: {postgis_version}")
        
        cursor.close()
        conn.close()
        return True
    except Exception as e:
        print(f"❌ Database connection failed: {e}")
        print(f"\nConnection details:")
        print(f"  Host: {DB_CONFIG['host']}")
        print(f"  Port: {DB_CONFIG['port']}")
        print(f"  Database: {DB_CONFIG['database']}")
        print(f"  User: {DB_CONFIG['user']}")
        return False

def main():
    print("=" * 60)
    print("ITMS Database Initialization")
    print("=" * 60)
    
    # Step 1: Test connection
    print("\n[Step 1] Testing database connection...")
    if not test_connection():
        print("\n⚠️  Please ensure PostgreSQL is running and credentials are correct")
        print("   Update the .env.example file with your database credentials")
        return
    
    # Step 2: Create database
    print("\n[Step 2] Creating database...")
    try:
        create_database_if_not_exists()
    except Exception as e:
        print(f"❌ Error: {e}")
        return
    
    # Step 3: Run schema
    print("\n[Step 3] Setting up schema...")
    if run_schema():
        print("\n" + "=" * 60)
        print("✓ Database initialization complete!")
        print("=" * 60)
        print(f"\nDatabase: {DB_CONFIG['database']}")
        print(f"Ready to ingest traffic data")
    else:
        print("\n❌ Schema creation failed")

if __name__ == "__main__":
    main()
