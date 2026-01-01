"""
Master Orchestrator - Runs entire ITMS pipeline
Coordinates data collection, feature building, and model training
"""
import subprocess
import sys
from pathlib import Path
import time

PROJECT_ROOT = Path(__file__).parent
PYTHON_EXE = sys.executable

# Pipeline components
PIPELINES = {
    'producer': {
        'script': PROJECT_ROOT / 'producer' / 'tomtom_producer.py',
        'description': 'TomTom Traffic Data Producer',
        'required': True
    },
    'ingestion': {
        'script': PROJECT_ROOT / 'ingestion' / 'load_raw_to_db.py',
        'args': ['--continuous', '--interval', '60'],
        'description': 'Data Ingestion Pipeline',
        'required': True
    },
    'features': {
        'script': PROJECT_ROOT / 'processing' / 'feature_builder.py',
        'args': ['--continuous', '--interval', '300'],
        'description': 'Feature Engineering Pipeline',
        'required': True
    },
    'training': {
        'script': PROJECT_ROOT / 'ml' / 'continuous_training.py',
        'args': ['--interval', '600'],  # Check every 10 minutes
        'description': 'Continuous Model Training',
        'required': False  # Optional, starts after initial data
    }
}

class PipelineOrchestrator:
    def __init__(self):
        self.processes = {}
    
    def start_pipeline(self, name, config):
        """Start a pipeline component"""
        script = config['script']
        args = config.get('args', [])
        
        print(f"🚀 Starting: {config['description']}")
        print(f"   Command: python {script} {' '.join(args)}")
        
        try:
            process = subprocess.Popen(
                [PYTHON_EXE, str(script)] + args,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1
            )
            self.processes[name] = process
            print(f"   ✓ Started (PID: {process.pid})")
            return True
        except Exception as e:
            print(f"   ❌ Failed to start: {e}")
            return False
    
    def check_processes(self):
        """Check if all processes are running"""
        statuses = {}
        for name, process in self.processes.items():
            if process.poll() is None:
                statuses[name] = 'running'
            else:
                statuses[name] = f'stopped (exit code: {process.returncode})'
        return statuses
    
    def stop_all(self):
        """Stop all pipeline components"""
        print("\n🛑 Stopping all pipelines...")
        for name, process in self.processes.items():
            if process.poll() is None:
                print(f"   Stopping {name}...")
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
        print("✓ All pipelines stopped")
    
    def run(self, components=None, delay_training=True):
        """
        Run the complete pipeline
        
        Args:
            components: List of components to run (default: all)
            delay_training: Wait before starting training (default: True)
        """
        print("=" * 70)
        print("ITMS Pipeline Orchestrator")
        print("=" * 70)
        print("\nThis will start all pipeline components:")
        print("  1. Traffic Data Producer (TomTom API)")
        print("  2. Data Ingestion (JSON → PostgreSQL)")
        print("  3. Feature Engineering (Raw → ML Features)")
        print("  4. Continuous Model Training (Auto-retrain)")
        print("\n⚠️  Make sure PostgreSQL is running and configured!")
        print("=" * 70)
        
        if components is None:
            components = list(PIPELINES.keys())
        
        # Start components in order
        for name in components:
            if name not in PIPELINES:
                print(f"⚠️  Unknown component: {name}")
                continue
            
            config = PIPELINES[name]
            
            # Skip training initially if delay requested
            if name == 'training' and delay_training:
                print(f"\n⏸️  Skipping: {config['description']}")
                print(f"   (Will wait for initial data accumulation)")
                continue
            
            success = self.start_pipeline(name, config)
            if not success and config['required']:
                print(f"\n❌ Failed to start required component: {name}")
                self.stop_all()
                return
            
            time.sleep(2)  # Brief delay between starts
        
        print("\n" + "=" * 70)
        print("✓ All pipelines started successfully!")
        print("=" * 70)
        
        # Monitoring loop
        try:
            print("\n📊 Monitoring pipeline status...")
            print("Press Ctrl+C to stop all pipelines\n")
            
            iteration = 0
            training_started = False
            
            while True:
                iteration += 1
                time.sleep(30)  # Check every 30 seconds
                
                # Check process statuses
                statuses = self.check_processes()
                
                print(f"\n[Check {iteration}] Pipeline Status:")
                for name, status in statuses.items():
                    icon = "✓" if status == "running" else "❌"
                    print(f"  {icon} {PIPELINES[name]['description']}: {status}")
                
                # Auto-start training after delay
                if delay_training and not training_started and 'training' not in self.processes:
                    if iteration >= 20:  # After ~10 minutes (20 * 30s)
                        print("\n⏰ Starting delayed training pipeline...")
                        self.start_pipeline('training', PIPELINES['training'])
                        training_started = True
                
                # Check if any required process died
                for name, status in statuses.items():
                    if status != 'running' and PIPELINES[name].get('required', False):
                        print(f"\n❌ Required component {name} has stopped!")
                        raise KeyboardInterrupt
        
        except KeyboardInterrupt:
            print("\n\n🛑 Shutdown signal received")
            self.stop_all()

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="ITMS Pipeline Orchestrator")
    parser.add_argument("--components", nargs="+", 
                       choices=list(PIPELINES.keys()) + ['all'],
                       default=['all'],
                       help="Components to run (default: all)")
    parser.add_argument("--no-delay-training", action="store_true",
                       help="Start training immediately (don't wait for data)")
    
    args = parser.parse_args()
    
    components = None if 'all' in args.components else args.components
    
    orchestrator = PipelineOrchestrator()
    orchestrator.run(
        components=components,
        delay_training=not args.no_delay_training
    )

if __name__ == "__main__":
    main()
