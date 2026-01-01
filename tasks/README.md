# Task Scheduling and Orchestration

Automated task execution for ITMS using cron (Linux/Mac), Task Scheduler (Windows), or Python scheduler.

## Overview

Four main tasks run periodically:

1. **Fetch & Load** - Collect traffic data from TomTom API (every 5 min)
2. **Compute Features** - Process data for ML (every 5 min)
3. **Detect Hotspots** - Identify traffic anomalies (every 5 min)
4. **Train Model** - Retrain ML model when needed (every 30 min)

## Scripts Available

### Bash Scripts (Linux/Mac)
- `tasks/fetch_and_load.sh`
- `tasks/run_inference.sh`
- `tasks/detect_hotspots.sh`
- `tasks/train_model.sh`

### PowerShell Scripts (Windows)
- `tasks/fetch_and_load.ps1`
- `tasks/run_inference.ps1`
- `tasks/detect_hotspots.ps1`
- `tasks/train_model.ps1`

### Python Scheduler (Cross-platform)
- `tasks/scheduler.py`

## Setup Methods

### Method 1: Python Scheduler (Recommended)

**Advantages:**
- Cross-platform
- Simple to use
- Built-in logging
- No system configuration needed

**Usage:**
```powershell
# Start scheduler
python tasks/scheduler.py

# Runs in foreground with logging
# Press Ctrl+C to stop
```

**Schedule:**
- Fetch & Load: Every 5 minutes
- Compute Features: Every 5 minutes
- Detect Hotspots: Every 5 minutes
- Train Model: Every 30 minutes
- Status Report: Every hour

**Logs:**
- Console output
- File: `tasks/scheduler.log`

---

### Method 2: Windows Task Scheduler

**Setup:**

1. **Open Task Scheduler**
   ```powershell
   taskschd.msc
   ```

2. **Create Basic Task** (repeat for each script)
   - Name: "ITMS - Fetch and Load"
   - Trigger: Repeat every 5 minutes
   - Action: Start a program
   - Program: `powershell.exe`
   - Arguments: `-ExecutionPolicy Bypass -File "C:\Users\ASUS\OneDrive\Desktop\itms-lite\tasks\fetch_and_load.ps1"`
   - Start in: `C:\Users\ASUS\OneDrive\Desktop\itms-lite`

3. **Task Settings**
   - ✅ Run whether user is logged on or not
   - ✅ Run with highest privileges
   - ✅ Hidden
   - ✅ If task fails, restart every 1 minute

**All Tasks:**

| Task | Script | Interval | Arguments |
|------|--------|----------|-----------|
| Fetch & Load | fetch_and_load.ps1 | 5 min | - |
| Compute Features | run_inference.ps1 | 5 min | - |
| Detect Hotspots | detect_hotspots.ps1 | 5 min | - |
| Train Model | train_model.ps1 | 30 min | - |

**Import Pre-configured Tasks:**
```powershell
# Export existing task
schtasks /Create /TN "ITMS\FetchAndLoad" /TR "powershell.exe -ExecutionPolicy Bypass -File 'C:\Users\ASUS\OneDrive\Desktop\itms-lite\tasks\fetch_and_load.ps1'" /SC MINUTE /MO 5
```

**View Tasks:**
```powershell
# List all ITMS tasks
Get-ScheduledTask | Where-Object {$_.TaskName -like "ITMS*"}

# View last run result
Get-ScheduledTaskInfo -TaskName "ITMS\FetchAndLoad"
```

**Disable/Enable:**
```powershell
# Disable task
Disable-ScheduledTask -TaskName "ITMS\FetchAndLoad"

# Enable task
Enable-ScheduledTask -TaskName "ITMS\FetchAndLoad"
```

---

### Method 3: Linux/Mac Cron

**Setup:**

1. **Make scripts executable**
   ```bash
   chmod +x tasks/*.sh
   ```

2. **Edit crontab**
   ```bash
   crontab -e
   ```

