"""
Main Application for Kochi Metro AI Decision Support System
Orchestrates the entire system including scheduled operations and monitoring
"""
import logging
import schedule
import time
import threading
import os
import json
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import signal
import sys

from config import metro_config, logging_config
from utils import setup_logging, validate_time_window, create_backup
from data_ingestion import DataIngestionManager
from decision_engine import DecisionEngine
from ml_feedback import MLFeedbackSystem
from api_server import app
import uvicorn

logger = setup_logging()

class KochiMetroAISystem:
    """Main orchestrator for the Kochi Metro AI Decision Support System"""
    
    def __init__(self):
        self.data_manager = DataIngestionManager()
        self.decision_engine = DecisionEngine()
        self.ml_system = MLFeedbackSystem()
        self.running = False
        self.scheduler_thread = None
        self.api_server = None
        
        # System state
        self.last_optimization = None
        self.last_data_sync = None
        self.system_health = "healthy"
        self.optimization_history = []
        
        # Setup signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
    
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals"""
        logger.info(f"Received signal {signum}, shutting down gracefully...")
        self.shutdown()
        sys.exit(0)
    
    def start(self):
        """Start the Kochi Metro AI system"""
        try:
            logger.info("Starting Kochi Metro AI Decision Support System...")
            
            # Initialize system components
            self._initialize_system()
            
            # Start scheduled tasks
            self._setup_scheduled_tasks()
            
            # Start API server in a separate thread
            self._start_api_server()
            
            # Start scheduler thread
            self._start_scheduler()
            
            self.running = True
            logger.info("Kochi Metro AI system started successfully")
            
            # Keep main thread alive
            while self.running:
                time.sleep(1)
                
        except Exception as e:
            logger.error(f"Error starting system: {e}")
            self.shutdown()
            raise
    
    def _initialize_system(self):
        """Initialize system components"""
        try:
            logger.info("Initializing system components...")
            
            # Test database connection
            test_data = self.data_manager.get_all_data()
            logger.info(f"Database connection established. Found {len(test_data)} data records.")
            
            # Test decision engine
            train_states = self.decision_engine.analyze_train_states()
            logger.info(f"Decision engine initialized. Analyzed {len(train_states)} train states.")
            
            # Test ML system
            ml_status = self.ml_system.get_model_performance_summary()
            logger.info(f"ML system initialized. Available models: {ml_status['models_available']}")
            
            # Create necessary directories
            os.makedirs("logs", exist_ok=True)
            os.makedirs("backups", exist_ok=True)
            os.makedirs("data", exist_ok=True)
            os.makedirs("exports", exist_ok=True)
            
            logger.info("System components initialized successfully")
            
        except Exception as e:
            logger.error(f"Error initializing system: {e}")
            raise
    
    def _setup_scheduled_tasks(self):
        """Setup scheduled tasks"""
        try:
            logger.info("Setting up scheduled tasks...")
            
            # Daily optimization at decision window start (21:00 IST)
            schedule.every().day.at("21:00").do(self._daily_optimization)
            
            # Data synchronization every 2 hours
            schedule.every(2).hours.do(self._data_synchronization)
            
            # System health check every hour
            schedule.every().hour.do(self._system_health_check)
            
            # ML model retraining every week
            schedule.every().monday.at("02:00").do(self._ml_model_retraining)
            
            # System backup every day at 01:00
            schedule.every().day.at("01:00").do(self._system_backup)
            
            # Data cleanup every Sunday at 03:00
            schedule.every().sunday.at("03:00").do(self._data_cleanup)
            
            logger.info("Scheduled tasks configured successfully")
            
        except Exception as e:
            logger.error(f"Error setting up scheduled tasks: {e}")
            raise
    
    def _start_api_server(self):
        """Start the API server in a separate thread"""
        try:
            logger.info("Starting API server...")
            
            def run_api_server():
                uvicorn.run(
                    app,
                    host="0.0.0.0",
                    port=8000,
                    log_level="info",
                    access_log=False
                )
            
            self.api_server = threading.Thread(target=run_api_server, daemon=True)
            self.api_server.start()
            
            logger.info("API server started successfully")
            
        except Exception as e:
            logger.error(f"Error starting API server: {e}")
            raise
    
    def _start_scheduler(self):
        """Start the scheduler in a separate thread"""
        try:
            logger.info("Starting scheduler...")
            
            def run_scheduler():
                while self.running:
                    schedule.run_pending()
                    time.sleep(60)  # Check every minute
            
            self.scheduler_thread = threading.Thread(target=run_scheduler, daemon=True)
            self.scheduler_thread.start()
            
            logger.info("Scheduler started successfully")
            
        except Exception as e:
            logger.error(f"Error starting scheduler: {e}")
            raise
    
    def _daily_optimization(self):
        """Perform daily optimization during decision window"""
        try:
            current_time = datetime.now().time()
            
            if not validate_time_window(current_time):
                logger.warning("Daily optimization called outside decision window")
                return
            
            logger.info("Starting daily optimization...")
            
            # Analyze current train states
            train_states = self.decision_engine.analyze_train_states()
            if not train_states:
                logger.warning("No train data available for optimization")
                return
            
            # Run optimization
            optimization_result = self.decision_engine.optimize_induction_plan(train_states)
            
            # Store optimization result
            self.last_optimization = {
                'timestamp': datetime.now().isoformat(),
                'total_trains': len(train_states),
                'optimization_score': optimization_result.total_score,
                'constraint_violations': len(optimization_result.constraint_violations),
                'alerts': len(optimization_result.alerts)
            }
            
            # Add to history
            self.optimization_history.append(self.last_optimization)
            
            # Keep only last 30 days of history
            if len(self.optimization_history) > 30:
                self.optimization_history = self.optimization_history[-30:]
            
            # Export optimization results
            self._export_optimization_results(optimization_result)
            
            # Send notifications if there are alerts
            if optimization_result.alerts:
                self._send_alerts(optimization_result.alerts)
            
            logger.info(f"Daily optimization completed. Score: {optimization_result.total_score:.3f}")
            
        except Exception as e:
            logger.error(f"Error in daily optimization: {e}")
            self.system_health = "degraded"
    
    def _data_synchronization(self):
        """Synchronize data from various sources"""
        try:
            logger.info("Starting data synchronization...")
            
            # This would typically involve:
            # 1. Fetching data from Maximo
            # 2. Updating fitness certificates
            # 3. Syncing branding data
            # 4. Updating mileage data
            # 5. Refreshing cleaning slots
            
            # For now, we'll just update the timestamp
            self.last_data_sync = datetime.now().isoformat()
            
            logger.info("Data synchronization completed")
            
        except Exception as e:
            logger.error(f"Error in data synchronization: {e}")
            self.system_health = "degraded"
    
    def _system_health_check(self):
        """Perform system health check"""
        try:
            logger.debug("Performing system health check...")
            
            health_issues = []
            
            # Check database connection
            try:
                self.data_manager.get_all_data()
            except Exception as e:
                health_issues.append(f"Database connection failed: {e}")
            
            # Check decision engine
            try:
                self.decision_engine.analyze_train_states()
            except Exception as e:
                health_issues.append(f"Decision engine failed: {e}")
            
            # Check ML system
            try:
                self.ml_system.get_model_performance_summary()
            except Exception as e:
                health_issues.append(f"ML system failed: {e}")
            
            # Update system health
            if health_issues:
                self.system_health = "degraded"
                logger.warning(f"System health issues detected: {health_issues}")
            else:
                self.system_health = "healthy"
            
            logger.debug("System health check completed")
            
        except Exception as e:
            logger.error(f"Error in system health check: {e}")
            self.system_health = "degraded"
    
    def _ml_model_retraining(self):
        """Retrain ML models with new feedback data"""
        try:
            logger.info("Starting ML model retraining...")
            
            success = self.ml_system.retrain_models(min_feedback_samples=50)
            
            if success:
                logger.info("ML model retraining completed successfully")
            else:
                logger.info("ML model retraining skipped - insufficient feedback data")
            
        except Exception as e:
            logger.error(f"Error in ML model retraining: {e}")
    
    def _system_backup(self):
        """Create system backup"""
        try:
            logger.info("Creating system backup...")
            
            # Get all system data
            backup_data = {
                'system_state': {
                    'last_optimization': self.last_optimization,
                    'last_data_sync': self.last_data_sync,
                    'system_health': self.system_health,
                    'optimization_history': self.optimization_history
                },
                'data': self.data_manager.get_all_data(),
                'timestamp': datetime.now().isoformat()
            }
            
            # Create backup
            backup_file = create_backup(backup_data, "backups")
            
            if backup_file:
                logger.info(f"System backup created: {backup_file}")
            else:
                logger.error("Failed to create system backup")
            
        except Exception as e:
            logger.error(f"Error in system backup: {e}")
    
    def _data_cleanup(self):
        """Clean up old data and logs"""
        try:
            logger.info("Starting data cleanup...")
            
            # Clean up old log files (keep last 30 days)
            log_dir = "logs"
            if os.path.exists(log_dir):
                cutoff_date = datetime.now() - timedelta(days=30)
                for filename in os.listdir(log_dir):
                    file_path = os.path.join(log_dir, filename)
                    if os.path.isfile(file_path):
                        file_time = datetime.fromtimestamp(os.path.getmtime(file_path))
                        if file_time < cutoff_date:
                            os.remove(file_path)
                            logger.debug(f"Removed old log file: {filename}")
            
            # Clean up old backup files (keep last 7 days)
            backup_dir = "backups"
            if os.path.exists(backup_dir):
                cutoff_date = datetime.now() - timedelta(days=7)
                for filename in os.listdir(backup_dir):
                    file_path = os.path.join(backup_dir, filename)
                    if os.path.isfile(file_path):
                        file_time = datetime.fromtimestamp(os.path.getmtime(file_path))
                        if file_time < cutoff_date:
                            os.remove(file_path)
                            logger.debug(f"Removed old backup file: {filename}")
            
            logger.info("Data cleanup completed")
            
        except Exception as e:
            logger.error(f"Error in data cleanup: {e}")
    
    def _export_optimization_results(self, optimization_result):
        """Export optimization results to file"""
        try:
            export_data = {
                'timestamp': datetime.now().isoformat(),
                'decisions': {
                    train_id: {
                        'assigned_category': decision.assigned_category,
                        'assigned_bay': decision.assigned_bay,
                        'confidence_score': decision.confidence_score,
                        'explanation': decision.explanation
                    }
                    for train_id, decision in optimization_result.decisions.items()
                },
                'summary': self.decision_engine.get_decision_summary(optimization_result),
                'alerts': optimization_result.alerts,
                'constraint_violations': optimization_result.constraint_violations,
                'cost_impact': optimization_result.cost_impact
            }
            
            # Create exports directory if it doesn't exist
            os.makedirs("exports", exist_ok=True)
            
            # Save to file
            filename = f"optimization_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            filepath = os.path.join("exports", filename)
            
            with open(filepath, 'w') as f:
                json.dump(export_data, f, indent=2)
            
            logger.info(f"Optimization results exported to: {filepath}")
            
        except Exception as e:
            logger.error(f"Error exporting optimization results: {e}")
    
    def _send_alerts(self, alerts: List[str]):
        """Send alerts to relevant stakeholders"""
        try:
            logger.warning(f"Sending alerts: {alerts}")
            
            # In a production system, this would send alerts via:
            # - Email notifications
            # - SMS alerts
            # - Slack/Teams messages
            # - Dashboard notifications
            
            # For now, just log the alerts
            for alert in alerts:
                logger.warning(f"ALERT: {alert}")
            
        except Exception as e:
            logger.error(f"Error sending alerts: {e}")
    
    def get_system_status(self) -> Dict[str, Any]:
        """Get current system status"""
        return {
            'status': 'running' if self.running else 'stopped',
            'system_health': self.system_health,
            'last_optimization': self.last_optimization,
            'last_data_sync': self.last_data_sync,
            'optimization_history_length': len(self.optimization_history),
            'uptime': self._get_uptime(),
            'timestamp': datetime.now().isoformat()
        }
    
    def _get_uptime(self) -> str:
        """Get system uptime"""
        if hasattr(self, '_start_time'):
            uptime = datetime.now() - self._start_time
            return str(uptime).split('.')[0]  # Remove microseconds
        return "Unknown"
    
    def shutdown(self):
        """Shutdown the system gracefully"""
        try:
            logger.info("Shutting down Kochi Metro AI system...")
            
            self.running = False
            
            # Wait for scheduler thread to finish
            if self.scheduler_thread and self.scheduler_thread.is_alive():
                self.scheduler_thread.join(timeout=5)
            
            # Create final backup
            self._system_backup()
            
            logger.info("Kochi Metro AI system shutdown completed")
            
        except Exception as e:
            logger.error(f"Error during shutdown: {e}")

def main():
    """Main entry point"""
    try:
        # Create and start the system
        system = KochiMetroAISystem()
        system._start_time = datetime.now()  # Set start time
        
        # Start the system
        system.start()
        
    except KeyboardInterrupt:
        logger.info("Received keyboard interrupt, shutting down...")
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
