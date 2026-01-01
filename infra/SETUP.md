# PostgreSQL Setup Guide for Windows

## Step 1: Set PostgreSQL Password

Open a new PowerShell window and run these commands:

```powershell
# Add PostgreSQL to PATH for this session
$env:Path += ";C:\Program Files\PostgreSQL\17\bin"

# Connect to PostgreSQL as postgres user (it will prompt for password)
psql -U postgres
```

**If it asks for password:** Try these common defaults:
- `postgres`
- `admin`
- The password you set during installation

**If you forgot the password:**
1. Open `pg_hba.conf` file: `C:\Program Files\PostgreSQL\17\data\pg_hba.conf`
2. Change authentication method from `md5` or `scram-sha-256` to `trust` temporarily
3. Restart PostgreSQL service: `Restart-Service postgresql-x64-17`
4. Connect without password and reset it

## Step 2: Once Connected to psql

Run these SQL commands in the psql prompt:

```sql
-- Set/reset the postgres user password
ALTER USER postgres WITH PASSWORD 'postgres';

-- Create the ITMS database
CREATE DATABASE itms_db;

-- Connect to the new database
\c itms_db

-- Enable PostGIS extension
CREATE EXTENSION IF NOT EXISTS postgis;

-- Verify PostGIS is installed
SELECT PostGIS_version();

-- Exit psql
\q
```

## Step 3: Update .env.example

Make sure your `.env.example` has:
```
DB_HOST=localhost
DB_PORT=5432
DB_NAME=itms_db
DB_USER=postgres
DB_PASSWORD=postgres
```

## Step 4: Run Database Initialization

```powershell
python infra/init_db.py
```

## Quick Setup (All-in-One)

If password is already set to `postgres`, run this:

```powershell
$env:PGPASSWORD='postgres'
& "C:\Program Files\PostgreSQL\17\bin\psql.exe" -U postgres -c "CREATE DATABASE itms_db;"
& "C:\Program Files\PostgreSQL\17\bin\psql.exe" -U postgres -d itms_db -c "CREATE EXTENSION IF NOT EXISTS postgis;"
python infra/init_db.py
```

## Troubleshooting

**Connection refused:** PostgreSQL service not running
```powershell
Start-Service postgresql-x64-17
```

**Password authentication failed:** Wrong password in .env.example

**Extension not found:** PostGIS not installed
- Run Stack Builder (Start Menu → PostgreSQL → Application Stack Builder)
- Select PostgreSQL 17
- Install PostGIS under "Spatial Extensions"