3. **Add entries**
   ```bash
   # ITMS Task Scheduling
   
   # Fetch and load data (every 5 minutes)
   */5 * * * * /home/you/itms-lite/tasks/fetch_and_load.sh >> /home/you/itms-lite/tasks/cron.log 2>&1
   
   # Compute features (every 5 minutes)
   */5 * * * * /home/you/itms-lite/tasks/run_inference.sh >> /home/you/itms-lite/tasks/cron.log 2>&1
   
   # Detect hotspots (every 5 minutes)
   */5 * * * * /home/you/itms-lite/tasks/detect_hotspots.sh >> /home/you/itms-lite/tasks/cron.log 2>&1
   
   # Train model (every 30 minutes)
   */30 * * * * /home/you/itms-lite/tasks/train_model.sh >> /home/you/itms-lite/tasks/cron.log 2>&1
   ```

**Cron Syntax:**
```
*  *  *  *  *  command
│  │  │  │  │
│  │  │  │  └─ Day of week (0-7, Sun=0 or 7)
│  │  │  └──── Month (1-12)
│  │  └─────── Day of month (1-31)
│  └────────── Hour (0-23)
└───────────── Minute (0-59)

Examples:
*/5 * * * *    Every 5 minutes
0 * * * *      Every hour
0 */6 * * *    Every 6 hours
0 0 * * *      Daily at midnight
0 0 * * 0      Weekly on Sunday
```

**Manage Cron:**
```bash
# List cron jobs
crontab -l

# Remove all cron jobs
crontab -r

# Edit cron jobs
crontab -e

# View cron logs (Ubuntu/Debian)
grep CRON /var/log/syslog

# View custom log
tail -f /home/you/itms-lite/tasks/cron.log
```

---

## Manual Task Execution

### Test Individual Tasks

**Windows:**
```powershell
# Test fetch and load
.\tasks\fetch_and_load.ps1

# Test feature computation
.\tasks\run_inference.ps1

# Test hotspot detection
.\tasks\detect_hotspots.ps1

# Test model training
.\tasks\train_model.ps1
```

**Linux/Mac:**
```bash
# Test fetch and load
./tasks/fetch_and_load.sh

# Test feature computation
./tasks/run_inference.sh

# Test hotspot detection
./tasks/detect_hotspots.sh

# Test model training
./tasks/train_model.sh
```

### Run Python Scripts Directly

```powershell
# Fetch data (single run)
python producer/tomtom_producer.py --once

# Compute features (last hour)
python processing/feature_builder.py --once

# Detect hotspots (single run)
python processing/anomaly_detector.py

# Check model training
python ml/continuous_training.py --once
```

## Monitoring

### Python Scheduler
- Real-time console output
- Log file: `tasks/scheduler.log`
- Status printed every hour

### Windows Task Scheduler
```powershell
# View last run results
Get-ScheduledTask -TaskName "ITMS*" | Get-ScheduledTaskInfo | Format-Table TaskName, LastRunTime, LastTaskResult

# View task history
Get-WinEvent -LogName "Microsoft-Windows-TaskScheduler/Operational" | Where-Object {$_.Message -like "*ITMS*"} | Select-Object -First 10
```

### Cron
```bash
# View cron logs
tail -f tasks/cron.log

# Check system cron logs
tail -f /var/log/syslog | grep CRON

# Check if tasks are running
ps aux | grep -E "tomtom|feature|anomaly|continuous"
```

### Database
```powershell
# Check recent data
$env:PGPASSWORD='postgres'
& "C:\Program Files\PostgreSQL\17\bin\psql.exe" -U postgres -d itms_db -c "
SELECT 
    COUNT(*) as total_samples,
    MAX(timestamp_utc) as latest_sample,
    COUNT(DISTINCT segment_id) as segments
FROM processed_traffic_samples
WHERE timestamp_utc >= NOW() - INTERVAL '1 hour';
"
```

## Troubleshooting

### Tasks Not Running

**Python Scheduler:**
```powershell
# Check if running
Get-Process python | Where-Object {$_.CommandLine -like "*scheduler.py*"}

# Restart
python tasks/scheduler.py
```

**Windows Task Scheduler:**
```powershell
# Check task status
Get-ScheduledTask -TaskName "ITMS*" | Format-Table TaskName, State, LastRunTime

# View errors
Get-ScheduledTask -TaskName "ITMS\FetchAndLoad" | Get-ScheduledTaskInfo
```

**Cron:**
```bash
# Check if cron is running
systemctl status cron

# Restart cron
sudo systemctl restart cron

# Verify crontab entries
crontab -l
```

### Permission Errors

**Windows:**
```powershell
# Run as administrator
Set-ExecutionPolicy RemoteSigned -Scope CurrentUser
```

