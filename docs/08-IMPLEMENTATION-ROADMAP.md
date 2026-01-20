# Implementation Roadmap

## Overview

Phased implementation plan for the Smart Delivery Routing System. Each phase includes specific deliverables, validation criteria, and estimated duration.

**Total Duration**: ~12-16 weeks (can be adjusted based on available time)

---

## Phase 1: Foundation & Infrastructure (Week 1-2)

### Objectives
- Set up development environment
- Initialize database
- Create project scaffolding
- Establish CI/CD basics

### Tasks

#### 1.1 Backend Setup
- [ ] Create Python virtual environment
- [ ] Install dependencies (FastAPI, SQLAlchemy, etc.)
- [ ] Set up project structure (hexagonal architecture)
- [ ] Configure linting (black, pylint, mypy)

```bash
# backend/requirements.txt
fastapi==0.104.0
uvicorn==0.24.0
sqlalchemy==2.0.23
asyncpg==0.29.0
geoalchemy2==0.14.2
pydantic==2.5.0
python-jose==3.3.0
passlib==1.7.4
lightgbm==4.1.0
prophet==1.1.5
scikit-learn==1.3.2
pandas==2.1.3
numpy==1.26.2
ortools==9.7.2996
celery==5.3.4
redis==5.0.1
pytest==7.4.3
pytest-asyncio==0.21.1
requests==2.31.0
```

#### 1.2 Database Setup
- [ ] Install PostgreSQL 14+ with PostGIS extension
- [ ] Create database and user
- [ ] Set up Alembic for migrations
- [ ] Create initial migration with schema from [docs/02-DATA-MODELS.md](./02-DATA-MODELS.md)

```bash
# Create database
createdb delivery_routing_db
psql delivery_routing_db -c "CREATE EXTENSION postgis;"

# Initialize Alembic
cd backend
alembic init alembic
alembic revision --autogenerate -m "initial schema"
alembic upgrade head
```

#### 1.3 Docker Setup
- [ ] Create `docker-compose.yml` for local development
- [ ] PostgreSQL + PostGIS container
- [ ] Redis container
- [ ] OSRM container (download Romania OSM data)

```yaml
# docker-compose.yml
version: '3.8'

services:
  postgres:
    image: postgis/postgis:14-3.3
    environment:
      POSTGRES_DB: delivery_routing_db
      POSTGRES_USER: delivery_user
      POSTGRES_PASSWORD: delivery_pass
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"

  osrm:
    image: osrm/osrm-backend
    ports:
      - "5000:5000"
    volumes:
      - ./data/osm:/data
    command: osrm-routed --algorithm mld /data/romania-latest.osrm

volumes:
  postgres_data:
```

#### 1.4 Testing Setup
- [ ] Configure pytest
- [ ] Set up test database
- [ ] Create fixture factories

### Validation
- ✅ Docker containers running
- ✅ Database migrations execute successfully
- ✅ pytest runs (even with 0 tests)
- ✅ Code passes linting

**Deliverable**: Working development environment

---

## Phase 2: Data Layer & Domain Models (Week 3)

### Objectives
- Implement domain entities
- Create repository pattern
- Build synthetic data generator

### Tasks

#### 2.1 Domain Models
- [ ] Implement entity classes (Zone, Courier, Order, Route)
- [ ] Add value objects (Location, TimeWindow)
- [ ] Write unit tests for domain logic

```python
# backend/src/domain/entities/courier.py
from dataclasses import dataclass
from typing import Optional, Tuple
from enum import Enum

class CourierStatus(str, Enum):
    OFFLINE = "offline"
    AVAILABLE = "available"
    BUSY = "busy"

@dataclass
class Courier:
    id: int
    name: str
    vehicle_type: str
    max_capacity: int
    status: CourierStatus
    current_location: Optional[Tuple[float, float]]
    
    def can_accept_orders(self, count: int) -> bool:
        return count <= self.max_capacity
```

#### 2.2 SQLAlchemy Models
- [ ] Create ORM models for all entities
- [ ] Test CRUD operations
- [ ] Add indexes for performance

