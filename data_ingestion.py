"""
Data ingestion module for Kochi Metro AI Decision Support System
Handles data import from various sources: Maximo, Excel, IoT sensors, manual inputs
"""
import logging
import pandas as pd
import numpy as np
import requests
import json
import os
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, asdict
import sqlite3
from sqlalchemy import create_engine, text

from config import db_config, metro_config, FITNESS_CERTIFICATE_TYPES, JOB_CARD_STATUSES
from utils import (
    setup_logging, validate_train_id, validate_fitness_certificate, 
    validate_job_card, parse_excel_data, create_data_hash
)

logger = setup_logging()

@dataclass
class FitnessCertificate:
    """Fitness certificate data structure"""
    train_id: str
    certificate_type: str
    issue_date: datetime
    expiry_date: datetime
    status: str
    issued_by: str
    remarks: Optional[str] = None

@dataclass
class JobCard:
    """Job card data structure"""
    train_id: str
    job_id: str
    status: str
    priority: str
    created_date: datetime
    due_date: Optional[datetime] = None
    description: Optional[str] = None
    assigned_to: Optional[str] = None

@dataclass
class BrandingData:
    """Branding data structure"""
    train_id: str
    advertiser: str
    contract_start: datetime
    contract_end: datetime
    target_exposure_hours: int
    current_exposure_hours: int
    priority: str

@dataclass
class MileageData:
    """Mileage data structure"""
    train_id: str
    current_mileage: float
    last_service_mileage: float
    next_service_mileage: float
    last_updated: datetime

@dataclass
class CleaningSlot:
    """Cleaning slot data structure"""
    slot_id: str
    bay_id: str
    start_time: datetime
    end_time: datetime
    assigned_train: Optional[str] = None
    status: str = "available"

@dataclass
class StablingBay:
    """Stabling bay data structure"""
    bay_id: str
    bay_type: str
    position_x: float
    position_y: float
    distance_to_revenue_line: float
    available: bool = True
    current_train: Optional[str] = None

