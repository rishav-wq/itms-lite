"""
Simple Python-based task scheduler for ITMS
Cross-platform alternative to cron/Task Scheduler
"""
import schedule
import time
import subprocess
import sys
from pathlib import Path
from datetime import datetime
import logging

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('tasks/scheduler.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

# Get project directory
PROJECT_DIR = Path(__file__).parent.parent
PYTHON_EXEC = sys.executable

class TaskScheduler:
    """Simple task scheduler"""
    
    def __init__(self):
        self.task_history = []
    
    def run_task(self, name, script_path, *args):
        """
        Run a Python script as a task
        
        Args:
            name: Task name for logging
            script_path: Path to Python script
            *args: Additional arguments for the script
        """
        logger.info(f"Running task: {name}")
        start_time = time.time()
        
        try:
            # Build command
            cmd = [PYTHON_EXEC, str(PROJECT_DIR / script_path)] + list(args)
            
            # Run script
            result = subprocess.run(
                cmd,
                cwd=PROJECT_DIR,
                capture_output=True,
                text=True,
                timeout=300  # 5 minute timeout
            )
            
            duration = time.time() - start_time
            
            if result.returncode == 0:
                logger.info(f"[OK] {name} completed in {duration:.1f}s")
                self.task_history.append({
                    'task': name,
                    'status': 'success',
                    'duration': duration,
                    'timestamp': datetime.now()
                })
            else:
                logger.error(f"[FAIL] {name} failed with exit code {result.returncode}")
                logger.error(f"  Error: {result.stderr[:500]}")
                self.task_history.append({
                    'task': name,
                    'status': 'failed',
                    'duration': duration,
                    'timestamp': datetime.now(),
                    'error': result.stderr[:500]
                })
            
        except subprocess.TimeoutExpired:
            logger.error(f"✗ {name} timed out after 5 minutes")
            self.task_history.append({
                'task': name,
                'status': 'timeout',
                'timestamp': datetime.now()
            })
        except Exception as e:
            logger.error(f"✗ {name} error: {e}")
            self.task_history.append({
                'task': name,
                'status': 'error',
                'timestamp': datetime.now(),
                'error': str(e)
            })
    
    def fetch_and_load(self):
        """Task: Fetch traffic data and load to database"""
        # Fetch from TomTom
        self.run_task("Fetch Traffic Data", "producer/tomtom_producer.py")
        
        # Load to database
        self.run_task("Load to Database", "ingestion/load_raw_to_db.py")
    
    def compute_features(self):
        """Task: Compute features for ML"""
        self.run_task("Compute Features", "processing/feature_builder.py", "--once")
    
    def detect_hotspots(self):
        """Task: Detect traffic hotspots"""
        self.run_task("Detect Hotspots", "processing/anomaly_detector.py")
    
    def train_model(self):
        """Task: Check and retrain model if needed"""
        self.run_task("Train Model", "ml/continuous_training.py", "--once")
    
    def print_status(self):
        """Print scheduler status"""
        logger.info("=" * 60)
        logger.info("Scheduler Status")
        logger.info("=" * 60)
        
        if self.task_history:
            # Get recent tasks (last 10)
            recent = self.task_history[-10:]
            
            # Count successes/failures
            success_count = sum(1 for t in recent if t['status'] == 'success')
            failed_count = sum(1 for t in recent if t['status'] == 'failed')
            
            logger.info(f"Recent tasks: {len(recent)}")
            logger.info(f"Successful: {success_count}")
            logger.info(f"Failed: {failed_count}")
            
            # Show last task
            last = self.task_history[-1]
            logger.info(f"\nLast task: {last['task']}")
            logger.info(f"Status: {last['status']}")
            logger.info(f"Time: {last['timestamp'].strftime('%Y-%m-%d %H:%M:%S')}")
        else:
            logger.info("No tasks executed yet")
        
        logger.info("=" * 60)

def main():
    """Run scheduler"""
    logger.info("=" * 60)
    logger.info("ITMS Task Scheduler Starting")
    logger.info("=" * 60)
    
    scheduler = TaskScheduler()
    
    # Schedule tasks
    logger.info("\nScheduling tasks:")
    
    # Every 5 minutes: Fetch data and load
    schedule.every(5).minutes.do(scheduler.fetch_and_load)
    logger.info("  • Fetch & Load: Every 5 minutes")
    
    # Every 5 minutes: Compute features
    schedule.every(5).minutes.do(scheduler.compute_features)
    logger.info("  • Compute Features: Every 5 minutes")
    
    # Every 5 minutes: Detect hotspots
    schedule.every(5).minutes.do(scheduler.detect_hotspots)
    logger.info("  • Detect Hotspots: Every 5 minutes")
    
    # Every 30 minutes: Check model training
    schedule.every(30).minutes.do(scheduler.train_model)
    logger.info("  • Train Model: Every 30 minutes")
    
    # Every hour: Print status
    schedule.every(1).hours.do(scheduler.print_status)
    logger.info("  • Status Report: Every hour")
    
    logger.info("\n[OK] Scheduler initialized")
    logger.info("  Press Ctrl+C to stop\n")
    
    # Run initial tasks immediately
    logger.info("Running initial task cycle...")
    scheduler.fetch_and_load()
    time.sleep(2)
    scheduler.compute_features()
    time.sleep(2)
    scheduler.detect_hotspots()
    
    logger.info("\n[OK] Initial tasks complete, entering scheduled mode\n")
    
    # Main scheduler loop
    try:
        while True:
            schedule.run_pending()
            time.sleep(30)  # Check every 30 seconds
            
    except KeyboardInterrupt:
        logger.info("\n\nStopping scheduler...")
        scheduler.print_status()
        logger.info("Scheduler stopped")

if __name__ == "__main__":
    main()
