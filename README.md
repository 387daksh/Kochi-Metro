# Kochi Metro AI Decision Support System

Every night, Kochi Metro has to decide which of its 25 four-car trainsets go into service, which stay on standby and which go to maintenance. That call is made by hand from fitness certificates, job cards, mileage, branding contracts and depot layout. This system turns it into a ranked, explainable induction list.

`Python` `FastAPI` `scikit-learn` `IBM Maximo data` `IoT sensor feeds`

**What it does**
- Pulls in Maximo job cards, certificate windows, mileage and sensor data, and validates it
- Optimises across six constraints at once (fitness, job cards, branding hours, mileage balancing, cleaning slots, stabling geometry)
- Outputs a ranked induction list with the reason behind each decision, plus what-if simulation
- Learns from operator feedback on past decisions

## Overview

The Kochi Metro AI Decision Support System transforms the manual, error-prone process of train induction planning into a data-driven, automated system. It integrates data from multiple sources (Maximo, IoT sensors, manual inputs) and uses machine learning to optimize decisions based on six key variables:

1. **Fitness Certificates** - Validity windows from Rolling-Stock, Signalling and Telecom departments
2. **Job-Card Status** - Open vs. closed work orders from IBM Maximo
3. **Branding Priorities** - Contractual commitments for exterior wrap exposure hours
4. **Mileage Balancing** - Kilometer allocation to equalize bogie, brake-pad and HVAC wear
5. **Cleaning & Detailing Slots** - Available manpower and bay occupancy for interior deep-cleaning
6. **Stabling Geometry** - Physical bay positions to minimize nightly shunting and morning turn-out time

## Key Features

### 🚀 **Multi-Objective Optimization**
- Balances service readiness, reliability, cost efficiency, and branding exposure
- Enforces operational constraints and business rules
- Generates ranked induction lists with explainable reasoning

### 📊 **Data Integration**
- Ingests data from Maximo exports, Excel files, IoT sensors
- Real-time data validation and quality checks
- Automated data synchronization and backup

### 🤖 **Machine Learning**
- Predictive models for decision outcomes
- Continuous learning from historical feedback
- Confidence scoring and uncertainty quantification

### 🔄 **What-If Simulations**
- Scenario planning and impact analysis
- Risk assessment and mitigation strategies
- Cost-benefit analysis for different decisions

### 📈 **Monitoring & Analytics**
- Real-time system health monitoring
- Performance metrics and KPI tracking
- Automated alerting and notifications

### 🌐 **RESTful API**
- Complete API for integration with existing systems
- Swagger documentation and interactive testing
- Secure authentication and authorization

### 🎨 **Interactive Web Interface**
- **2D Depot Schematic**: Visual digital twin with animated train movements
- **What-If Scenario Planner**: Drag-and-drop interface with conflict detection
- **Fitness Certificate Timeline**: Gantt chart visualization for certificate management
- **Real-time Analytics**: Live system monitoring and performance metrics

## System Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Data Sources  │    │  Decision Engine│    │  ML Feedback    │
│                 │    │                 │    │                 │
│ • Maximo        │───▶│ • Optimization  │───▶│ • Model Training│
│ • IoT Sensors   │    │ • Constraints   │    │ • Predictions   │
│ • Excel Files   │    │ • Scoring       │    │ • Feedback Loop │
│ • Manual Input  │    │ • Explanations  │    │ • Performance   │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         ▼                       ▼                       ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│ Data Ingestion  │    │   API Server    │    │   Monitoring    │
│                 │    │                 │    │                 │
│ • Validation    │    │ • REST Endpoints│    │ • Health Checks │
│ • Processing    │    │ • File Upload   │    │ • Alerts        │
│ • Storage       │    │ • Optimization  │    │ • Analytics     │
│ • Synchronization│   │ • Simulations   │    │ • Reporting     │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

## Installation

### Prerequisites

- Python 3.8 or higher
- SQLite (included with Python)
- 4GB RAM minimum
- 2GB disk space

### Quick Start

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd kochi_metro_ai
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Generate demo data (optional)**
   ```bash
   python demo_data_generator.py
   ```

4. **Start the complete system with UI**
   ```bash
   python start_ui.py
   ```

5. **Access the system**
   - **Web Interface**: http://localhost:3000
   - **API Documentation**: http://localhost:8000/docs
   - **API Server**: http://localhost:8000
   - **Health Check**: http://localhost:8000/health

### Alternative: API Only

If you only need the API server without the web interface:

```bash
python main.py
```

Then access:
- API Documentation: http://localhost:8000/docs
- Health Check: http://localhost:8000/health

### Configuration

The system is configured through `config.py`. Key configuration options:

```python
# Metro system configuration
TOTAL_TRAINSETS = 25
DECISION_WINDOW_START = "21:00"  # IST
DECISION_WINDOW_END = "23:00"    # IST
PUNCTUALITY_TARGET = 0.995       # 99.5%

# Optimization constraints
MIN_REVENUE_TRAINS = 20
MAX_MAINTENANCE_TRAINS = 3
MIN_STANDBY_TRAINS = 2
MAX_CLEANING_TRAINS = 8
```