class DataIngestionManager:
    """Manages data ingestion from multiple sources"""
    
    def __init__(self):
        self.engine = create_engine(f"sqlite:///{db_config.SQLITE_DB_PATH}")
        self.session = None
        self._setup_database()
    
    def _setup_database(self):
        """Setup database tables"""
        try:
            with self.engine.connect() as conn:
                # Create fitness certificates table
                conn.execute(text("""
                    CREATE TABLE IF NOT EXISTS fitness_certificates (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        train_id TEXT NOT NULL,
                        certificate_type TEXT NOT NULL,
                        issue_date TEXT NOT NULL,
                        expiry_date TEXT NOT NULL,
                        status TEXT NOT NULL,
                        issued_by TEXT NOT NULL,
                        remarks TEXT,
                        created_at TEXT DEFAULT CURRENT_TIMESTAMP
                    )
                """))
                
                # Create job cards table
                conn.execute(text("""
                    CREATE TABLE IF NOT EXISTS job_cards (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        train_id TEXT NOT NULL,
                        job_id TEXT NOT NULL,
                        status TEXT NOT NULL,
                        priority TEXT NOT NULL,
                        created_date TEXT NOT NULL,
                        due_date TEXT,
                        description TEXT,
                        assigned_to TEXT,
                        created_at TEXT DEFAULT CURRENT_TIMESTAMP
                    )
                """))
                
                # Create branding data table
                conn.execute(text("""
                    CREATE TABLE IF NOT EXISTS branding_data (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        train_id TEXT NOT NULL,
                        advertiser TEXT NOT NULL,
                        contract_start TEXT NOT NULL,
                        contract_end TEXT NOT NULL,
                        target_exposure_hours INTEGER NOT NULL,
                        current_exposure_hours INTEGER NOT NULL,
                        priority TEXT NOT NULL,
                        created_at TEXT DEFAULT CURRENT_TIMESTAMP
                    )
                """))
                
                # Create mileage data table
                conn.execute(text("""
                    CREATE TABLE IF NOT EXISTS mileage_data (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        train_id TEXT NOT NULL,
                        current_mileage REAL NOT NULL,
                        last_service_mileage REAL NOT NULL,
                        next_service_mileage REAL NOT NULL,
                        last_updated TEXT NOT NULL,
                        created_at TEXT DEFAULT CURRENT_TIMESTAMP
                    )
                """))
                
                # Create cleaning slots table
                conn.execute(text("""
                    CREATE TABLE IF NOT EXISTS cleaning_slots (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        slot_id TEXT NOT NULL,
                        bay_id TEXT NOT NULL,
                        start_time TEXT NOT NULL,
                        end_time TEXT NOT NULL,
                        assigned_train TEXT,
                        status TEXT DEFAULT 'available',
                        created_at TEXT DEFAULT CURRENT_TIMESTAMP
                    )
                """))
                
                # Create stabling bays table
                conn.execute(text("""
                    CREATE TABLE IF NOT EXISTS stabling_bays (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        bay_id TEXT NOT NULL,
                        bay_type TEXT NOT NULL,
                        position_x REAL NOT NULL,
                        position_y REAL NOT NULL,
                        distance_to_revenue_line REAL NOT NULL,
                        available BOOLEAN DEFAULT 1,
                        current_train TEXT,
                        created_at TEXT DEFAULT CURRENT_TIMESTAMP
                    )
                """))
                
                conn.commit()
                logger.info("Database tables created successfully")
                
        except Exception as e:
            logger.error(f"Error setting up database: {e}")
    
    def ingest_maximo_data(self, maximo_export_file: str) -> Dict[str, Any]:
        """Ingest job card data from Maximo export"""
        try:
            df = parse_excel_data(maximo_export_file)
            if df.empty:
                logger.error("Empty Maximo export file")
                return {"success": False, "error": "Empty file"}
            
            job_cards = []
            for _, row in df.iterrows():
                job_card = JobCard(
                    train_id=str(row.get('train_id', '')),
                    job_id=str(row.get('job_id', '')),
                    status=str(row.get('status', '')).lower(),
                    priority=str(row.get('priority', '')).lower(),
                    created_date=pd.to_datetime(row.get('created_date')),
                    due_date=pd.to_datetime(row.get('due_date')) if pd.notna(row.get('due_date')) else None,
                    description=str(row.get('description', '')),
                    assigned_to=str(row.get('assigned_to', ''))
                )
                
                if validate_job_card(asdict(job_card)):
                    job_cards.append(job_card)
                else:
                    logger.warning(f"Invalid job card data: {job_card}")
            
            # Store in database
            self._store_job_cards(job_cards)
            
            return {
                "success": True,
                "job_cards_processed": len(job_cards),
                "total_records": len(df)
            }
            
        except Exception as e:
            logger.error(f"Error ingesting Maximo data: {e}")
            return {"success": False, "error": str(e)}
    
    def ingest_fitness_certificates(self, cert_file: str) -> Dict[str, Any]:
        """Ingest fitness certificates from Excel file"""
        try:
            df = parse_excel_data(cert_file)
            if df.empty:
                logger.error("Empty fitness certificate file")
                return {"success": False, "error": "Empty file"}
            
            certificates = []
            for _, row in df.iterrows():
                cert = FitnessCertificate(
                    train_id=str(row.get('train_id', '')),
                    certificate_type=str(row.get('certificate_type', '')).lower(),
                    issue_date=pd.to_datetime(row.get('issue_date')),
                    expiry_date=pd.to_datetime(row.get('expiry_date')),
                    status=str(row.get('status', '')).lower(),
                    issued_by=str(row.get('issued_by', '')),
                    remarks=str(row.get('remarks', ''))
                )
                
                if validate_fitness_certificate(asdict(cert)):
                    certificates.append(cert)
                else:
                    logger.warning(f"Invalid fitness certificate: {cert}")
            
            # Store in database
            self._store_fitness_certificates(certificates)
            
            return {
                "success": True,
                "certificates_processed": len(certificates),
                "total_records": len(df)
            }
            
        except Exception as e:
            logger.error(f"Error ingesting fitness certificates: {e}")
            return {"success": False, "error": str(e)}
    
    def ingest_branding_data(self, branding_file: str) -> Dict[str, Any]:
        """Ingest branding data from Excel file"""
        try:
            df = parse_excel_data(branding_file)
            if df.empty:
                logger.error("Empty branding data file")
                return {"success": False, "error": "Empty file"}
            
            branding_records = []
            for _, row in df.iterrows():
                branding = BrandingData(
                    train_id=str(row.get('train_id', '')),
                    advertiser=str(row.get('advertiser', '')),
                    contract_start=pd.to_datetime(row.get('contract_start')),
                    contract_end=pd.to_datetime(row.get('contract_end')),
                    target_exposure_hours=int(row.get('target_exposure_hours', 0)),
                    current_exposure_hours=int(row.get('current_exposure_hours', 0)),
                    priority=str(row.get('priority', '')).lower()
                )
                branding_records.append(branding)
            
            # Store in database
            self._store_branding_data(branding_records)
            
            return {
                "success": True,
                "branding_records_processed": len(branding_records),
                "total_records": len(df)
            }
            
        except Exception as e:
            logger.error(f"Error ingesting branding data: {e}")
            return {"success": False, "error": str(e)}
    
    def ingest_mileage_data(self, mileage_file: str) -> Dict[str, Any]:
        """Ingest mileage data from Excel file or IoT sensors"""
        try:
            df = parse_excel_data(mileage_file)
            if df.empty:
                logger.error("Empty mileage data file")
                return {"success": False, "error": "Empty file"}
            
            mileage_records = []
            for _, row in df.iterrows():
                mileage = MileageData(
                    train_id=str(row.get('train_id', '')),
                    current_mileage=float(row.get('current_mileage', 0)),
                    last_service_mileage=float(row.get('last_service_mileage', 0)),
                    next_service_mileage=float(row.get('next_service_mileage', 0)),
                    last_updated=pd.to_datetime(row.get('last_updated'))
                )
                mileage_records.append(mileage)
            
            # Store in database
            self._store_mileage_data(mileage_records)
            
            return {
                "success": True,
                "mileage_records_processed": len(mileage_records),
                "total_records": len(df)
            }
            
        except Exception as e:
            logger.error(f"Error ingesting mileage data: {e}")
            return {"success": False, "error": str(e)}
    
    def ingest_cleaning_slots(self, cleaning_file: str) -> Dict[str, Any]:
        """Ingest cleaning slot data from Excel file"""
        try:
            df = parse_excel_data(cleaning_file)
            if df.empty:
                logger.error("Empty cleaning slots file")
                return {"success": False, "error": "Empty file"}
            
            cleaning_slots = []
            for _, row in df.iterrows():
                slot = CleaningSlot(
                    slot_id=str(row.get('slot_id', '')),
                    bay_id=str(row.get('bay_id', '')),
                    start_time=pd.to_datetime(row.get('start_time')),
                    end_time=pd.to_datetime(row.get('end_time')),
                    assigned_train=str(row.get('assigned_train', '')) if pd.notna(row.get('assigned_train')) else None,
                    status=str(row.get('status', 'available'))
                )
                cleaning_slots.append(slot)
            
            # Store in database
            self._store_cleaning_slots(cleaning_slots)
            
            return {
                "success": True,
                "cleaning_slots_processed": len(cleaning_slots),
                "total_records": len(df)
            }
            
        except Exception as e:
            logger.error(f"Error ingesting cleaning slots: {e}")
            return {"success": False, "error": str(e)}
    
    def ingest_stabling_bays(self, stabling_file: str) -> Dict[str, Any]:
        """Ingest stabling bay data from Excel file"""
        try:
            df = parse_excel_data(stabling_file)
            if df.empty:
                logger.error("Empty stabling bays file")
                return {"success": False, "error": "Empty file"}
            
            stabling_bays = []
            for _, row in df.iterrows():
                bay = StablingBay(
                    bay_id=str(row.get('bay_id', '')),
                    bay_type=str(row.get('bay_type', '')),
                    position_x=float(row.get('position_x', 0)),
                    position_y=float(row.get('position_y', 0)),
                    distance_to_revenue_line=float(row.get('distance_to_revenue_line', 0)),
                    available=bool(row.get('available', True)),
                    current_train=str(row.get('current_train', '')) if pd.notna(row.get('current_train')) else None
                )
                stabling_bays.append(bay)
            
            # Store in database
            self._store_stabling_bays(stabling_bays)
            
            return {
                "success": True,
                "stabling_bays_processed": len(stabling_bays),
                "total_records": len(df)
            }
            
        except Exception as e:
            logger.error(f"Error ingesting stabling bays: {e}")
            return {"success": False, "error": str(e)}
    
    def _store_job_cards(self, job_cards: List[JobCard]):
        """Store job cards in database"""
        try:
            with self.engine.connect() as conn:
                for job_card in job_cards:
                    conn.execute(text("""
                        INSERT INTO job_cards 
                        (train_id, job_id, status, priority, created_date, due_date, description, assigned_to)
                        VALUES (:train_id, :job_id, :status, :priority, :created_date, :due_date, :description, :assigned_to)
                    """), {
                        'train_id': job_card.train_id,
                        'job_id': job_card.job_id,
                        'status': job_card.status,
                        'priority': job_card.priority,
                        'created_date': job_card.created_date.isoformat(),
                        'due_date': job_card.due_date.isoformat() if job_card.due_date else None,
                        'description': job_card.description,
                        'assigned_to': job_card.assigned_to
                    })
                conn.commit()
                logger.info(f"Stored {len(job_cards)} job cards")
        except Exception as e:
            logger.error(f"Error storing job cards: {e}")
    
    def _store_fitness_certificates(self, certificates: List[FitnessCertificate]):
        """Store fitness certificates in database"""
        try:
            with self.engine.connect() as conn:
                for cert in certificates:
                    conn.execute(text("""
                        INSERT INTO fitness_certificates 
                        (train_id, certificate_type, issue_date, expiry_date, status, issued_by, remarks)
                        VALUES (:train_id, :certificate_type, :issue_date, :expiry_date, :status, :issued_by, :remarks)
                    """), {
                        'train_id': cert.train_id,
                        'certificate_type': cert.certificate_type,
                        'issue_date': cert.issue_date.isoformat(),
                        'expiry_date': cert.expiry_date.isoformat(),
                        'status': cert.status,
                        'issued_by': cert.issued_by,
                        'remarks': cert.remarks
                    })
                conn.commit()
                logger.info(f"Stored {len(certificates)} fitness certificates")
        except Exception as e:
            logger.error(f"Error storing fitness certificates: {e}")
    
    def _store_branding_data(self, branding_records: List[BrandingData]):
        """Store branding data in database"""
        try:
            with self.engine.connect() as conn:
                for branding in branding_records:
                    conn.execute(text("""
                        INSERT INTO branding_data 
                        (train_id, advertiser, contract_start, contract_end, target_exposure_hours, current_exposure_hours, priority)
                        VALUES (:train_id, :advertiser, :contract_start, :contract_end, :target_exposure_hours, :current_exposure_hours, :priority)
                    """), {
                        'train_id': branding.train_id,
                        'advertiser': branding.advertiser,
                        'contract_start': branding.contract_start.isoformat(),
                        'contract_end': branding.contract_end.isoformat(),
                        'target_exposure_hours': branding.target_exposure_hours,
                        'current_exposure_hours': branding.current_exposure_hours,
                        'priority': branding.priority
                    })
                conn.commit()
                logger.info(f"Stored {len(branding_records)} branding records")
        except Exception as e:
            logger.error(f"Error storing branding data: {e}")
    
    def _store_mileage_data(self, mileage_records: List[MileageData]):
        """Store mileage data in database"""
        try:
            with self.engine.connect() as conn:
                for mileage in mileage_records:
                    conn.execute(text("""
                        INSERT INTO mileage_data 
                        (train_id, current_mileage, last_service_mileage, next_service_mileage, last_updated)
                        VALUES (:train_id, :current_mileage, :last_service_mileage, :next_service_mileage, :last_updated)
                    """), {
                        'train_id': mileage.train_id,
                        'current_mileage': mileage.current_mileage,
                        'last_service_mileage': mileage.last_service_mileage,
                        'next_service_mileage': mileage.next_service_mileage,
                        'last_updated': mileage.last_updated.isoformat()
                    })
                conn.commit()
                logger.info(f"Stored {len(mileage_records)} mileage records")
        except Exception as e:
            logger.error(f"Error storing mileage data: {e}")
    
    def _store_cleaning_slots(self, cleaning_slots: List[CleaningSlot]):
        """Store cleaning slots in database"""
        try:
            with self.engine.connect() as conn:
                for slot in cleaning_slots:
                    conn.execute(text("""
                        INSERT INTO cleaning_slots 
                        (slot_id, bay_id, start_time, end_time, assigned_train, status)
                        VALUES (:slot_id, :bay_id, :start_time, :end_time, :assigned_train, :status)
                    """), {
                        'slot_id': slot.slot_id,
                        'bay_id': slot.bay_id,
                        'start_time': slot.start_time.isoformat(),
                        'end_time': slot.end_time.isoformat(),
                        'assigned_train': slot.assigned_train,
                        'status': slot.status
                    })
                conn.commit()
                logger.info(f"Stored {len(cleaning_slots)} cleaning slots")
        except Exception as e:
            logger.error(f"Error storing cleaning slots: {e}")
    
    def _store_stabling_bays(self, stabling_bays: List[StablingBay]):
        """Store stabling bays in database"""
        try:
            with self.engine.connect() as conn:
                for bay in stabling_bays:
                    conn.execute(text("""
                        INSERT INTO stabling_bays 
                        (bay_id, bay_type, position_x, position_y, distance_to_revenue_line, available, current_train)
                        VALUES (:bay_id, :bay_type, :position_x, :position_y, :distance_to_revenue_line, :available, :current_train)
                    """), {
                        'bay_id': bay.bay_id,
                        'bay_type': bay.bay_type,
                        'position_x': bay.position_x,
                        'position_y': bay.position_y,
                        'distance_to_revenue_line': bay.distance_to_revenue_line,
                        'available': bay.available,
                        'current_train': bay.current_train
                    })
                conn.commit()
                logger.info(f"Stored {len(stabling_bays)} stabling bays")
        except Exception as e:
            logger.error(f"Error storing stabling bays: {e}")
    
    def get_all_data(self) -> Dict[str, Any]:
        """Retrieve all data from database"""
        try:
            data = {}
            
            with self.engine.connect() as conn:
                # Get fitness certificates
                result = conn.execute(text("SELECT * FROM fitness_certificates"))
                data['fitness_certificates'] = [dict(row._mapping) for row in result]
                
                # Get job cards
                result = conn.execute(text("SELECT * FROM job_cards"))
                data['job_cards'] = [dict(row._mapping) for row in result]
                
                # Get branding data
                result = conn.execute(text("SELECT * FROM branding_data"))
                data['branding_data'] = [dict(row._mapping) for row in result]
                
                # Get mileage data
                result = conn.execute(text("SELECT * FROM mileage_data"))
                data['mileage_data'] = [dict(row._mapping) for row in result]
                
                # Get cleaning slots
                result = conn.execute(text("SELECT * FROM cleaning_slots"))
                data['cleaning_slots'] = [dict(row._mapping) for row in result]
                
                # Get stabling bays
                result = conn.execute(text("SELECT * FROM stabling_bays"))
                data['stabling_bays'] = [dict(row._mapping) for row in result]
            
            return data
            
        except Exception as e:
            logger.error(f"Error retrieving data: {e}")
            return {}
    
    def update_data_hash(self) -> str:
        """Update and return data hash for validation"""
        data = self.get_all_data()
        return create_data_hash(data)