#### 2.3 Repositories
- [ ] Implement repository interfaces (ports)
- [ ] Implement repository adapters (SQL)
- [ ] Write integration tests

```python
# backend/src/domain/ports/courier_repository.py
from abc import ABC, abstractmethod
from typing import List, Optional

class CourierRepository(ABC):
    @abstractmethod
    async def get_by_id(self, courier_id: int) -> Optional[Courier]:
        pass
    
    @abstractmethod
    async def list_available(self, zone_id: Optional[int] = None) -> List[Courier]:
        pass
    
    @abstractmethod
    async def update(self, courier: Courier) -> None:
        pass
```

#### 2.4 Data Generation
- [ ] Implement zone generator (grid-based or Voronoi)
- [ ] Implement order generator (time-varying, spatial patterns)
- [ ] Implement courier generator
- [ ] Create seeding script

```bash
python backend/scripts/seed_database.py --days=30 --zones=10 --couriers=50
```

### Validation
- ✅ All domain models have unit tests (>80% coverage)
- ✅ Repository integration tests pass
- ✅ Seed script generates 30 days of data
- ✅ Data visualizations look realistic (demand heatmap)

**Deliverable**: Database populated with synthetic data

---

## Phase 3: ML Service (Week 4-5)

### Objectives
- Implement feature engineering
- Train baseline ML model
- Create prediction API

### Tasks

#### 3.1 Feature Engineering
- [ ] Implement `DemandFeatureEngineer` class
- [ ] Add temporal features (hour, day, cyclical encoding)
- [ ] Add lag features (1h, 24h, 1 week)
- [ ] Add rolling features (mean, std)
- [ ] Test feature generation on sample data

#### 3.2 Model Training
- [ ] Implement `TrainModelUseCase`
- [ ] Extract historical data from database
- [ ] Train LightGBM model
- [ ] Evaluate on test set
- [ ] Save model to disk + metadata to DB

```bash
# Train model
python backend/scripts/train_model.py --start-date=2026-01-01 --end-date=2026-01-30 --model-type=lightgbm
```

#### 3.3 Model Inference
- [ ] Implement `PredictDemandUseCase`
- [ ] Load trained model
- [ ] Generate predictions for future time windows
- [ ] Cache predictions in Redis

#### 3.4 API Endpoints
- [ ] POST `/api/v1/ml/train`
- [ ] POST `/api/v1/ml/predict`
- [ ] POST `/api/v1/ml/predict/batch`
- [ ] GET `/api/v1/ml/models`
- [ ] GET `/api/v1/ml/models/{id}/evaluate`

### Validation
- ✅ LightGBM model trains successfully
- ✅ MAE < 5 orders on test set (target: < 3)
- ✅ Prediction API returns valid forecasts
- ✅ Feature importance plot generated

**Deliverable**: Trained demand forecasting model with API

---

## Phase 4: Routing Service (Week 6)

### Objectives
- Integrate OSRM routing engine
- Implement optimization algorithms
- Create route optimization API

### Tasks

#### 4.1 OSRM Integration
- [ ] Download and prepare OSM data for Romania
- [ ] Start OSRM container
- [ ] Implement `OSRMRoutingEngine` adapter
- [ ] Test distance matrix calculation

```python
# Test OSRM
locations = [(46.77, 23.62), (46.78, 23.63), (46.76, 23.64)]
matrix = await routing_engine.get_distance_matrix(locations)
print(matrix)  # Should return 3x3 matrix
```

#### 4.2 Greedy Optimizer (Baseline)
- [ ] Implement `GreedyNearestNeighborOptimizer`
- [ ] Test on sample orders
- [ ] Measure performance (time, distance)

#### 4.3 OR-Tools Optimizer
- [ ] Implement `ORToolsOptimizer`
- [ ] Add capacity constraints
- [ ] Add time limit parameter
- [ ] Compare with greedy baseline