## Usage

### Web Interface

The system includes a comprehensive web interface accessible at http://localhost:3000:

#### 2D Depot Schematic
- Visual representation of depot layout with train positions
- Color-coded train status (Green: Service Ready, Amber: Standby, Red: Maintenance, Blue: Cleaning)
- Animated optimization showing trains moving to optimal positions
- Interactive train selection for detailed information

#### What-If Scenario Planner
- Drag-and-drop interface to modify train assignments
- Real-time conflict detection with penalty calculations
- Impact analysis showing cost implications and constraint violations
- Scenario comparison and management

#### Fitness Certificate Timeline
- Gantt chart view of all certificate expiries
- Filtering by certificate type and time period
- Visual indicators for certificate status (Valid, Expiring Soon, Expired)
- Forward planning capabilities for maintenance scheduling

#### Analytics Dashboard
- Real-time system statistics and health monitoring
- Performance charts and trend analysis
- Cost impact visualization
- Fleet utilization metrics

### Data Ingestion

#### **🌐 Web Interface Upload (Easiest)**
1. Open http://localhost:3000
2. Use the **drag & drop** interface in the left sidebar
3. Upload Excel files directly - automatic processing!

#### **📊 API Upload**
1. **Upload Excel files via API**
   ```bash
   curl -X POST "http://localhost:8000/api/v1/data/ingest/file" \
        -H "Content-Type: multipart/form-data" \
        -F "file=@maximo_export.xlsx" \
        -F "file_type=maximo"
   ```

2. **Check data status**
   ```bash
   curl "http://localhost:8000/api/v1/data/status"
   ```

#### **📄 Supported File Types**
- **maximo**: Job card data from IBM Maximo
- **fitness**: Fitness certificates (Rolling Stock, Signalling, Telecom)
- **branding**: Advertising contracts and exposure hours
- **mileage**: Train mileage and service records
- **cleaning**: Cleaning slot schedules
- **stabling**: Stabling bay information

#### **🎭 Demo Data**
```bash
# Generate sample data for testing
python demo_data_generator.py

# Test upload functionality
python test_upload.py
```

📖 **Detailed Upload Guide**: See [DATA_UPLOAD_GUIDE.md](DATA_UPLOAD_GUIDE.md)

### Optimization

1. **Run optimization**
   ```bash
   curl -X POST "http://localhost:8000/api/v1/optimize" \
        -H "Content-Type: application/json" \
        -d '{
          "include_ml_predictions": true,
          "force_optimization": false,
          "simulation_mode": false
        }'
   ```

2. **What-if simulation**
   ```bash
   curl -X POST "http://localhost:8000/api/v1/simulate/what-if" \
        -H "Content-Type: application/json" \
        -d '{
          "changes": {
            "maintenance_trains": 2,
            "cleaning_slots": 6
          }
        }'
   ```

### Monitoring

1. **System health**
   ```bash
   curl "http://localhost:8000/health"
   ```

2. **Analytics summary**
   ```bash
   curl "http://localhost:8000/api/v1/analytics/summary"
   ```

3. **ML system status**
   ```bash
   curl "http://localhost:8000/api/v1/ml/status"
   ```

## API Endpoints

### Core Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | System health check |
| GET | `/api/v1/data/status` | Current data status |
| POST | `/api/v1/data/ingest/file` | Upload and ingest data files |
| POST | `/api/v1/optimize` | Run train induction optimization |
| POST | `/api/v1/simulate/what-if` | Run what-if simulations |
| POST | `/api/v1/feedback` | Submit decision feedback |
| GET | `/api/v1/analytics/summary` | Get analytics summary |
| GET | `/api/v1/system/config` | Get system configuration |

