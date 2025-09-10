"""
FastAPI Server for Kochi Metro AI Decision Support System
Provides REST endpoints for data ingestion, optimization, and monitoring
"""
import logging
import json
import os
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from fastapi import FastAPI, HTTPException, UploadFile, File, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
import uvicorn
import pandas as pd
import numpy as np

from config import api_config, metro_config
from utils import setup_logging, validate_time_window
from data_ingestion import DataIngestionManager
from decision_engine import DecisionEngine, OptimizationResult
from ml_feedback import MLFeedbackSystem

logger = setup_logging()

# Initialize FastAPI app
app = FastAPI(
    title="Kochi Metro AI Decision Support System",
    description="AI-driven decision support platform for train induction planning",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=api_config.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize system components
data_manager = DataIngestionManager()
decision_engine = DecisionEngine()
ml_system = MLFeedbackSystem()

# Pydantic models for API requests/responses
class HealthCheckResponse(BaseModel):
    status: str
    timestamp: str
    version: str
    components: Dict[str, str]

class DataIngestionRequest(BaseModel):
    file_type: str = Field(..., description="Type of data file (maximo, fitness, branding, mileage, cleaning, stabling)")
    file_path: str = Field(..., description="Path to the data file")

class OptimizationRequest(BaseModel):
    include_ml_predictions: bool = Field(True, description="Include ML predictions in optimization")
    force_optimization: bool = Field(False, description="Force optimization outside decision window")
    simulation_mode: bool = Field(False, description="Run in simulation mode")

class WhatIfRequest(BaseModel):
    changes: Dict[str, Any] = Field(..., description="Changes to apply for what-if simulation")
    base_decisions: Optional[Dict[str, Any]] = Field(None, description="Base decisions to modify")

class FeedbackRequest(BaseModel):
    train_id: str = Field(..., description="Train ID")
    decision_id: str = Field(..., description="Decision ID")
    actual_outcome: Dict[str, Any] = Field(..., description="Actual outcome data")
    feedback_rating: float = Field(..., ge=0.0, le=1.0, description="Feedback rating (0-1)")

class OptimizationResponse(BaseModel):
    success: bool
    decisions: Dict[str, Any]
    summary: Dict[str, Any]
    alerts: List[str]
    constraint_violations: List[str]
    cost_impact: Dict[str, float]
    metadata: Dict[str, Any]
    ml_predictions: Optional[Dict[str, Any]] = None

# API Endpoints

@app.get("/", response_model=Dict[str, str])
async def root():
    """Root endpoint"""
    return {
        "message": "Kochi Metro AI Decision Support System",
        "version": "1.0.0",
        "status": "operational"
    }

@app.get("/health", response_model=HealthCheckResponse)
async def health_check():
    """Health check endpoint"""
    try:
        # Check component health
        components = {
            "data_manager": "healthy",
            "decision_engine": "healthy",
            "ml_system": "healthy"
        }
        
        # Test database connection
        try:
            data_manager.get_all_data()
        except Exception as e:
            components["data_manager"] = f"error: {str(e)}"
        
        # Test ML system
        try:
            ml_system.get_model_performance_summary()
        except Exception as e:
            components["ml_system"] = f"error: {str(e)}"
        
        return HealthCheckResponse(
            status="healthy" if all("healthy" in status for status in components.values()) else "degraded",
            timestamp=datetime.now().isoformat(),
            version="1.0.0",
            components=components
        )
        
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        raise HTTPException(status_code=500, detail=f"Health check failed: {str(e)}")

@app.post("/api/v1/data/ingest")
async def ingest_data(request: DataIngestionRequest):
    """Ingest data from various sources"""
    try:
        file_type = request.file_type.lower()
        file_path = request.file_path
        
        if not os.path.exists(file_path):
            raise HTTPException(status_code=404, detail=f"File not found: {file_path}")
        
        # Route to appropriate ingestion method
        if file_type == "maximo":
            result = data_manager.ingest_maximo_data(file_path)
        elif file_type == "fitness":
            result = data_manager.ingest_fitness_certificates(file_path)
        elif file_type == "branding":
            result = data_manager.ingest_branding_data(file_path)
        elif file_type == "mileage":
            result = data_manager.ingest_mileage_data(file_path)
        elif file_type == "cleaning":
            result = data_manager.ingest_cleaning_slots(file_path)
        elif file_type == "stabling":
            result = data_manager.ingest_stabling_bays(file_path)
        else:
            raise HTTPException(status_code=400, detail=f"Unsupported file type: {file_type}")
        
        if not result.get("success", False):
            raise HTTPException(status_code=400, detail=result.get("error", "Ingestion failed"))
        
        return {
            "success": True,
            "message": f"Data ingested successfully: {result}",
            "timestamp": datetime.now().isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Data ingestion error: {e}")
        raise HTTPException(status_code=500, detail=f"Data ingestion failed: {str(e)}")

@app.post("/api/v1/data/ingest/file")
async def ingest_data_file(
    file: UploadFile = File(...),
    file_type: str = None
):
    """Ingest data from uploaded file"""
    try:
        if not file_type:
            # Try to infer file type from filename
            filename = file.filename.lower()
            if "maximo" in filename:
                file_type = "maximo"
            elif "fitness" in filename:
                file_type = "fitness"
            elif "branding" in filename:
                file_type = "branding"
            elif "mileage" in filename:
                file_type = "mileage"
            elif "cleaning" in filename:
                file_type = "cleaning"
            elif "stabling" in filename:
                file_type = "stabling"
            else:
                raise HTTPException(status_code=400, detail="Could not infer file type from filename")
        
        # Save uploaded file temporarily
        temp_file_path = f"temp_{file.filename}"
        try:
            with open(temp_file_path, "wb") as buffer:
                content = await file.read()
                buffer.write(content)
            
            # Ingest the file
            request = DataIngestionRequest(file_type=file_type, file_path=temp_file_path)
            result = await ingest_data(request)
            
            return result
            
        finally:
            # Clean up temporary file
            if os.path.exists(temp_file_path):
                os.remove(temp_file_path)
                
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"File upload error: {e}")
        raise HTTPException(status_code=500, detail=f"File upload failed: {str(e)}")

@app.get("/api/v1/data/status")
async def get_data_status():
    """Get current data status"""
    try:
        data = data_manager.get_all_data()
        
        status = {
            "fitness_certificates": len(data.get('fitness_certificates', [])),
            "job_cards": len(data.get('job_cards', [])),
            "branding_data": len(data.get('branding_data', [])),
            "mileage_data": len(data.get('mileage_data', [])),
            "cleaning_slots": len(data.get('cleaning_slots', [])),
            "stabling_bays": len(data.get('stabling_bays', [])),
            "last_updated": datetime.now().isoformat(),
            "data_hash": data_manager.update_data_hash()
        }
        
        return status
        
    except Exception as e:
        logger.error(f"Data status error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get data status: {str(e)}")

@app.post("/api/v1/optimize", response_model=OptimizationResponse)
async def optimize_induction_plan(request: OptimizationRequest):
    """Optimize train induction plan"""
    try:
        # Check if we're in decision window (unless forced)
        current_time = datetime.now().time()
        if not request.force_optimization and not validate_time_window(current_time):
            raise HTTPException(
                status_code=400, 
                detail=f"Outside decision window ({metro_config.DECISION_WINDOW_START}-{metro_config.DECISION_WINDOW_END}). Use force_optimization=true to override."
            )
        
        # Analyze current train states
        train_states = decision_engine.analyze_train_states()
        if not train_states:
            raise HTTPException(status_code=400, detail="No train data available for optimization")
        
        # Run optimization
        optimization_result = decision_engine.optimize_induction_plan(train_states)
        
        # Include ML predictions if requested
        ml_predictions = None
        if request.include_ml_predictions:
            ml_predictions = {}
            for train_id, decision in optimization_result.decisions.items():
                prediction = ml_system.predict_decision_outcome(decision, train_states.get(train_id, {}))
                ml_predictions[train_id] = {
                    "confidence": prediction.confidence,
                    "probabilities": prediction.probabilities,
                    "feature_importance": prediction.feature_importance,
                    "uncertainty": prediction.uncertainty
                }
        
        # Generate summary
        summary = decision_engine.get_decision_summary(optimization_result)
        
        # Prepare response
        response_data = {
            "success": True,
            "decisions": {
                train_id: {
                    "assigned_category": decision.assigned_category,
                    "assigned_bay": decision.assigned_bay,
                    "confidence_score": decision.confidence_score,
                    "factors": decision.factors,
                    "explanation": decision.explanation,
                    "conflicts": decision.conflicts,
                    "recommendations": decision.recommendations
                }
                for train_id, decision in optimization_result.decisions.items()
            },
            "summary": summary,
            "alerts": optimization_result.alerts,
            "constraint_violations": optimization_result.constraint_violations,
            "cost_impact": optimization_result.cost_impact,
            "metadata": optimization_result.metadata,
            "ml_predictions": ml_predictions
        }
        
        return OptimizationResponse(**response_data)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Optimization error: {e}")
        raise HTTPException(status_code=500, detail=f"Optimization failed: {str(e)}")

@app.post("/api/v1/simulate/what-if")
async def run_what_if_simulation(request: WhatIfRequest):
    """Run what-if simulation"""
    try:
        # Get current optimization result as base
        train_states = decision_engine.analyze_train_states()
        base_result = decision_engine.optimize_induction_plan(train_states)
        
        # Run simulation
        simulation_result = decision_engine.run_what_if_simulation(
            base_result.decisions, 
            request.changes
        )
        
        # Generate summary
        summary = decision_engine.get_decision_summary(simulation_result)
        
        return {
            "success": True,
            "simulation_type": "what_if",
            "changes_applied": request.changes,
            "decisions": {
                train_id: {
                    "assigned_category": decision.assigned_category,
                    "assigned_bay": decision.assigned_bay,
                    "confidence_score": decision.confidence_score,
                    "explanation": decision.explanation
                }
                for train_id, decision in simulation_result.decisions.items()
            },
            "summary": summary,
            "alerts": simulation_result.alerts,
            "constraint_violations": simulation_result.constraint_violations,
            "cost_impact": simulation_result.cost_impact,
            "metadata": simulation_result.metadata
        }
        
    except Exception as e:
        logger.error(f"What-if simulation error: {e}")
        raise HTTPException(status_code=500, detail=f"What-if simulation failed: {str(e)}")

@app.post("/api/v1/feedback")
async def submit_feedback(request: FeedbackRequest):
    """Submit feedback on decision outcomes"""
    try:
        # Find the decision in recent results (simplified - in production would use decision_id)
        # For now, we'll create a mock decision result
        mock_decision = type('MockDecision', (), {
            'train_id': request.train_id,
            'assigned_category': 'revenue_service',  # Default
            'confidence_score': 0.8,  # Default
            'factors': {},
            'conflicts': [],
            'recommendations': []
        })()
        
        # Collect feedback
        ml_system.collect_feedback(mock_decision, request.actual_outcome)
        
        return {
            "success": True,
            "message": f"Feedback collected for train {request.train_id}",
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Feedback submission error: {e}")
        raise HTTPException(status_code=500, detail=f"Feedback submission failed: {str(e)}")

@app.get("/api/v1/ml/status")
async def get_ml_status():
    """Get ML system status and performance"""
    try:
        performance_summary = ml_system.get_model_performance_summary()
        
        return {
            "success": True,
            "ml_status": performance_summary,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"ML status error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get ML status: {str(e)}")

@app.post("/api/v1/ml/retrain")
async def retrain_models(background_tasks: BackgroundTasks, min_samples: int = 50):
    """Retrain ML models with new feedback data"""
    try:
        # Run retraining in background
        background_tasks.add_task(ml_system.retrain_models, min_samples)
        
        return {
            "success": True,
            "message": "Model retraining started in background",
            "min_samples_required": min_samples,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Model retraining error: {e}")
        raise HTTPException(status_code=500, detail=f"Model retraining failed: {str(e)}")

@app.get("/api/v1/analytics/summary")
async def get_analytics_summary():
    """Get analytics summary"""
    try:
        # Get current data
        data = data_manager.get_all_data()
        
        # Calculate analytics
        analytics = {
            "total_trains": len(set(
                [cert['train_id'] for cert in data.get('fitness_certificates', [])] +
                [job['train_id'] for job in data.get('job_cards', [])] +
                [branding['train_id'] for branding in data.get('branding_data', [])] +
                [mileage['train_id'] for mileage in data.get('mileage_data', [])]
            )),
            "fitness_certificates": {
                "total": len(data.get('fitness_certificates', [])),
                "valid": len([cert for cert in data.get('fitness_certificates', []) 
                            if cert.get('status') == 'valid']),
                "expired": len([cert for cert in data.get('fitness_certificates', []) 
                              if cert.get('status') == 'expired'])
            },
            "job_cards": {
                "total": len(data.get('job_cards', [])),
                "open": len([job for job in data.get('job_cards', []) 
                           if job.get('status') == 'open']),
                "closed": len([job for job in data.get('job_cards', []) 
                             if job.get('status') == 'closed'])
            },
            "branding_contracts": len(data.get('branding_data', [])),
            "cleaning_slots_available": len([slot for slot in data.get('cleaning_slots', []) 
                                           if slot.get('status') == 'available']),
            "stabling_bays_available": len([bay for bay in data.get('stabling_bays', []) 
                                          if bay.get('available')])
        }
        
        return {
            "success": True,
            "analytics": analytics,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Analytics error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get analytics: {str(e)}")

@app.get("/api/v1/system/config")
async def get_system_config():
    """Get system configuration"""
    try:
        config = {
            "metro_config": {
                "total_trainsets": metro_config.TOTAL_TRAINSETS,
                "decision_window": f"{metro_config.DECISION_WINDOW_START}-{metro_config.DECISION_WINDOW_END}",
                "punctuality_target": metro_config.PUNCTUALITY_TARGET
            },
            "optimization_constraints": {
                "min_revenue_trains": 20,
                "max_maintenance_trains": 3,
                "min_standby_trains": 2,
                "max_cleaning_trains": 8
            },
            "ml_weights": {
                "service_readiness": ml_config.SERVICE_READINESS_WEIGHT,
                "reliability": ml_config.RELIABILITY_WEIGHT,
                "cost": ml_config.COST_WEIGHT,
                "branding": ml_config.BRANDING_WEIGHT
            }
        }
        
        return {
            "success": True,
            "config": config,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Config error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get config: {str(e)}")

# Error handlers
@app.exception_handler(404)
async def not_found_handler(request, exc):
    return JSONResponse(
        status_code=404,
        content={"error": "Endpoint not found", "detail": str(exc)}
    )

@app.exception_handler(500)
async def internal_error_handler(request, exc):
    logger.error(f"Internal server error: {exc}")
    return JSONResponse(
        status_code=500,
        content={"error": "Internal server error", "detail": "An unexpected error occurred"}
    )

if __name__ == "__main__":
    uvicorn.run(
        "api_server:app",
        host=api_config.HOST,
        port=api_config.PORT,
        reload=api_config.RELOAD,
        log_level="info"
    )