#### 4.4 Route Service
- [ ] Implement `OptimizeRoutesUseCase`
- [ ] Fetch orders and couriers
- [ ] Call optimizer
- [ ] Save routes to database
- [ ] Update order assignments

#### 4.5 API Endpoints
- [ ] POST `/api/v1/routes/optimize`
- [ ] GET `/api/v1/routes/{id}`
- [ ] PUT `/api/v1/routes/{id}/stops/{stop_id}`
- [ ] POST `/api/v1/routes/compare`

### Validation
- ✅ OSRM returns realistic travel times
- ✅ Greedy optimizer produces valid routes
- ✅ OR-Tools optimizer improves on greedy by ≥10%
- ✅ Route API creates database records

**Deliverable**: Route optimization service with multiple algorithms

---

## Phase 5: Courier Allocation & Simulation (Week 7)

### Objectives
- Implement demand-based courier allocation
- Build simulation framework
- Compare baseline vs optimized strategies

### Tasks

#### 5.1 Courier Allocation
- [ ] Implement `DemandBasedAllocator`
- [ ] Assign couriers to zones based on predicted demand
- [ ] Consider courier locations and travel time

```python
# Allocate couriers for next hour
allocations = await allocator.allocate(
    time_window_start=datetime.now() + timedelta(hours=1),
    time_window_end=datetime.now() + timedelta(hours=2)
)
```

#### 5.2 Simulation Engine
- [ ] Implement `DaySimulator`
- [ ] Replay historical orders
- [ ] Simulate courier movements
- [ ] Calculate KPIs (delivery time, late deliveries)

```python
# Simulate a day
results = await simulator.simulate_day(
    date=date(2026, 1, 20),
    num_couriers=50,
    allocation_strategy='demand_based',
    routing_method='ortools'
)
```

#### 5.3 Comparison Framework
- [ ] Implement `CompareStrategiesUseCase`
- [ ] Run baseline vs optimized simulations
- [ ] Generate comparison report

#### 5.4 API Endpoints
- [ ] POST `/api/v1/couriers/allocate`
- [ ] POST `/api/v1/simulations/run`
- [ ] GET `/api/v1/simulations/{id}/status`
- [ ] GET `/api/v1/simulations/{id}/results`

### Validation
- ✅ Simulation runs complete successfully
- ✅ Optimized strategy reduces delivery time by >10%
- ✅ KPIs are realistic (avg delivery: 25-40 min)
- ✅ Simulation results saved to database

**Deliverable**: Simulation framework demonstrating system improvements

---

## Phase 6: Authentication & Core API (Week 8)

### Objectives
- Implement JWT authentication
- Create remaining CRUD endpoints
- Add API documentation

### Tasks

#### 6.1 Authentication
- [ ] Implement JWT token generation and validation
- [ ] Create `/auth/login` endpoint
- [ ] Add authentication middleware
- [ ] Implement role-based access (admin, courier)

#### 6.2 Zone API
- [ ] GET `/api/v1/zones`
- [ ] GET `/api/v1/zones/{id}`
- [ ] GET `/api/v1/zones/{id}/heatmap`

#### 6.3 Order API
- [ ] POST `/api/v1/orders`
- [ ] GET `/api/v1/orders`
- [ ] GET `/api/v1/orders/{id}`
- [ ] PUT `/api/v1/orders/{id}`

#### 6.4 Courier API
- [ ] GET `/api/v1/couriers`
- [ ] GET `/api/v1/couriers/{id}`
- [ ] PUT `/api/v1/couriers/{id}/status`

#### 6.5 WebSocket
- [ ] Implement WebSocket connection handler
- [ ] Broadcast order updates
- [ ] Broadcast courier location updates

### Validation
- ✅ Authentication works (login, token validation)
- ✅ All CRUD endpoints functional
- ✅ WebSocket broadcasts real-time updates
- ✅ Swagger docs accessible at `/docs`

**Deliverable**: Complete backend API

---

## Phase 7: Mobile App (Week 9-10)

### Objectives
- Create Flutter app skeleton
- Implement authentication
- Build admin dashboard