### Data Management

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/data/ingest` | Ingest data from file path |
| GET | `/api/v1/ml/status` | ML system status |
| POST | `/api/v1/ml/retrain` | Retrain ML models |

## Scheduled Operations

The system runs several scheduled operations:

- **Daily Optimization** (21:00 IST): Automatic train induction planning
- **Data Synchronization** (Every 2 hours): Sync data from external sources
- **System Health Check** (Every hour): Monitor system health
- **ML Model Retraining** (Weekly): Retrain models with new feedback
- **System Backup** (Daily 01:00): Create system backups
- **Data Cleanup** (Weekly Sunday 03:00): Clean old logs and backups

## Data Formats

### Fitness Certificates
```csv
train_id,certificate_type,issue_date,expiry_date,status,issued_by,remarks
KM001,rolling_stock,2024-01-01,2024-02-01,valid,RS_Dept,
KM001,signalling,2024-01-15,2024-01-30,valid,Sig_Dept,
KM001,telecom,2024-01-20,2024-01-27,valid,Tel_Dept,
```

### Job Cards (Maximo Export)
```csv
train_id,job_id,status,priority,created_date,due_date,description,assigned_to
KM001,JC001,open,high,2024-01-25,2024-01-30,Brake pad replacement,John
KM002,JC002,closed,medium,2024-01-20,2024-01-25,HVAC service,Mike
```

### Branding Data
```csv
train_id,advertiser,contract_start,contract_end,target_exposure_hours,current_exposure_hours,priority
KM001,CocaCola,2024-01-01,2024-03-31,720,480,high
KM002,Pepsi,2024-01-01,2024-02-29,480,360,medium
```

## Machine Learning Models

The system includes four ML models:

1. **Category Predictor**: Predicts optimal train category assignment
2. **Confidence Predictor**: Estimates decision confidence scores
3. **Maintenance Predictor**: Predicts maintenance requirements
4. **Branding Predictor**: Predicts branding exposure outcomes

### Model Training

Models are automatically retrained when sufficient feedback data is available (minimum 50 samples). Training includes:

- Cross-validation for model validation
- Feature importance analysis
- Performance metrics tracking
- Confidence interval calculation

## Performance Metrics

### Optimization Metrics
- **Service Readiness Score**: 0-1 scale based on fitness and maintenance
- **Reliability Score**: 0-1 scale based on historical performance
- **Cost Efficiency Score**: 0-1 scale based on mileage balance
- **Branding Exposure Score**: 0-1 scale based on contract fulfillment

### System Metrics
- **Punctuality**: Target 99.5%
- **Fleet Availability**: Maximize revenue service trains
- **Maintenance Efficiency**: Minimize unscheduled maintenance
- **Energy Consumption**: Minimize shunting operations

## Troubleshooting

### Common Issues

1. **Database Connection Error**
   - Check SQLite file permissions
   - Verify database path in config.py

2. **Data Ingestion Failures**
   - Validate Excel file format
   - Check required column headers
   - Verify data types and ranges

3. **Optimization Errors**
   - Ensure sufficient train data
   - Check constraint configurations
   - Verify decision window timing

4. **API Server Issues**
   - Check port availability (default: 8000)
   - Verify firewall settings
   - Check log files for errors

### Log Files

- **Application Logs**: `logs/kochi_metro_ai.log`
- **API Logs**: Console output when running server
- **Backup Files**: `backups/` directory
- **Export Files**: `exports/` directory

## Development

### Project Structure
```
kochi_metro_ai/
├── config.py              # System configuration
├── utils.py               # Utility functions
├── data_ingestion.py      # Data ingestion module
├── decision_engine.py     # Core decision logic
├── ml_feedback.py         # Machine learning system
├── api_server.py          # FastAPI server
├── web_server.py          # Web interface server
├── main.py                # Main application
├── start_ui.py            # UI startup script
├── demo_data_generator.py # Demo data generator
├── test_integration.py    # Integration tests
├── requirements.txt       # Python dependencies
├── README.md             # This file
├── UI_README.md          # UI-specific documentation
├── static/               # Web interface files
│   ├── index.html        # Main HTML interface
│   ├── styles.css        # CSS styling
│   └── app.js           # JavaScript application
├── models/               # ML model storage
├── logs/                 # Application logs
├── backups/              # System backups
├── exports/              # Optimization exports
└── data/                 # Data storage
```

### Adding New Features

1. **New Data Sources**: Extend `DataIngestionManager`
2. **New Optimization Rules**: Modify `DecisionEngine`
3. **New ML Models**: Extend `MLFeedbackSystem`
4. **New API Endpoints**: Add to `api_server.py`

### Testing

Run tests with:
```bash
python -m pytest tests/
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support

For support and questions:
- Create an issue in the repository
- Contact the development team
- Check the documentation at `/docs` endpoint

## Roadmap

### Phase 1 (Current)
- ✅ Core optimization engine
- ✅ Data ingestion system
- ✅ Basic ML models
- ✅ REST API
- ✅ Scheduled operations
- ✅ Interactive web interface
- ✅ 2D depot schematic with animations
- ✅ What-if scenario planner
- ✅ Fitness certificate timeline
- ✅ Real-time analytics dashboard

### Phase 2 (Next)
- 🔄 Advanced ML models (Deep Learning)
- 🔄 Real-time IoT integration
- 🔄 Mobile application
- 🔄 Advanced analytics dashboard

### Phase 3 (Future)
- 📋 Multi-depot support (40 trainsets)
- 📋 Predictive maintenance
- 📋 Energy optimization
- 📋 Passenger experience optimization

## 🏗️ Architecture

The application follows a layered architecture where the Flutter frontend communicates with backend services to fetch metro-related information.

```mermaid
graph TD
    A[👤 User] --> B[📱 Flutter Mobile App]

    B --> C[🖥️ UI Layer]
    C --> D[⚙️ Business Logic]
    D --> E[📡 API / Service Layer]

    E --> F[(Metro Database)]
    E --> G[🌐 Google Maps API]
    E --> H[☁️ Firebase]

    F --> E
    G --> E
    H --> E

    E --> D
    D --> C
    C --> B
```

---

**Kochi Metro AI Decision Support System** - Transforming metro operations through intelligent automation.
