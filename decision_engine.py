"""
Decision Engine for Kochi Metro AI Decision Support System
Implements multi-objective optimization for train induction planning
"""
import logging
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
import json
from sqlalchemy import create_engine, text

from config import (
    metro_config, ml_config, OPTIMIZATION_CONSTRAINTS, 
    TRAIN_CATEGORIES, ALERT_THRESHOLDS
)
from utils import (
    setup_logging, calculate_mileage_balance, calculate_branding_exposure_score,
    calculate_maintenance_urgency, calculate_fitness_score, optimize_stabling_geometry,
    generate_decision_explanation, normalize_scores, calculate_cost_impact
)
from data_ingestion import DataIngestionManager

logger = setup_logging()

@dataclass
class TrainState:
    """Current state of a train"""
    train_id: str
    fitness_score: float
    maintenance_urgency: float
    branding_priority: float
    mileage_balance: float
    cleaning_needed: bool
    current_bay: Optional[str] = None
    last_service_date: Optional[datetime] = None

@dataclass
class DecisionResult:
    """Result of a decision for a train"""
    train_id: str
    assigned_category: str
    confidence_score: float
    factors: Dict[str, float]
    explanation: str
    assigned_bay: Optional[str] = None
    conflicts: List[str] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)

@dataclass
class OptimizationResult:
    """Complete optimization result"""
    decisions: Dict[str, DecisionResult]
    total_score: float
    constraint_violations: List[str] = field(default_factory=list)
    alerts: List[str] = field(default_factory=list)
    cost_impact: Dict[str, float] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)