### Tasks

#### 7.1 Project Setup
- [ ] Initialize Flutter project
- [ ] Add dependencies (riverpod, dio, mapbox_gl, etc.)
- [ ] Set up project structure
- [ ] Configure routing (go_router)

#### 7.2 Authentication
- [ ] Build login screen
- [ ] Implement auth provider (Riverpod)
- [ ] Store JWT token securely
- [ ] Add auth interceptor to API calls

#### 7.3 Admin Dashboard
- [ ] Build dashboard screen layout
- [ ] Integrate Mapbox map
- [ ] Display zones as polygons
- [ ] Add demand heatmap layer
- [ ] Show courier markers

#### 7.4 Demand Visualization
- [ ] Implement demand forecast chart
- [ ] Show predicted vs actual orders
- [ ] Add time range selector

#### 7.5 Courier Management
- [ ] List active couriers
- [ ] Show courier status
- [ ] Display assigned routes

### Validation
- ✅ App compiles and runs on Android/iOS
- ✅ Login flow works
- ✅ Map displays zones and couriers
- ✅ Charts render correctly

**Deliverable**: Admin mobile app (MVP)

---

## Phase 8: Driver App & Navigation (Week 11)

### Objectives
- Build driver-facing screens
- Implement navigation features
- Add route progress tracking

### Tasks

#### 8.1 Active Route Screen
- [ ] Display assigned route
- [ ] Show stop list with sequence
- [ ] Display next stop details

#### 8.2 Navigation Map
- [ ] Show route polyline
- [ ] Display stop markers
- [ ] Show driver's current location (simulated)
- [ ] Update map as driver progresses

#### 8.3 Delivery Actions
- [ ] "Mark as Delivered" button
- [ ] Update stop status via API
- [ ] Move to next stop
- [ ] Complete route notification

#### 8.4 Delivery History
- [ ] Show completed deliveries
- [ ] Display performance metrics

### Validation
- ✅ Driver can view assigned route
- ✅ Navigation map shows optimal path
- ✅ Deliveries can be marked complete
- ✅ Real-time updates via WebSocket

**Deliverable**: Driver mobile app

---

## Phase 9: What-If Simulation UI (Week 12)

### Objectives
- Build simulation configuration screen
- Run simulations from mobile app
- Display comparison results

### Tasks

#### 9.1 Simulation Screen
- [ ] Add scenario configuration controls
  - Number of couriers (slider)
  - Use demand prediction (toggle)
  - Routing method (dropdown)
- [ ] "Run Simulation" button
- [ ] Progress indicator

#### 9.2 Results Visualization
- [ ] Display baseline vs optimized metrics
- [ ] Show % improvements
- [ ] Add comparison charts (bar charts)

#### 9.3 Historical Simulations
- [ ] List past simulation runs
- [ ] View saved results

### Validation
- ✅ Simulation can be triggered from app
- ✅ Results display correctly
- ✅ Improvements are clearly visualized

**Deliverable**: What-if simulation interface

---

## Phase 10: Experiments & Evaluation (Week 13-14)

### Objectives
- Run all experiments from research methodology
- Collect metrics
- Generate visualizations

### Tasks

#### 10.1 ML Experiments
- [ ] Train Prophet model for comparison
- [ ] Evaluate prediction accuracy
- [ ] Generate feature importance plots
- [ ] Test different prediction horizons

#### 10.2 Routing Experiments
- [ ] Compare greedy vs OR-Tools on various sizes
- [ ] Measure computation times
- [ ] Calculate % improvements

#### 10.3 End-to-End Simulation
- [ ] Run baseline simulation (7 days, 10 runs)
- [ ] Run optimized simulation (7 days, 10 runs)
- [ ] Calculate KPIs with confidence intervals
- [ ] Perform statistical tests (t-test)

#### 10.4 What-If Scenarios
- [ ] Demand spike scenario
- [ ] More couriers scenario
- [ ] Reduced capacity scenario

