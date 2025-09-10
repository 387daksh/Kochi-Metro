"""
Utility functions for Kochi Metro AI Decision Support System
"""
import logging
import os
import json
import pandas as pd
import numpy as np
from datetime import datetime, timedelta, time
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import asdict
import hashlib
import re

from config import logging_config, metro_config

def setup_logging() -> logging.Logger:
    """Setup logging configuration"""
    # Create logs directory if it doesn't exist
    os.makedirs(os.path.dirname(logging_config.LOG_FILE), exist_ok=True)
    
    # Configure logging
    logging.basicConfig(
        level=getattr(logging, logging_config.LOG_LEVEL),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(logging_config.LOG_FILE),
            logging.StreamHandler()
        ]
    )
    
    return logging.getLogger(__name__)

def validate_train_id(train_id: str) -> bool:
    """Validate train ID format (e.g., KM001, KM002, etc.)"""
    pattern = r'^KM\d{3}$'
    return bool(re.match(pattern, train_id))

def validate_fitness_certificate(cert_data: Dict[str, Any]) -> bool:
    """Validate fitness certificate data"""
    required_fields = ['train_id', 'certificate_type', 'issue_date', 'expiry_date', 'status']
    
    if not all(field in cert_data for field in required_fields):
        return False
    
    # Validate dates
    try:
        issue_date = pd.to_datetime(cert_data['issue_date'])
        expiry_date = pd.to_datetime(cert_data['expiry_date'])
        
        if issue_date >= expiry_date:
            return False
            
    except (ValueError, TypeError):
        return False
    
    return True

def validate_job_card(job_card: Dict[str, Any]) -> bool:
    """Validate job card data"""
    required_fields = ['train_id', 'job_id', 'status', 'priority', 'created_date']
    
    if not all(field in job_card for field in required_fields):
        return False
    
    # Validate status
    valid_statuses = ['open', 'closed', 'in_progress', 'pending_parts']
    if job_card['status'] not in valid_statuses:
        return False
    
    return True

def calculate_mileage_balance(train_mileages: Dict[str, float]) -> Dict[str, float]:
    """Calculate mileage balance metrics"""
    if not train_mileages:
        return {}
    
    mileages = list(train_mileages.values())
    mean_mileage = np.mean(mileages)
    std_mileage = np.std(mileages)
    
    balance_metrics = {
        'mean_mileage': mean_mileage,
        'std_mileage': std_mileage,
        'variance': std_mileage / mean_mileage if mean_mileage > 0 else 0,
        'min_mileage': min(mileages),
        'max_mileage': max(mileages),
        'mileage_range': max(mileages) - min(mileages)
    }
    
    return balance_metrics

def calculate_branding_exposure_score(branding_data: Dict[str, Any]) -> float:
    """Calculate branding exposure score (0-1)"""
    if not branding_data:
        return 0.0
    
    current_hours = branding_data.get('current_exposure_hours', 0)
    target_hours = branding_data.get('target_exposure_hours', metro_config.MIN_BRANDING_EXPOSURE)
    
    if target_hours <= 0:
        return 0.0
    
    score = min(current_hours / target_hours, 1.0)
    return score

def calculate_maintenance_urgency(job_cards: List[Dict[str, Any]]) -> float:
    """Calculate maintenance urgency score (0-1)"""
    if not job_cards:
        return 0.0
    
    # Count high priority open jobs
    high_priority_open = sum(
        1 for job in job_cards 
        if job.get('status') == 'open' and job.get('priority') == 'high'
    )
    
    # Count all open jobs
    total_open = sum(1 for job in job_cards if job.get('status') == 'open')
    
    if total_open == 0:
        return 0.0
    
    urgency_score = high_priority_open / total_open
    return min(urgency_score, 1.0)

def calculate_fitness_score(fitness_certs: Dict[str, Any]) -> float:
    """Calculate overall fitness score (0-1)"""
    if not fitness_certs:
        return 0.0
    
    valid_certs = 0
    total_certs = 0
    
    for cert_type, cert_data in fitness_certs.items():
        if cert_data.get('status') == 'valid':
            valid_certs += 1
        total_certs += 1
    
    if total_certs == 0:
        return 0.0
    
    return valid_certs / total_certs

def optimize_stabling_geometry(trains: List[str], bay_positions: Dict[str, Dict[str, Any]]) -> Dict[str, str]:
    """Optimize stabling bay assignments to minimize shunting"""
    assignments = {}
    
    # Simple greedy algorithm - assign trains to nearest available bays
    for train_id in trains:
        best_bay = None
        min_distance = float('inf')
        
        for bay_id, bay_info in bay_positions.items():
            if bay_info.get('available', False):
                distance = bay_info.get('distance_to_revenue_line', float('inf'))
                if distance < min_distance:
                    min_distance = distance
                    best_bay = bay_id
        
        if best_bay:
            assignments[train_id] = best_bay
            bay_positions[best_bay]['available'] = False
    
    return assignments

