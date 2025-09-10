"""
Machine Learning Feedback Module for Kochi Metro AI Decision Support System
Handles model training, prediction, and learning from historical outcomes
"""
import logging
import numpy as np
import pandas as pd
import pickle
import json
import os
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.metrics import mean_squared_error, accuracy_score, classification_report
from sklearn.preprocessing import StandardScaler, LabelEncoder
import joblib

from config import ml_config
from utils import setup_logging, normalize_scores, calculate_confidence_interval
from decision_engine import DecisionResult, OptimizationResult

logger = setup_logging()

@dataclass
class TrainingData:
    """Training data structure"""
    features: np.ndarray
    targets: np.ndarray
    feature_names: List[str]
    target_names: List[str]
    metadata: Dict[str, Any]

@dataclass
class ModelPerformance:
    """Model performance metrics"""
    accuracy: float
    precision: float
    recall: float
    f1_score: float
    mse: float
    r2_score: float
    cross_val_score: float
    confidence_interval: Tuple[float, float]

@dataclass
class PredictionResult:
    """Prediction result structure"""
    train_id: str
    predicted_category: str
    confidence: float
    probabilities: Dict[str, float]
    feature_importance: Dict[str, float]
    uncertainty: float

class MLFeedbackSystem:
    """Machine Learning feedback system for continuous improvement"""
    
    def __init__(self):
        self.models = {}
        self.scalers = {}
        self.label_encoders = {}
        self.feature_names = []
        self.model_performance = {}
        self.training_history = []
        
        # Create model directory
        os.makedirs(ml_config.MODEL_PATH, exist_ok=True)
        os.makedirs(ml_config.TRAINING_DATA_PATH, exist_ok=True)
        os.makedirs(ml_config.FEEDBACK_DATA_PATH, exist_ok=True)
        
        # Load existing models if available
        self._load_existing_models()
    
    def _load_existing_models(self):
        """Load existing trained models"""
        try:
            model_files = {
                'category_predictor': 'category_predictor.pkl',
                'confidence_predictor': 'confidence_predictor.pkl',
                'maintenance_predictor': 'maintenance_predictor.pkl',
                'branding_predictor': 'branding_predictor.pkl'
            }
            
            for model_name, filename in model_files.items():
                model_path = os.path.join(ml_config.MODEL_PATH, filename)
                if os.path.exists(model_path):
                    self.models[model_name] = joblib.load(model_path)
                    logger.info(f"Loaded existing model: {model_name}")
                    
                    # Load corresponding scaler and encoder
                    scaler_path = os.path.join(ml_config.MODEL_PATH, f"{model_name}_scaler.pkl")
                    encoder_path = os.path.join(ml_config.MODEL_PATH, f"{model_name}_encoder.pkl")
                    
                    if os.path.exists(scaler_path):
                        self.scalers[model_name] = joblib.load(scaler_path)
                    if os.path.exists(encoder_path):
                        self.label_encoders[model_name] = joblib.load(encoder_path)
                        
        except Exception as e:
            logger.error(f"Error loading existing models: {e}")
    
    def prepare_training_data(self, historical_decisions: List[Dict[str, Any]], 
                            outcomes: List[Dict[str, Any]]) -> TrainingData:
        """Prepare training data from historical decisions and outcomes"""
        try:
            features = []
            targets = []
            feature_names = []
            
            for decision, outcome in zip(historical_decisions, outcomes):
                # Extract features from decision
                feature_vector = self._extract_features(decision)
                features.append(feature_vector)
                
                # Extract targets from outcome
                target_vector = self._extract_targets(outcome)
                targets.append(target_vector)
                
                # Store feature names (only once)
                if not feature_names:
                    feature_names = list(feature_vector.keys())
            
            # Convert to numpy arrays
            X = np.array([list(f.values()) for f in features])
            y = np.array(targets)
            
            # Define target names
            target_names = ['category_success', 'confidence_accuracy', 'maintenance_accuracy', 'branding_accuracy']
            
            metadata = {
                'num_samples': len(features),
                'num_features': len(feature_names),
                'feature_names': feature_names,
                'target_names': target_names,
                'prepared_at': datetime.now().isoformat()
            }
            
            return TrainingData(
                features=X,
                targets=y,
                feature_names=feature_names,
                target_names=target_names,
                metadata=metadata
            )
            
        except Exception as e:
            logger.error(f"Error preparing training data: {e}")
            raise
    
    def _extract_features(self, decision: Dict[str, Any]) -> Dict[str, float]:
        """Extract features from a decision"""
        features = {}
        
        # Basic train features
        train_id = decision.get('train_id', '')
        features['train_id_hash'] = hash(train_id) % 1000  # Simple hash
        
        # Decision factors
        factors = decision.get('factors', {})
        features['fitness_score'] = factors.get('fitness_score', 0.0)
        features['maintenance_urgency'] = factors.get('maintenance_urgency', 0.0)
        features['branding_priority'] = factors.get('branding_priority', 0.0)
        features['mileage_balance'] = factors.get('mileage_balance', 0.0)
        features['service_readiness'] = factors.get('service_readiness', 0.0)
        features['reliability'] = factors.get('reliability', 0.0)
        features['cost_efficiency'] = factors.get('cost_efficiency', 0.0)
        features['overall_score'] = factors.get('overall', 0.0)
        
        # Decision metadata
        features['confidence_score'] = decision.get('confidence_score', 0.0)
        features['num_conflicts'] = len(decision.get('conflicts', []))
        features['num_recommendations'] = len(decision.get('recommendations', []))
        
        # Time-based features
        decision_time = decision.get('timestamp', datetime.now())
        if isinstance(decision_time, str):
            decision_time = datetime.fromisoformat(decision_time)
        
        features['hour_of_day'] = decision_time.hour
        features['day_of_week'] = decision_time.weekday()
        features['is_weekend'] = 1.0 if decision_time.weekday() >= 5 else 0.0
        
        # Category encoding
        category = decision.get('assigned_category', '')
        category_encoding = {
            'revenue_service': 1.0,
            'standby': 2.0,
            'maintenance': 3.0,
            'cleaning': 4.0
        }
        features['category_encoded'] = category_encoding.get(category, 0.0)
        
        return features
    
    def _extract_targets(self, outcome: Dict[str, Any]) -> List[float]:
        """Extract target values from outcome"""
        targets = []
        
        # Category success (1.0 if decision was correct, 0.0 otherwise)
        targets.append(outcome.get('category_success', 0.0))
        
        # Confidence accuracy (how well confidence score predicted actual outcome)
        targets.append(outcome.get('confidence_accuracy', 0.0))
        
        # Maintenance accuracy (how well maintenance predictions were)
        targets.append(outcome.get('maintenance_accuracy', 0.0))
        
        # Branding accuracy (how well branding predictions were)
        targets.append(outcome.get('branding_accuracy', 0.0))
        
        return targets
    
    def train_models(self, training_data: TrainingData) -> Dict[str, ModelPerformance]:
        """Train all ML models"""
        try:
            logger.info("Starting model training")
            
            X = training_data.features
            performance_results = {}
            
            # Train category predictor
            y_category = training_data.targets[:, 0]
            category_performance = self._train_category_predictor(X, y_category)
            performance_results['category_predictor'] = category_performance
            
            # Train confidence predictor
            y_confidence = training_data.targets[:, 1]
            confidence_performance = self._train_confidence_predictor(X, y_confidence)
            performance_results['confidence_predictor'] = confidence_performance
            
            # Train maintenance predictor
            y_maintenance = training_data.targets[:, 2]
            maintenance_performance = self._train_maintenance_predictor(X, y_maintenance)
            performance_results['maintenance_predictor'] = maintenance_performance
            
            # Train branding predictor
            y_branding = training_data.targets[:, 3]
            branding_performance = self._train_branding_predictor(X, y_branding)
            performance_results['branding_predictor'] = branding_performance
            
            # Save models
            self._save_models()
            
            # Store performance results
            self.model_performance = performance_results
            
            # Save training history
            self._save_training_history(training_data, performance_results)
            
            logger.info("Model training completed successfully")
            return performance_results
            
        except Exception as e:
            logger.error(f"Error training models: {e}")
            raise
    
    def _train_category_predictor(self, X: np.ndarray, y: np.ndarray) -> ModelPerformance:
        """Train category prediction model"""
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=ml_config.TEST_SIZE, random_state=ml_config.RANDOM_STATE
        )
        
        # Scale features
        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        X_test_scaled = scaler.transform(X_test)
        
        # Train model
        model = RandomForestClassifier(
            n_estimators=100,
            max_depth=10,
            random_state=ml_config.RANDOM_STATE
        )
        model.fit(X_train_scaled, y_train)
        
        # Make predictions
        y_pred = model.predict(X_test_scaled)
        y_pred_proba = model.predict_proba(X_test_scaled)
        
        # Calculate metrics
        accuracy = accuracy_score(y_test, y_pred)
        precision = np.mean(model.predict_proba(X_test_scaled).max(axis=1))
        recall = accuracy  # Simplified for binary case
        f1_score = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0.0 else 0.0
        
        # Cross-validation
        cv_scores = cross_val_score(model, X_train_scaled, y_train, cv=5)
        cv_mean = cv_scores.mean()
        
        # Store model and scaler
        self.models['category_predictor'] = model
        self.scalers['category_predictor'] = scaler
        
        return ModelPerformance(
            accuracy=accuracy,
            precision=precision,
            recall=recall,
            f1_score=f1_score,
            mse=mean_squared_error(y_test, y_pred),
            r2_score=model.score(X_test_scaled, y_test),
            cross_val_score=cv_mean,
            confidence_interval=calculate_confidence_interval(cv_scores)
        )
    
    def _train_confidence_predictor(self, X: np.ndarray, y: np.ndarray) -> ModelPerformance:
        """Train confidence prediction model"""
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=ml_config.TEST_SIZE, random_state=ml_config.RANDOM_STATE
        )
        
        # Scale features
        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        X_test_scaled = scaler.transform(X_test)
        
        # Train model
        model = RandomForestRegressor(
            n_estimators=100,
            max_depth=10,
            random_state=ml_config.RANDOM_STATE
        )
        model.fit(X_train_scaled, y_train)
        
        # Make predictions
        y_pred = model.predict(X_test_scaled)
        
        # Calculate metrics
        mse = mean_squared_error(y_test, y_pred)
        r2 = model.score(X_test_scaled, y_test)
        
        # Cross-validation
        cv_scores = cross_val_score(model, X_train_scaled, y_train, cv=5, scoring='r2')
        cv_mean = cv_scores.mean()
        
        # Store model and scaler
        self.models['confidence_predictor'] = model
        self.scalers['confidence_predictor'] = scaler
        
        return ModelPerformance(
            accuracy=r2,  # Use R² as accuracy for regression
            precision=0.0,  # Not applicable for regression
            recall=0.0,     # Not applicable for regression
            f1_score=0.0,   # Not applicable for regression
            mse=mse,
            r2_score=r2,
            cross_val_score=cv_mean,
            confidence_interval=calculate_confidence_interval(cv_scores)
        )
    
    def _train_maintenance_predictor(self, X: np.ndarray, y: np.ndarray) -> ModelPerformance:
        """Train maintenance prediction model"""
        # Similar to category predictor but for maintenance-specific outcomes
        return self._train_category_predictor(X, y)  # Simplified for now
    
    def _train_branding_predictor(self, X: np.ndarray, y: np.ndarray) -> ModelPerformance:
        """Train branding prediction model"""
        # Similar to category predictor but for branding-specific outcomes
        return self._train_category_predictor(X, y)  # Simplified for now
    
    def predict_decision_outcome(self, decision: DecisionResult, 
                               train_state: Dict[str, Any]) -> PredictionResult:
        """Predict the outcome of a decision"""
        try:
            # Prepare features
            decision_dict = {
                'train_id': decision.train_id,
                'assigned_category': decision.assigned_category,
                'confidence_score': decision.confidence_score,
                'factors': decision.factors,
                'conflicts': decision.conflicts,
                'recommendations': decision.recommendations,
                'timestamp': datetime.now().isoformat()
            }
            
            features = self._extract_features(decision_dict)
            feature_vector = np.array(list(features.values())).reshape(1, -1)
            
            # Make predictions using all models
            predictions = {}
            probabilities = {}
            feature_importance = {}
            
            # Category prediction
            if 'category_predictor' in self.models:
                scaler = self.scalers.get('category_predictor')
                if scaler:
                    feature_vector_scaled = scaler.transform(feature_vector)
                    category_pred = self.models['category_predictor'].predict(feature_vector_scaled)[0]
                    category_proba = self.models['category_predictor'].predict_proba(feature_vector_scaled)[0]
                    
                    predictions['category'] = category_pred
                    probabilities['category_success'] = category_proba[1] if len(category_proba) > 1 else category_proba[0]
            
            # Confidence prediction
            if 'confidence_predictor' in self.models:
                scaler = self.scalers.get('confidence_predictor')
                if scaler:
                    feature_vector_scaled = scaler.transform(feature_vector)
                    confidence_pred = self.models['confidence_predictor'].predict(feature_vector_scaled)[0]
                    predictions['confidence'] = confidence_pred
            
            # Calculate overall confidence
            overall_confidence = np.mean(list(probabilities.values())) if probabilities else 0.5
            
            # Calculate feature importance (average across models)
            feature_importance = {}
            for model_name, model in self.models.items():
                if hasattr(model, 'feature_importances_'):
                    for i, importance in enumerate(model.feature_importances_):
                        feature_name = list(features.keys())[i]
                        feature_importance[feature_name] = feature_importance.get(feature_name, 0) + importance
            
            # Normalize feature importance
            if feature_importance:
                total_importance = sum(feature_importance.values())
                feature_importance = {k: v/total_importance for k, v in feature_importance.items()}
            
            # Calculate uncertainty
            uncertainty = 1.0 - overall_confidence
            
            return PredictionResult(
                train_id=decision.train_id,
                predicted_category=decision.assigned_category,
                confidence=overall_confidence,
                probabilities=probabilities,
                feature_importance=feature_importance,
                uncertainty=uncertainty
            )
            
        except Exception as e:
            logger.error(f"Error predicting decision outcome: {e}")
            # Return default prediction
            return PredictionResult(
                train_id=decision.train_id,
                predicted_category=decision.assigned_category,
                confidence=0.5,
                probabilities={},
                feature_importance={},
                uncertainty=0.5
            )
    
    def collect_feedback(self, decision: DecisionResult, actual_outcome: Dict[str, Any]):
        """Collect feedback on decision outcomes"""
        try:
            feedback_data = {
                'decision': {
                    'train_id': decision.train_id,
                    'assigned_category': decision.assigned_category,
                    'confidence_score': decision.confidence_score,
                    'factors': decision.factors,
                    'conflicts': decision.conflicts,
                    'recommendations': decision.recommendations,
                    'timestamp': datetime.now().isoformat()
                },
                'outcome': actual_outcome,
                'feedback_timestamp': datetime.now().isoformat()
            }
            
            # Save feedback data
            feedback_file = os.path.join(
                ml_config.FEEDBACK_DATA_PATH,
                f"feedback_{decision.train_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            )
            
            with open(feedback_file, 'w') as f:
                json.dump(feedback_data, f, indent=2)
            
            logger.info(f"Feedback collected for train {decision.train_id}")
            
        except Exception as e:
            logger.error(f"Error collecting feedback: {e}")
    
    def retrain_models(self, min_feedback_samples: int = 50) -> bool:
        """Retrain models with new feedback data"""
        try:
            # Collect all feedback data
            feedback_files = [
                f for f in os.listdir(ml_config.FEEDBACK_DATA_PATH)
                if f.endswith('.json')
            ]
            
            if len(feedback_files) < min_feedback_samples:
                logger.info(f"Insufficient feedback samples for retraining: {len(feedback_files)}/{min_feedback_samples}")
                return False
            
            # Load feedback data
            historical_decisions = []
            outcomes = []
            
            for feedback_file in feedback_files:
                try:
                    with open(os.path.join(ml_config.FEEDBACK_DATA_PATH, feedback_file), 'r') as f:
                        feedback_data = json.load(f)
                    
                    historical_decisions.append(feedback_data['decision'])
                    outcomes.append(feedback_data['outcome'])
                    
                except Exception as e:
                    logger.warning(f"Error loading feedback file {feedback_file}: {e}")
                    continue
            
            if len(historical_decisions) < min_feedback_samples:
                logger.info(f"Insufficient valid feedback samples: {len(historical_decisions)}/{min_feedback_samples}")
                return False
            
            # Prepare training data
            training_data = self.prepare_training_data(historical_decisions, outcomes)
            
            # Retrain models
            performance_results = self.train_models(training_data)
            
            logger.info(f"Models retrained successfully with {len(historical_decisions)} samples")
            return True
            
        except Exception as e:
            logger.error(f"Error retraining models: {e}")
            return False
    
    def _save_models(self):
        """Save trained models to disk"""
        try:
            for model_name, model in self.models.items():
                model_path = os.path.join(ml_config.MODEL_PATH, f"{model_name}.pkl")
                joblib.dump(model, model_path)
                
                # Save scaler if available
                if model_name in self.scalers:
                    scaler_path = os.path.join(ml_config.MODEL_PATH, f"{model_name}_scaler.pkl")
                    joblib.dump(self.scalers[model_name], scaler_path)
                
                # Save encoder if available
                if model_name in self.label_encoders:
                    encoder_path = os.path.join(ml_config.MODEL_PATH, f"{model_name}_encoder.pkl")
                    joblib.dump(self.label_encoders[model_name], encoder_path)
            
            logger.info("Models saved successfully")
            
        except Exception as e:
            logger.error(f"Error saving models: {e}")
    
    def _save_training_history(self, training_data: TrainingData, performance_results: Dict[str, ModelPerformance]):
        """Save training history"""
        try:
            history_entry = {
                'timestamp': datetime.now().isoformat(),
                'training_data_metadata': training_data.metadata,
                'performance_results': {
                    name: {
                        'accuracy': perf.accuracy,
                        'precision': perf.precision,
                        'recall': perf.recall,
                        'f1_score': perf.f1_score,
                        'mse': perf.mse,
                        'r2_score': perf.r2_score,
                        'cross_val_score': perf.cross_val_score,
                        'confidence_interval': perf.confidence_interval
                    }
                    for name, perf in performance_results.items()
                }
            }
            
            self.training_history.append(history_entry)
            
            # Save to file
            history_file = os.path.join(ml_config.MODEL_PATH, 'training_history.json')
            with open(history_file, 'w') as f:
                json.dump(self.training_history, f, indent=2)
            
        except Exception as e:
            logger.error(f"Error saving training history: {e}")
    
    def get_model_performance_summary(self) -> Dict[str, Any]:
        """Get summary of model performance"""
        summary = {
            'models_available': list(self.models.keys()),
            'performance_metrics': {},
            'training_history_length': len(self.training_history),
            'last_training': None
        }
        
        # Add performance metrics
        for model_name, performance in self.model_performance.items():
            summary['performance_metrics'][model_name] = {
                'accuracy': performance.accuracy,
                'cross_val_score': performance.cross_val_score,
                'confidence_interval': performance.confidence_interval
            }
        
        # Add last training timestamp
        if self.training_history:
            summary['last_training'] = self.training_history[-1]['timestamp']
        
        return summary