#### 10.5 Visualization
- [ ] Generate all plots for thesis
  - Demand heatmaps
  - Forecast accuracy over time
  - Route comparison maps
  - KPI comparison charts
  - Box plots for distributions

### Validation
- ✅ All hypotheses tested
- ✅ Statistical significance achieved (p < 0.05)
- ✅ Results meet success criteria
- ✅ All figures generated

**Deliverable**: Complete experimental results

---

## Phase 11: Documentation & Polish (Week 15-16)

### Objectives
- Write dissertation chapters
- Refine code quality
- Prepare demo

### Tasks

#### 11.1 Code Quality
- [ ] Increase test coverage to >80%
- [ ] Add docstrings to all public functions
- [ ] Refactor any technical debt
- [ ] Run security audit

#### 11.2 Documentation
- [ ] Update README with setup instructions
- [ ] Create API documentation (beyond Swagger)
- [ ] Add architecture diagrams
- [ ] Document deployment process

#### 11.3 Dissertation Writing
- [ ] Introduction chapter
- [ ] Literature review chapter
- [ ] System design chapter
- [ ] Implementation chapter
- [ ] Experiments & results chapter
- [ ] Discussion & conclusion

#### 11.4 Demo Preparation
- [ ] Create demo script
- [ ] Record demo video (optional)
- [ ] Prepare presentation slides

### Validation
- ✅ Code passes all quality checks
- ✅ Documentation is complete
- ✅ Dissertation draft ready for review

**Deliverable**: Complete dissertation and system

---

## Milestones & Checkpoints

### Checkpoint 1 (End of Week 4)
**Review**: ML model trained, basic API functional  
**Decision Point**: Is prediction accuracy acceptable? (MAE < 5)

### Checkpoint 2 (End of Week 7)
**Review**: Simulation framework working, baseline established  
**Decision Point**: Are improvements significant? (>10% delivery time reduction)

### Checkpoint 3 (End of Week 11)
**Review**: Mobile app functional  
**Decision Point**: Are all features implemented? Any scope cuts needed?

### Final Review (Week 15)
**Review**: All experiments complete, draft ready  
**Go/No-Go**: Submit dissertation?

---

## Risk Mitigation

### Risk: ML Accuracy Below Target
**Mitigation**:
- Try additional features (weather, events)
- Ensemble multiple models
- Adjust target threshold in discussion
- Focus on relative improvement (vs absolute accuracy)

### Risk: OSRM Routing Too Slow
**Mitigation**:
- Reduce map region (city-only, not full Romania)
- Use cached distance matrices
- Fall back to Euclidean distance estimates

### Risk: Simulation Takes Too Long
**Mitigation**:
- Reduce number of simulation days (7 → 3)
- Reduce number of replications (10 → 5)
- Parallelize simulations
- Use fewer zones

### Risk: Mobile App Delays
**Mitigation**:
- Focus on admin dashboard only
- Simplify driver app (basic MVP)
- Use web app instead of mobile (React)

---

## Optional Enhancements (If Time Permits)

### Advanced ML
- [ ] LSTM model for comparison
- [ ] Hyperparameter optimization (Optuna)
- [ ] Ensemble forecaster

### Advanced Routing
- [ ] Genetic algorithm solver
- [ ] Time window constraints
- [ ] Multi-depot support

### Additional Features
- [ ] Real-time traffic integration
- [ ] Weather API integration
- [ ] Customer rating system
- [ ] Cost optimization (vs time)

---

## Quick Start Commands

```bash
# 1. Clone and setup
git clone <repo_url>
cd smart-delivery-routing

# 2. Start infrastructure
docker-compose up -d

# 3. Backend setup
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
alembic upgrade head

# 4. Seed database
python scripts/seed_database.py --days=30

# 5. Train model
python scripts/train_model.py

# 6. Start API
uvicorn src.main:app --reload

# 7. Mobile app
cd ../mobile
flutter pub get
flutter run
```

---

*This roadmap provides a structured path from zero to a complete dissertation-ready system. Adjust timelines based on your availability and experience level.*