class DecisionEngine:
    """Main decision engine for train induction planning"""
    
    def __init__(self):
        self.data_manager = DataIngestionManager()
        self.engine = create_engine(f"sqlite:///kochi_metro.db")
        self.historical_decisions = []
        self.ml_model = None  # Will be loaded from ml_feedback module
        
    def analyze_train_states(self) -> Dict[str, TrainState]:
        """Analyze current state of all trains"""
        try:
            data = self.data_manager.get_all_data()
            train_states = {}
            
            # Get all unique train IDs
            all_train_ids = set()
            for cert in data.get('fitness_certificates', []):
                all_train_ids.add(cert['train_id'])
            for job in data.get('job_cards', []):
                all_train_ids.add(job['train_id'])
            for branding in data.get('branding_data', []):
                all_train_ids.add(branding['train_id'])
            for mileage in data.get('mileage_data', []):
                all_train_ids.add(mileage['train_id'])
            
            # Analyze each train
            for train_id in all_train_ids:
                train_state = self._analyze_single_train(train_id, data)
                if train_state:
                    train_states[train_id] = train_state
            
            logger.info(f"Analyzed {len(train_states)} train states")
            return train_states
            
        except Exception as e:
            logger.error(f"Error analyzing train states: {e}")
            return {}
    
    def _analyze_single_train(self, train_id: str, data: Dict[str, Any]) -> Optional[TrainState]:
        """Analyze state of a single train"""
        try:
            # Get fitness certificates for this train
            fitness_certs = {}
            for cert in data.get('fitness_certificates', []):
                if cert['train_id'] == train_id:
                    cert_type = cert['certificate_type']
                    expiry_date = datetime.fromisoformat(cert['expiry_date'])
                    status = 'valid' if expiry_date > datetime.now() else 'expired'
                    fitness_certs[cert_type] = {
                        'status': status,
                        'expiry_date': expiry_date
                    }
            
            fitness_score = calculate_fitness_score(fitness_certs)
            
            # Get job cards for this train
            job_cards = [
                job for job in data.get('job_cards', [])
                if job['train_id'] == train_id
            ]
            maintenance_urgency = calculate_maintenance_urgency(job_cards)
            
            # Get branding data for this train
            branding_data = None
            for branding in data.get('branding_data', []):
                if branding['train_id'] == train_id:
                    branding_data = branding
                    break
            
            branding_priority = calculate_branding_exposure_score(branding_data) if branding_data else 0.0
            
            # Get mileage data for this train
            mileage_data = None
            for mileage in data.get('mileage_data', []):
                if mileage['train_id'] == train_id:
                    mileage_data = mileage
                    break
            
            # Calculate mileage balance (simplified - will be refined with full fleet data)
            mileage_balance = 0.5  # Default neutral score
            if mileage_data:
                current_mileage = mileage_data['current_mileage']
                # This will be refined when we have full fleet mileage data
                mileage_balance = min(current_mileage / 100000, 1.0)  # Normalize to 0-1
            
            # Determine if cleaning is needed (simplified logic)
            cleaning_needed = False
            if branding_data:
                exposure_ratio = branding_data['current_exposure_hours'] / branding_data['target_exposure_hours']
                if exposure_ratio > 0.8:  # High exposure might need cleaning
                    cleaning_needed = True
            
            # Get current bay assignment
            current_bay = None
            for bay in data.get('stabling_bays', []):
                if bay['current_train'] == train_id:
                    current_bay = bay['bay_id']
                    break
            
            return TrainState(
                train_id=train_id,
                fitness_score=fitness_score,
                maintenance_urgency=maintenance_urgency,
                branding_priority=branding_priority,
                mileage_balance=mileage_balance,
                cleaning_needed=cleaning_needed,
                current_bay=current_bay
            )
            
        except Exception as e:
            logger.error(f"Error analyzing train {train_id}: {e}")
            return None
    
    def optimize_induction_plan(self, train_states: Dict[str, TrainState]) -> OptimizationResult:
        """Optimize train induction plan using multi-objective optimization"""
        try:
            logger.info("Starting induction plan optimization")
            
            # Initialize results
            decisions = {}
            constraint_violations = []
            alerts = []
            
            # Calculate scores for each train
            train_scores = {}
            for train_id, state in train_states.items():
                scores = self._calculate_train_scores(train_id, state)
                train_scores[train_id] = scores
            
            # Apply constraints and categorize trains
            categorized_trains = self._apply_constraints(train_scores, train_states)
            
            # Generate decisions for each train
            for train_id, category in categorized_trains.items():
                decision = self._generate_decision(train_id, category, train_scores[train_id], train_states[train_id])
                decisions[train_id] = decision
            
            # Optimize stabling geometry
            self._optimize_stabling_assignments(decisions, train_states)
            
            # Calculate total optimization score
            total_score = self._calculate_total_score(decisions, train_scores)
            
            # Check for constraint violations
            constraint_violations = self._check_constraint_violations(decisions)
            
            # Generate alerts
            alerts = self._generate_alerts(train_states, decisions)
            
            # Calculate cost impact
            cost_impact = calculate_cost_impact(
                {train_id: decision.assigned_category for train_id, decision in decisions.items()},
                {}  # Historical data would be passed here
            )
            
            # Create metadata
            metadata = {
                'optimization_timestamp': datetime.now().isoformat(),
                'total_trains': len(train_states),
                'revenue_trains': sum(1 for d in decisions.values() if d.assigned_category == 'revenue_service'),
                'standby_trains': sum(1 for d in decisions.values() if d.assigned_category == 'standby'),
                'maintenance_trains': sum(1 for d in decisions.values() if d.assigned_category == 'maintenance'),
                'cleaning_trains': sum(1 for d in decisions.values() if d.assigned_category == 'cleaning')
            }
            
            result = OptimizationResult(
                decisions=decisions,
                total_score=total_score,
                constraint_violations=constraint_violations,
                alerts=alerts,
                cost_impact=cost_impact,
                metadata=metadata
            )
            
            logger.info(f"Optimization completed. Total score: {total_score:.3f}")
            return result
            
        except Exception as e:
            logger.error(f"Error in optimization: {e}")
            raise
    
    def _calculate_train_scores(self, train_id: str, state: TrainState) -> Dict[str, float]:
        """Calculate optimization scores for a train"""
        scores = {}
        
        # Service readiness score (fitness + maintenance)
        service_readiness = (state.fitness_score * 0.7 + (1 - state.maintenance_urgency) * 0.3)
        scores['service_readiness'] = service_readiness
        
        # Reliability score (based on fitness and maintenance history)
        reliability = state.fitness_score * 0.8 + (1 - state.maintenance_urgency) * 0.2
        scores['reliability'] = reliability
        
        # Cost efficiency score (mileage balance + maintenance optimization)
        cost_efficiency = state.mileage_balance * 0.6 + (1 - state.maintenance_urgency) * 0.4
        scores['cost_efficiency'] = cost_efficiency
        
        # Branding exposure score
        scores['branding_exposure'] = state.branding_priority
        
        # Overall score (weighted combination)
        overall_score = (
            service_readiness * ml_config.SERVICE_READINESS_WEIGHT +
            reliability * ml_config.RELIABILITY_WEIGHT +
            cost_efficiency * ml_config.COST_WEIGHT +
            state.branding_priority * ml_config.BRANDING_WEIGHT
        )
        scores['overall'] = overall_score
        
        return scores
    
    def _apply_constraints(self, train_scores: Dict[str, Dict[str, float]], 
                          train_states: Dict[str, TrainState]) -> Dict[str, str]:
        """Apply operational constraints to categorize trains"""
        categorized = {}
        
        # Sort trains by overall score
        sorted_trains = sorted(
            train_scores.items(),
            key=lambda x: x[1]['overall'],
            reverse=True
        )
        
        # Initialize counters
        revenue_count = 0
        maintenance_count = 0
        cleaning_count = 0
        
        # Categorize trains based on constraints
        for train_id, scores in sorted_trains:
            state = train_states[train_id]
            
            # Check if train needs maintenance (high priority)
            if state.maintenance_urgency > 0.7 or state.fitness_score < 0.5:
                if maintenance_count < OPTIMIZATION_CONSTRAINTS['MAX_MAINTENANCE_TRAINS']:
                    categorized[train_id] = 'maintenance'
                    maintenance_count += 1
                    continue
            
            # Check if train needs cleaning
            if state.cleaning_needed and cleaning_count < OPTIMIZATION_CONSTRAINTS['MAX_CLEANING_TRAINS']:
                categorized[train_id] = 'cleaning'
                cleaning_count += 1
                continue
            
            # Assign to revenue service if we haven't met minimum
            if revenue_count < OPTIMIZATION_CONSTRAINTS['MIN_REVENUE_TRAINS']:
                categorized[train_id] = 'revenue_service'
                revenue_count += 1
                continue
            
            # Assign remaining trains to standby
            categorized[train_id] = 'standby'
        
        return categorized
    
    def _generate_decision(self, train_id: str, category: str, scores: Dict[str, float], 
                          state: TrainState) -> DecisionResult:
        """Generate detailed decision for a train"""
        # Calculate confidence score
        confidence_score = scores['overall']
        
        # Generate explanation
        explanation = generate_decision_explanation(train_id, category, scores)
        
        # Check for conflicts
        conflicts = []
        if state.fitness_score < 0.5 and category == 'revenue_service':
            conflicts.append("Low fitness score for revenue service")
        if state.maintenance_urgency > 0.8 and category != 'maintenance':
            conflicts.append("High maintenance urgency not addressed")
        
        # Generate recommendations
        recommendations = []
        if state.fitness_score < 0.7:
            recommendations.append("Schedule fitness certificate renewal")
        if state.maintenance_urgency > 0.6:
            recommendations.append("Prioritize maintenance tasks")
        if state.branding_priority < 0.5:
            recommendations.append("Increase branding exposure")
        
        return DecisionResult(
            train_id=train_id,
            assigned_category=category,
            confidence_score=confidence_score,
            factors=scores,
            explanation=explanation,
            conflicts=conflicts,
            recommendations=recommendations
        )
    
    def _optimize_stabling_assignments(self, decisions: Dict[str, DecisionResult], 
                                     train_states: Dict[str, TrainState]):
        """Optimize stabling bay assignments to minimize shunting"""
        try:
            # Get available stabling bays
            data = self.data_manager.get_all_data()
            bay_positions = {}
            
            for bay in data.get('stabling_bays', []):
                bay_positions[bay['bay_id']] = {
                    'bay_type': bay['bay_type'],
                    'position_x': bay['position_x'],
                    'position_y': bay['position_y'],
                    'distance_to_revenue_line': bay['distance_to_revenue_line'],
                    'available': bay['available']
                }
            
            # Assign bays based on category
            for train_id, decision in decisions.items():
                state = train_states[train_id]
                
                # Find best bay for this category
                best_bay = self._find_best_bay(decision.assigned_category, bay_positions, state.current_bay)
                
                if best_bay:
                    decision.assigned_bay = best_bay
                    bay_positions[best_bay]['available'] = False
                    
        except Exception as e:
            logger.error(f"Error optimizing stabling assignments: {e}")
    
    def _find_best_bay(self, category: str, bay_positions: Dict[str, Dict[str, Any]], 
                      current_bay: Optional[str]) -> Optional[str]:
        """Find the best bay for a given category"""
        available_bays = [
            bay_id for bay_id, info in bay_positions.items()
            if info['available']
        ]
        
        if not available_bays:
            return None
        
        # Prefer current bay if available and suitable
        if current_bay and current_bay in available_bays:
            return current_bay
        
        # Find bay with shortest distance to revenue line for revenue service
        if category == 'revenue_service':
            return min(available_bays, 
                      key=lambda bay: bay_positions[bay]['distance_to_revenue_line'])
        
        # For other categories, return first available
        return available_bays[0] if available_bays else None
    
    def _calculate_total_score(self, decisions: Dict[str, DecisionResult], 
                             train_scores: Dict[str, Dict[str, float]]) -> float:
        """Calculate total optimization score"""
        total_score = 0.0
        count = 0
        
        for train_id, decision in decisions.items():
            if train_id in train_scores:
                total_score += train_scores[train_id]['overall']
                count += 1
        
        return total_score / count if count > 0 else 0.0
    
    def _check_constraint_violations(self, decisions: Dict[str, DecisionResult]) -> List[str]:
        """Check for constraint violations"""
        violations = []
        
        # Count trains in each category
        category_counts = {}
        for decision in decisions.values():
            category = decision.assigned_category
            category_counts[category] = category_counts.get(category, 0) + 1
        
        # Check minimum revenue trains
        revenue_count = category_counts.get('revenue_service', 0)
        if revenue_count < OPTIMIZATION_CONSTRAINTS['MIN_REVENUE_TRAINS']:
            violations.append(f"Insufficient revenue trains: {revenue_count}/{OPTIMIZATION_CONSTRAINTS['MIN_REVENUE_TRAINS']}")
        
        # Check maximum maintenance trains
        maintenance_count = category_counts.get('maintenance', 0)
        if maintenance_count > OPTIMIZATION_CONSTRAINTS['MAX_MAINTENANCE_TRAINS']:
            violations.append(f"Too many maintenance trains: {maintenance_count}/{OPTIMIZATION_CONSTRAINTS['MAX_MAINTENANCE_TRAINS']}")
        
        # Check minimum standby trains
        standby_count = category_counts.get('standby', 0)
        if standby_count < OPTIMIZATION_CONSTRAINTS['MIN_STANDBY_TRAINS']:
            violations.append(f"Insufficient standby trains: {standby_count}/{OPTIMIZATION_CONSTRAINTS['MIN_STANDBY_TRAINS']}")
        
        return violations
    
    def _generate_alerts(self, train_states: Dict[str, TrainState], 
                        decisions: Dict[str, DecisionResult]) -> List[str]:
        """Generate alerts based on current state"""
        alerts = []
        
        # Check fitness certificate coverage
        low_fitness_count = sum(1 for state in train_states.values() if state.fitness_score < 0.8)
        fitness_ratio = low_fitness_count / len(train_states) if train_states else 0
        
        if fitness_ratio > (1 - ALERT_THRESHOLDS['LOW_FITNESS_CERTIFICATES']):
            alerts.append(f"Low fitness certificate coverage: {fitness_ratio:.1%}")
        
        # Check maintenance backlog
        high_maintenance_count = sum(1 for state in train_states.values() if state.maintenance_urgency > 0.7)
        maintenance_ratio = high_maintenance_count / len(train_states) if train_states else 0
        
        if maintenance_ratio > ALERT_THRESHOLDS['HIGH_MAINTENANCE_BACKLOG']:
            alerts.append(f"High maintenance backlog: {maintenance_ratio:.1%}")
        
        # Check branding exposure
        low_branding_count = sum(1 for state in train_states.values() if state.branding_priority < 0.5)
        branding_ratio = low_branding_count / len(train_states) if train_states else 0
        
        if branding_ratio > (1 - ALERT_THRESHOLDS['LOW_BRANDING_EXPOSURE']):
            alerts.append(f"Low branding exposure: {branding_ratio:.1%}")
        
        return alerts
    
    def run_what_if_simulation(self, base_decisions: Dict[str, DecisionResult], 
                              changes: Dict[str, Any]) -> OptimizationResult:
        """Run what-if simulation with modified parameters"""
        try:
            logger.info("Running what-if simulation")
            
            # Create modified train states based on changes
            modified_states = self._apply_simulation_changes(base_decisions, changes)
            
            # Re-run optimization with modified states
            result = self.optimize_induction_plan(modified_states)
            
            # Add simulation metadata
            result.metadata['simulation_type'] = 'what_if'
            result.metadata['changes_applied'] = changes
            
            return result
            
        except Exception as e:
            logger.error(f"Error in what-if simulation: {e}")
            raise
    
    def _apply_simulation_changes(self, base_decisions: Dict[str, DecisionResult], 
                                 changes: Dict[str, Any]) -> Dict[str, TrainState]:
        """Apply changes to create modified train states for simulation"""
        # This is a simplified implementation
        # In a full implementation, this would modify the actual train states
        # based on the simulation parameters
        
        # For now, return the current train states
        return self.analyze_train_states()
    
    def get_decision_summary(self, result: OptimizationResult) -> Dict[str, Any]:
        """Generate a summary of the optimization result"""
        summary = {
            'total_trains': len(result.decisions),
            'category_distribution': {},
            'average_confidence': 0.0,
            'constraint_violations': len(result.constraint_violations),
            'alerts': len(result.alerts),
            'total_cost': sum(result.cost_impact.values()),
            'optimization_score': result.total_score
        }
        
        # Calculate category distribution
        for decision in result.decisions.values():
            category = decision.assigned_category
            summary['category_distribution'][category] = summary['category_distribution'].get(category, 0) + 1
        
        # Calculate average confidence
        confidences = [decision.confidence_score for decision in result.decisions.values()]
        summary['average_confidence'] = np.mean(confidences) if confidences else 0.0
        
        return summary