def generate_decision_explanation(train_id: str, decision: str, factors: Dict[str, float]) -> str:
    """Generate human-readable explanation for a decision"""
    explanation = f"Train {train_id} assigned to {decision} based on:\n"
    
    # Sort factors by importance
    sorted_factors = sorted(factors.items(), key=lambda x: x[1], reverse=True)
    
    for factor, score in sorted_factors:
        if score > 0:
            explanation += f"- {factor.replace('_', ' ').title()}: {score:.2f}\n"
    
    return explanation

def calculate_energy_consumption(shunting_moves: int) -> float:
    """Calculate energy consumption for shunting operations (kWh)"""
    # Estimated energy per shunting move
    ENERGY_PER_MOVE = 15.0  # kWh
    
    return shunting_moves * ENERGY_PER_MOVE

def calculate_cost_impact(decisions: Dict[str, str], historical_data: Dict[str, Any]) -> Dict[str, float]:
    """Calculate cost impact of decisions"""
    costs = {
        'maintenance_cost': 0.0,
        'energy_cost': 0.0,
        'branding_penalty': 0.0,
        'punctuality_impact': 0.0
    }
    
    # Calculate maintenance cost impact
    maintenance_trains = sum(1 for decision in decisions.values() if decision == 'maintenance')
    costs['maintenance_cost'] = maintenance_trains * 50000  # Rs. 50,000 per maintenance train
    
    # Calculate energy cost (simplified)
    costs['energy_cost'] = calculate_energy_consumption(len(decisions)) * 8.0  # Rs. 8/kWh
    
    # Calculate branding penalty (simplified)
    revenue_trains = sum(1 for decision in decisions.values() if decision == 'revenue_service')
    if revenue_trains < 20:  # Below minimum requirement
        costs['branding_penalty'] = (20 - revenue_trains) * 10000  # Rs. 10,000 per train short
    
    return costs

def validate_time_window(current_time: time) -> bool:
    """Check if current time is within decision window"""
    return metro_config.DECISION_WINDOW_START <= current_time <= metro_config.DECISION_WINDOW_END

def create_data_hash(data: Dict[str, Any]) -> str:
    """Create hash for data validation"""
    data_str = json.dumps(data, sort_keys=True)
    return hashlib.md5(data_str.encode()).hexdigest()

def normalize_scores(scores: Dict[str, float]) -> Dict[str, float]:
    """Normalize scores to 0-1 range"""
    if not scores:
        return {}
    
    min_score = min(scores.values())
    max_score = max(scores.values())
    
    if max_score == min_score:
        return {k: 0.5 for k in scores.keys()}
    
    normalized = {}
    for key, value in scores.items():
        normalized[key] = (value - min_score) / (max_score - min_score)
    
    return normalized

def calculate_confidence_interval(predictions: List[float], confidence: float = 0.95) -> Tuple[float, float]:
    """Calculate confidence interval for predictions"""
    if not predictions:
        return (0.0, 0.0)
    
    mean_pred = np.mean(predictions)
    std_pred = np.std(predictions)
    
    # Z-score for confidence level
    z_scores = {0.90: 1.645, 0.95: 1.96, 0.99: 2.576}
    z = z_scores.get(confidence, 1.96)
    
    margin_of_error = z * (std_pred / np.sqrt(len(predictions)))
    
    return (mean_pred - margin_of_error, mean_pred + margin_of_error)

def format_timestamp(timestamp: datetime) -> str:
    """Format timestamp for display"""
    return timestamp.strftime("%Y-%m-%d %H:%M:%S IST")

def parse_excel_data(file_path: str) -> pd.DataFrame:
    """Parse Excel file data"""
    try:
        if file_path.endswith('.xlsx'):
            return pd.read_excel(file_path, engine='openpyxl')
        elif file_path.endswith('.xls'):
            return pd.read_excel(file_path, engine='xlrd')
        else:
            raise ValueError("Unsupported file format")
    except Exception as e:
        logging.error(f"Error parsing Excel file {file_path}: {e}")
        return pd.DataFrame()

def export_to_excel(data: pd.DataFrame, file_path: str) -> bool:
    """Export data to Excel file"""
    try:
        data.to_excel(file_path, index=False, engine='openpyxl')
        return True
    except Exception as e:
        logging.error(f"Error exporting to Excel {file_path}: {e}")
        return False

def create_backup(data: Dict[str, Any], backup_dir: str = "backups") -> str:
    """Create backup of current data"""
    os.makedirs(backup_dir, exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_file = os.path.join(backup_dir, f"backup_{timestamp}.json")
    
    try:
        with open(backup_file, 'w') as f:
            json.dump(data, f, indent=2, default=str)
        return backup_file
    except Exception as e:
        logging.error(f"Error creating backup: {e}")
        return ""

def load_backup(backup_file: str) -> Dict[str, Any]:
    """Load data from backup file"""
    try:
        with open(backup_file, 'r') as f:
            return json.load(f)
    except Exception as e:
        logging.error(f"Error loading backup {backup_file}: {e}")
        return {}
