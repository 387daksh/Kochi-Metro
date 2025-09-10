"""
Configuration settings for Kochi Metro AI Decision Support System
"""
import os
from typing import Dict, List, Any
from dataclasses import dataclass
from datetime import time, timedelta

@dataclass
class MetroConfig:
    """Metro system configuration"""
    TOTAL_TRAINSETS: int = 25
    FUTURE_TRAINSETS: int = 40  # By 2027
    DEPOTS: int = 1
    FUTURE_DEPOTS: int = 2  # By 2027
    DECISION_WINDOW_START: time = time(21, 0)  # 21:00 IST
    DECISION_WINDOW_END: time = time(23, 0)    # 23:00 IST
    REVENUE_SERVICE_START: time = time(6, 0)   # 06:00 IST
    PUNCTUALITY_TARGET: float = 0.995  # 99.5%
    
    # Maintenance intervals (in km)
    BOGIE_INSPECTION_INTERVAL: int = 50000
    BRAKE_PAD_REPLACEMENT_INTERVAL: int = 25000
    HVAC_SERVICE_INTERVAL: int = 30000
    
    # Branding exposure requirements (hours per month)
    MIN_BRANDING_EXPOSURE: int = 720  # 30 days * 24 hours
    
    # Cleaning slots
    CLEANING_SLOTS_PER_NIGHT: int = 8
    CLEANING_DURATION_HOURS: int = 4
    
    # Fitness certificate validity periods (days)
    ROLLING_STOCK_VALIDITY: int = 30
    SIGNALLING_VALIDITY: int = 15
    TELECOM_VALIDITY: int = 7

@dataclass
class DatabaseConfig:
    """Database configuration"""
    SQLITE_DB_PATH: str = "kochi_metro.db"
    MONGODB_URI: str = "mongodb://localhost:27017/kochi_metro"
    REDIS_URI: str = "redis://localhost:6379"
    
    # Maximo integration
    MAXIMO_BASE_URL: str = "https://maximo.kochi-metro.com"
    MAXIMO_USERNAME: str = os.getenv("MAXIMO_USERNAME", "")
    MAXIMO_PASSWORD: str = os.getenv("MAXIMO_PASSWORD", "")

@dataclass
class MLConfig:
    """Machine Learning configuration"""
    MODEL_PATH: str = "models/"
    TRAINING_DATA_PATH: str = "data/training/"
    FEEDBACK_DATA_PATH: str = "data/feedback/"
    
    # Model parameters
    RANDOM_STATE: int = 42
    TEST_SIZE: float = 0.2
    VALIDATION_SIZE: float = 0.1
    
    # Optimization weights
    SERVICE_READINESS_WEIGHT: float = 0.35
    RELIABILITY_WEIGHT: float = 0.25
    COST_WEIGHT: float = 0.20
    BRANDING_WEIGHT: float = 0.20

@dataclass
class APIConfig:
    """API configuration"""
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    DEBUG: bool = True
    RELOAD: bool = True
    
    # CORS settings
    ALLOWED_ORIGINS: List[str] = None
    
    def __post_init__(self):
        if self.ALLOWED_ORIGINS is None:
            self.ALLOWED_ORIGINS = [
                "http://localhost:3000",
                "http://localhost:8080",
                "https://kochi-metro.com"
            ]

@dataclass
class LoggingConfig:
    """Logging configuration"""
    LOG_LEVEL: str = "INFO"
    LOG_FILE: str = "logs/kochi_metro_ai.log"
    MAX_LOG_SIZE: int = 10 * 1024 * 1024  # 10MB
    BACKUP_COUNT: int = 5

# Global configuration instances
metro_config = MetroConfig()
db_config = DatabaseConfig()
ml_config = MLConfig()
api_config = APIConfig()
logging_config = LoggingConfig()

# Train set categories
TRAIN_CATEGORIES = {
    "REVENUE_SERVICE": "revenue_service",
    "STANDBY": "standby", 
    "MAINTENANCE": "maintenance",
    "CLEANING": "cleaning"
}

# Fitness certificate types
FITNESS_CERTIFICATE_TYPES = {
    "ROLLING_STOCK": "rolling_stock",
    "SIGNALLING": "signalling",
    "TELECOM": "telecom"
}

# Job card statuses
JOB_CARD_STATUSES = {
    "OPEN": "open",
    "CLOSED": "closed",
    "IN_PROGRESS": "in_progress",
    "PENDING_PARTS": "pending_parts"
}

# Branding priority levels
BRANDING_PRIORITIES = {
    "HIGH": "high",
    "MEDIUM": "medium", 
    "LOW": "low",
    "NONE": "none"
}

# Stabling bay types
STABLING_BAY_TYPES = {
    "REVENUE_READY": "revenue_ready",
    "MAINTENANCE": "maintenance",
    "CLEANING": "cleaning",
    "INSPECTION": "inspection"
}

# Optimization constraints
OPTIMIZATION_CONSTRAINTS = {
    "MIN_REVENUE_TRAINS": 20,  # Minimum trains for revenue service
    "MAX_MAINTENANCE_TRAINS": 3,  # Maximum trains in maintenance
    "MIN_STANDBY_TRAINS": 2,  # Minimum standby trains
    "MAX_CLEANING_TRAINS": 8,  # Maximum trains in cleaning
}

# Alert thresholds
ALERT_THRESHOLDS = {
    "LOW_FITNESS_CERTIFICATES": 0.8,  # Alert if <80% trains have valid certificates
    "HIGH_MAINTENANCE_BACKLOG": 0.3,  # Alert if >30% trains need maintenance
    "LOW_BRANDING_EXPOSURE": 0.7,  # Alert if <70% branding targets met
    "MILEAGE_IMBALANCE": 0.2,  # Alert if mileage variance >20%
}