**Linux/Mac:**
```bash
# Make scripts executable
chmod +x tasks/*.sh

# Check virtual environment permissions
ls -la .venv/bin/
```

### Script Failures

**Check logs:**
```powershell
# Python scheduler log
cat tasks/scheduler.log

# Individual script test
.\tasks\fetch_and_load.ps1
```

**Common issues:**
- Virtual environment not activated
- PostgreSQL not running
- TomTom API key invalid
- Network connectivity

### Database Connection

```powershell
# Test connection
$env:PGPASSWORD='postgres'
& "C:\Program Files\PostgreSQL\17\bin\psql.exe" -U postgres -d itms_db -c "SELECT 1;"

# Check PostgreSQL service
Get-Service postgresql-x64-17
```

## Advanced: Apache Airflow

For production-grade orchestration, use Apache Airflow.

**Install:**
```bash
pip install apache-airflow
airflow db init
```

**DAG Example:**
```python
from airflow import DAG
from airflow.operators.bash import BashOperator
from datetime import datetime, timedelta

default_args = {
    'owner': 'itms',
    'depends_on_past': False,
    'start_date': datetime(2025, 1, 1),
    'retries': 1,
    'retry_delay': timedelta(minutes=5),
}

dag = DAG(
    'itms_pipeline',
    default_args=default_args,
    schedule_interval='*/5 * * * *',
    catchup=False
)

fetch_task = BashOperator(
    task_id='fetch_and_load',
    bash_command='cd /path/to/itms-lite && ./tasks/fetch_and_load.sh',
    dag=dag
)

feature_task = BashOperator(
    task_id='compute_features',
    bash_command='cd /path/to/itms-lite && ./tasks/run_inference.sh',
    dag=dag
)

hotspot_task = BashOperator(
    task_id='detect_hotspots',
    bash_command='cd /path/to/itms-lite && ./tasks/detect_hotspots.sh',
    dag=dag
)

fetch_task >> feature_task >> hotspot_task
```

**Start Airflow:**
```bash
# Start webserver
airflow webserver --port 8080

# Start scheduler
airflow scheduler
```

**Access UI:** http://localhost:8080

## Best Practices

1. **Monitor Logs**: Regularly check task execution logs
2. **Set Alerts**: Configure notifications for failures
3. **Test Schedule**: Verify tasks run at expected times
4. **Resource Usage**: Monitor CPU/memory during tasks
5. **API Limits**: Respect TomTom API rate limits (2,500/day)
6. **Database Backups**: Regular PostgreSQL backups
7. **Error Handling**: Tasks should fail gracefully
8. **Idempotency**: Tasks should be safe to re-run

## Performance Tuning

### Adjust Intervals

**More frequent (faster updates, more API calls):**
- Every 2 minutes: 720 cycles/day
- Every 3 minutes: 480 cycles/day

**Less frequent (fewer API calls, less current):**
- Every 10 minutes: 144 cycles/day
- Every 15 minutes: 96 cycles/day

**Edit scheduler.py:**
```python
# Change intervals
schedule.every(2).minutes.do(scheduler.fetch_and_load)  # More frequent
schedule.every(10).minutes.do(scheduler.fetch_and_load)  # Less frequent
```

### Optimize Tasks

**Parallel execution:**
```python
# Run independent tasks concurrently
import concurrent.futures

with concurrent.futures.ThreadPoolExecutor() as executor:
    executor.submit(fetch_and_load)
    executor.submit(compute_features)
```

**Batch processing:**
```python
# Process multiple hours at once
python processing/feature_builder.py --hours 6
```

## Summary

| Method | Platform | Difficulty | Features |
|--------|----------|------------|----------|
| Python Scheduler | All | Easy | ✅ Logging, ✅ Status, ✅ Simple |
| Task Scheduler | Windows | Medium | ✅ System-level, ✅ Persistent |
| Cron | Linux/Mac | Medium | ✅ Standard, ✅ Reliable |
| Airflow | All | Hard | ✅ DAGs, ✅ UI, ✅ Enterprise |

**Recommendation:** Start with Python Scheduler, move to Task Scheduler/Cron for production, consider Airflow for complex workflows.

---

**Quick Start:**
```powershell
# Start Python scheduler
python tasks/scheduler.py
```

**Monitor:**
```powershell
# View logs
cat tasks/scheduler.log

# Check database
python verify_system.py
```
