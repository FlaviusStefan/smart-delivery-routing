# Smart Delivery Routing System - System Architecture

## Executive Summary

This document describes the architecture of a production-grade Smart Delivery Routing System that combines machine learning demand forecasting with multi-stop route optimization. The system is designed for a master's dissertation in Mobile Applications and Internet Technologies in E-Business.

**Core Innovation**: Predictive courier allocation based on spatiotemporal demand forecasting, reducing average delivery time by proactively positioning couriers before demand peaks occur.

---

## 1. High-Level Architecture

### 1.1 System Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                        Mobile Application                        │
│  (Flutter)                                                       │
│  - Admin Dashboard (demand heatmaps, courier allocation)        │
│  - Driver App (optimized routes, navigation)                    │
│  - What-If Simulation Interface                                 │
└────────────────┬────────────────────────────────────────────────┘
                 │ REST/WebSocket
                 │
┌────────────────▼────────────────────────────────────────────────┐
│                       API Gateway Layer                          │
│  (FastAPI)                                                       │
│  - Authentication & Authorization                                │
│  - Rate Limiting                                                 │
│  - Request Routing                                               │
└────┬───────────┬──────────────┬──────────────┬──────────────────┘
     │           │              │              │
     │           │              │              │
┌────▼───┐  ┌───▼──────┐  ┌────▼─────┐  ┌────▼──────────┐
│  ML    │  │ Routing  │  │  Courier │  │  Simulation   │
│Service │  │ Service  │  │  Service │  │  Service      │
└────┬───┘  └────┬─────┘  └────┬─────┘  └────┬──────────┘
     │           │              │              │
     └───────────┴──────────────┴──────────────┘
                      │
         ┌────────────▼───────────────┐
         │    Data Layer              │
         │  - PostgreSQL + PostGIS    │
         │  - TimescaleDB (optional)  │
         └────────────┬───────────────┘
                      │
         ┌────────────▼───────────────┐
         │   External Services        │
         │  - OSRM / GraphHopper      │
         │  - OpenStreetMap           │
         └────────────────────────────┘
```

### 1.2 Architectural Style

**Layered + Hexagonal Architecture**

**Why**: 
- **Layered**: Clear separation between presentation, application, domain, and infrastructure
- **Hexagonal**: Ports & adapters pattern allows swapping ML models, routing engines, and databases without touching business logic
- **Academic defensibility**: Well-documented pattern with clear reasoning for scalability and testability

**Layers**:
1. **Presentation Layer**: FastAPI controllers, mobile UI
2. **Application Layer**: Use cases, orchestration, API facades
3. **Domain Layer**: Core business logic (demand prediction, courier allocation, route optimization)
4. **Infrastructure Layer**: Database, external APIs, ML model storage

---

## 2. Component Architecture

### 2.1 ML Service

**Responsibilities**:
- Train and serve demand forecasting models
- Feature engineering pipeline
- Model versioning and A/B testing
- Batch prediction for historical analysis
- Real-time prediction for live operations

**Modules**:

```
ml_service/
├── domain/
│   ├── models/
│   │   ├── demand_forecaster.py        # Abstract interface
│   │   ├── lightgbm_forecaster.py
│   │   ├── prophet_forecaster.py
│   │   └── ensemble_forecaster.py
│   └── features/
│       ├── feature_engineer.py
│       ├── temporal_features.py
│       └── spatial_features.py
├── application/
│   ├── train_model_usecase.py
│   ├── predict_demand_usecase.py
│   └── evaluate_model_usecase.py
└── infrastructure/
    ├── model_repository.py
    ├── feature_store.py
    └── metrics_tracker.py
```

**Design Decisions**:
- **Strategy Pattern** for model selection (swap LightGBM/Prophet/LSTM)
- **Repository Pattern** for model persistence
- **Pipeline Pattern** for feature engineering (composable, testable)

**ML Models**:

| Model | Purpose | Pros | Cons |
|-------|---------|------|------|
| **LightGBM** | Primary forecaster | Fast, handles complex interactions, handles missing data | Less interpretable |
| **Prophet** | Comparison baseline | Good for seasonality, interpretable | Slower, limited feature engineering |
| **LSTM** | Optional deep learning | Captures long-term dependencies | Requires more data, slower training |

**Feature Engineering**:
```python
# Time-based features
- hour_of_day (0-23)
- day_of_week (0-6)
- is_weekend (bool)
- is_holiday (bool)
- hour_sin, hour_cos (cyclical encoding)

# Lag features
- orders_last_hour
- orders_same_hour_yesterday
- orders_same_hour_last_week
- rolling_avg_3h, rolling_avg_24h

# Spatial features
- zone_id
- zone_population_density
- zone_commercial_density
- distance_to_city_center

# Event features
- weather_condition (if available)
- is_promotional_period
```

**Evaluation Metrics**:
- **MAE (Mean Absolute Error)**: Primary metric
- **MAPE (Mean Absolute Percentage Error)**: Relative error
- **RMSE**: Penalize large errors
- **Coverage**: % of predictions within ±20% of actual

---

### 2.2 Routing Service

**Responsibilities**:
- Generate optimized multi-stop routes
- Calculate route metrics (distance, time, fuel cost)
- Compare baseline vs optimized routing
- Handle dynamic re-routing

**Problem Formulation**:

**Capacitated Vehicle Routing Problem (CVRP)**

$$
\min \sum_{i,j} c_{ij} \cdot x_{ij}
$$

Subject to:
- Each order visited exactly once
- Courier capacity constraints
- Route continuity constraints
- Time window constraints (optional)

**Modules**:

```
routing_service/
├── domain/
│   ├── models/
│   │   ├── route.py
│   │   ├── delivery_node.py
│   │   └── courier.py
│   ├── solvers/
│   │   ├── route_optimizer.py          # Abstract interface
│   │   ├── ortools_optimizer.py        # Google OR-Tools
│   │   ├── greedy_optimizer.py         # Baseline
│   │   └── genetic_optimizer.py        # Optional
│   └── engines/
│       ├── routing_engine.py           # Abstract
│       ├── osrm_engine.py
│       └── graphhopper_engine.py
├── application/
│   ├── optimize_routes_usecase.py
│   ├── calculate_route_metrics_usecase.py
│   └── compare_routes_usecase.py
└── infrastructure/
    └── routing_engine_client.py
```

**Algorithms**:

| Approach | Complexity | Use Case |
|----------|------------|----------|
| **Greedy (Nearest Neighbor)** | O(n²) | Baseline |
| **Google OR-Tools** | Heuristic | Production solver |
| **Genetic Algorithm** | Configurable | Research comparison |

**Routing Engine Choice**:
- **OSRM**: Open-source, fast, Docker-ready
- **GraphHopper**: More features (time windows, multiple vehicles)
- **Decision**: Start with OSRM for simplicity, abstract interface allows switching

---

### 2.3 Courier Service

**Responsibilities**:
- Dynamic courier allocation based on predicted demand
- Courier state management (available, busy, offline)
- Zone assignment optimization
- Workload balancing

**Allocation Algorithm**:

1. **Input**: Predicted demand per zone × time window
2. **Output**: Courier → Zone assignment
3. **Objective**: Minimize expected delivery time
4. **Constraints**: 
   - Courier availability
   - Travel time to zone
   - Max couriers per zone

**Modules**:

```
courier_service/
├── domain/
│   ├── models/
│   │   ├── courier.py
│   │   ├── zone.py
│   │   └── allocation.py
│   ├── strategies/
│   │   ├── allocator.py                # Abstract
│   │   ├── demand_based_allocator.py
│   │   └── proximity_allocator.py
│   └── policies/
│       └── reallocation_policy.py
├── application/
│   ├── allocate_couriers_usecase.py
│   ├── update_courier_status_usecase.py
│   └── rebalance_couriers_usecase.py
└── infrastructure/
    └── courier_repository.py
```

---

### 2.4 Simulation Service

**Responsibilities**:
- Generate synthetic order data
- Replay historical days with different strategies
- Calculate KPIs for comparison
- Support what-if analysis

**Simulation Types**:

1. **Historical Replay**: 
   - Use actual historical orders
   - Compare baseline vs ML-driven routing

2. **Synthetic Generation**:
   - Generate orders based on statistical distributions
   - Useful when real data is limited

3. **What-If Scenarios**:
   - "What if we add 5 more couriers?"
   - "What if demand increases 20%?"

**Modules**:

```
simulation_service/
├── domain/
│   ├── generators/
│   │   ├── order_generator.py
│   │   └── demand_pattern_generator.py
│   ├── simulators/
│   │   ├── day_simulator.py
│   │   └── scenario_simulator.py
│   └── metrics/
│       └── kpi_calculator.py
├── application/
│   ├── run_simulation_usecase.py
│   └── compare_scenarios_usecase.py
└── infrastructure/
    └── simulation_repository.py
```

**Key Metrics**:
- Average delivery time
- 95th percentile delivery time
- % of deliveries > target time
- Courier utilization rate
- Total distance traveled
- Cost per delivery

---

## 3. Data Architecture

### 3.1 Database Schema

**Technology**: PostgreSQL 14+ with PostGIS extension

**Why**:
- **PostgreSQL**: ACID compliance, JSON support, mature ecosystem
- **PostGIS**: Geospatial queries (distance, containment, routing)
- **TimescaleDB** (optional): Time-series optimization for historical data

**Core Tables**:

```sql
-- Geographic zones
CREATE TABLE zones (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    geometry GEOMETRY(POLYGON, 4326) NOT NULL,  -- WGS84
    population_density FLOAT,
    commercial_density FLOAT,
    created_at TIMESTAMP DEFAULT NOW()
);
CREATE INDEX idx_zones_geom ON zones USING GIST(geometry);

-- Couriers
CREATE TABLE couriers (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    phone VARCHAR(20),
    vehicle_type VARCHAR(20),  -- bike, scooter, car
    max_capacity INT DEFAULT 10,
    status VARCHAR(20) DEFAULT 'offline',  -- offline, available, busy
    current_location GEOMETRY(POINT, 4326),
    current_zone_id INT REFERENCES zones(id),
    created_at TIMESTAMP DEFAULT NOW()
);
CREATE INDEX idx_couriers_location ON couriers USING GIST(current_location);

-- Orders
CREATE TABLE orders (
    id SERIAL PRIMARY KEY,
    customer_id INT,
    pickup_location GEOMETRY(POINT, 4326) NOT NULL,
    delivery_location GEOMETRY(POINT, 4326) NOT NULL,
    zone_id INT REFERENCES zones(id),
    created_at TIMESTAMP NOT NULL,
    scheduled_delivery_time TIMESTAMP,
    actual_delivery_time TIMESTAMP,
    status VARCHAR(20) DEFAULT 'pending',  -- pending, assigned, in_transit, delivered, cancelled
    assigned_courier_id INT REFERENCES couriers(id),
    assigned_route_id INT,
    priority INT DEFAULT 0
);
CREATE INDEX idx_orders_created ON orders(created_at);
CREATE INDEX idx_orders_zone_time ON orders(zone_id, created_at);
CREATE INDEX idx_orders_delivery_location ON orders USING GIST(delivery_location);

-- Routes (optimized multi-stop routes)
CREATE TABLE routes (
    id SERIAL PRIMARY KEY,
    courier_id INT REFERENCES couriers(id),
    created_at TIMESTAMP DEFAULT NOW(),
    status VARCHAR(20) DEFAULT 'planned',  -- planned, in_progress, completed
    optimization_method VARCHAR(50),  -- greedy, ortools, genetic
    total_distance FLOAT,  -- meters
    estimated_duration FLOAT,  -- seconds
    actual_duration FLOAT,
    route_geometry GEOMETRY(LINESTRING, 4326)
);

-- Route stops (order sequence in route)
CREATE TABLE route_stops (
    id SERIAL PRIMARY KEY,
    route_id INT REFERENCES routes(id) ON DELETE CASCADE,
    order_id INT REFERENCES orders(id),
    stop_sequence INT NOT NULL,
    estimated_arrival TIMESTAMP,
    actual_arrival TIMESTAMP,
    UNIQUE(route_id, stop_sequence)
);

-- Demand predictions
CREATE TABLE demand_predictions (
    id SERIAL PRIMARY KEY,
    zone_id INT REFERENCES zones(id),
    prediction_time TIMESTAMP NOT NULL,  -- When prediction was made
    target_time TIMESTAMP NOT NULL,       -- Time window being predicted
    predicted_orders FLOAT NOT NULL,
    actual_orders INT,
    model_version VARCHAR(50),
    features JSONB,
    created_at TIMESTAMP DEFAULT NOW()
);
CREATE INDEX idx_demand_zone_target ON demand_predictions(zone_id, target_time);

-- Courier allocations (historical)
CREATE TABLE courier_allocations (
    id SERIAL PRIMARY KEY,
    courier_id INT REFERENCES couriers(id),
    zone_id INT REFERENCES zones(id),
    start_time TIMESTAMP NOT NULL,
    end_time TIMESTAMP,
    allocation_method VARCHAR(50),  -- demand_based, manual, proximity
    predicted_demand FLOAT,
    actual_orders_served INT
);

-- Model metadata
CREATE TABLE ml_models (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    version VARCHAR(50) NOT NULL,
    model_type VARCHAR(50),  -- lightgbm, prophet, lstm
    hyperparameters JSONB,
    training_metrics JSONB,
    trained_at TIMESTAMP DEFAULT NOW(),
    is_active BOOLEAN DEFAULT FALSE,
    UNIQUE(name, version)
);

-- Simulation runs
CREATE TABLE simulation_runs (
    id SERIAL PRIMARY KEY,
    name VARCHAR(200),
    scenario_config JSONB,  -- parameters for what-if
    start_time TIMESTAMP NOT NULL,
    end_time TIMESTAMP NOT NULL,
    baseline_metrics JSONB,
    optimized_metrics JSONB,
    created_at TIMESTAMP DEFAULT NOW()
);
```

**Key Design Decisions**:
- **PostGIS geometries**: Enable spatial queries (find orders in zone, courier-to-order distance)
- **JSONB fields**: Flexible storage for features, metrics, config without schema changes
- **Separate predictions table**: Allows retrospective evaluation of forecast accuracy
- **Route stops**: Normalized design for multi-stop routes
- **Indexing**: Critical for zone-time queries and spatial lookups

---

### 3.2 Data Flow

```
┌──────────────┐
│ Historical   │
│ Order Data   │
└──────┬───────┘
       │
       ▼
┌──────────────────┐
│ Feature          │
│ Engineering      │
└──────┬───────────┘
       │
       ▼
┌──────────────────┐    ┌──────────────┐
│ ML Training      │───▶│ Trained      │
│ Pipeline         │    │ Models       │
└──────────────────┘    └──────┬───────┘
                                │
                                ▼
┌──────────────┐         ┌─────────────┐
│ Live Orders  │────────▶│ Demand      │
│ Stream       │         │ Prediction  │
└──────────────┘         └──────┬──────┘
                                │
                                ▼
                         ┌──────────────┐
                         │ Courier      │
                         │ Allocation   │
                         └──────┬───────┘
                                │
       ┌────────────────────────┴────────────────┐
       │                                         │
       ▼                                         ▼
┌──────────────┐                         ┌──────────────┐
│ Route        │                         │ Mobile App   │
│ Optimization │                         │ (Real-time   │
└──────┬───────┘                         │  Updates)    │
       │                                 └──────────────┘
       ▼
┌──────────────┐
│ Courier      │
│ Navigation   │
└──────────────┘
```

---

## 4. Technology Stack

### 4.1 Backend

| Component | Technology | Justification |
|-----------|-----------|---------------|
| **Web Framework** | FastAPI | Async support, auto-docs, type validation, modern Python |
| **Database** | PostgreSQL 14 + PostGIS | Geospatial queries, ACID, mature |
| **ORM** | SQLAlchemy 2.0 | Flexible, supports async, testable |
| **ML Framework** | scikit-learn, LightGBM, Prophet | Industry standard, good documentation |
| **Routing Engine** | OSRM (Docker) | Open-source, fast, self-hosted |
| **Optimization** | Google OR-Tools | Production-grade VRP solver |
| **Task Queue** | Celery + Redis | Async ML training, batch jobs |
| **Caching** | Redis | Session storage, prediction cache |
| **Testing** | pytest, pytest-asyncio | De facto standard |
| **API Docs** | OpenAPI (Swagger) | Auto-generated from FastAPI |

### 4.2 Mobile

| Component | Technology | Justification |
|-----------|-----------|---------------|
| **Framework** | Flutter | Cross-platform, performant, rich UI |
| **State Management** | Riverpod | Modern, testable, reactive |
| **Maps** | Mapbox SDK | Beautiful, customizable heatmaps |
| **HTTP Client** | Dio | Interceptors, retry logic |
| **Local Storage** | Hive | Fast, NoSQL, offline support |
| **Charts** | fl_chart | Native Dart, performant |

### 4.3 DevOps & Deployment

| Component | Technology | Justification |
|-----------|-----------|---------------|
| **Containerization** | Docker, Docker Compose | Reproducible environments |
| **CI/CD** | GitHub Actions | Free, integrated |
| **Code Quality** | Black, Pylint, MyPy | Consistent formatting, type safety |
| **Documentation** | MkDocs | Markdown-based, easy to maintain |

---

## 5. API Design Principles

### 5.1 RESTful Conventions

- **Resources**: `/zones`, `/couriers`, `/orders`, `/routes`
- **Verbs**: GET (read), POST (create), PUT (update), DELETE (remove)
- **Versioning**: `/api/v1/...`
- **Pagination**: `?page=1&limit=50`
- **Filtering**: `?zone_id=5&status=pending`
- **Sorting**: `?sort=created_at&order=desc`

### 5.2 Response Format

```json
{
  "success": true,
  "data": { ... },
  "meta": {
    "timestamp": "2026-01-19T10:30:00Z",
    "request_id": "abc123"
  },
  "pagination": {
    "page": 1,
    "limit": 50,
    "total": 237
  }
}
```

### 5.3 Error Handling

```json
{
  "success": false,
  "error": {
    "code": "INVALID_ZONE",
    "message": "Zone ID 999 does not exist",
    "details": { ... }
  },
  "meta": {
    "timestamp": "2026-01-19T10:30:00Z",
    "request_id": "abc123"
  }
}
```

---

## 6. Security & Performance

### 6.1 Security

- **Authentication**: JWT tokens
- **Authorization**: Role-based (admin, courier, system)
- **API Rate Limiting**: 100 req/min per user
- **Input Validation**: Pydantic models
- **SQL Injection**: Parameterized queries via ORM
- **CORS**: Restrict to mobile app domain

### 6.2 Performance

- **Database**:
  - Index on zone_id + created_at
  - Spatial indexes (GIST)
  - Connection pooling (50 connections)
  
- **Caching**:
  - Demand predictions (5 min TTL)
  - Zone geometries (1 hour TTL)
  - Route calculations (varies)

- **Async Processing**:
  - ML training: Celery background jobs
  - Route optimization: Queue for > 50 stops
  
- **Mobile**:
  - Lazy loading for lists
  - Offline-first architecture
  - WebSocket for real-time updates

---

## 7. Scalability Considerations

### 7.1 Current Design (Single City)

- Expected load: 1000 orders/hour peak
- 100 active couriers
- 50 zones
- 1 database instance

### 7.2 Future Scaling (Multi-City)

**Horizontal Scaling**:
- Microservices per city (or region)
- Load balancer (nginx)
- Database sharding by city_id

**Vertical Scaling**:
- Database: Read replicas
- ML inference: Model serving cluster (TensorFlow Serving)
- Routing: OSRM instances per region

---

## 8. Testing Strategy

### 8.1 Backend

| Type | Tool | Coverage Target |
|------|------|-----------------|
| Unit | pytest | 80% |
| Integration | pytest + TestContainers | Critical paths |
| E2E | Postman / Newman | API contracts |
| Load | Locust | 1000 req/s |

### 8.2 Mobile

| Type | Tool | Coverage Target |
|------|------|-----------------|
| Unit | Flutter test | 70% |
| Widget | Flutter widget test | Key screens |
| Integration | Flutter integration test | Happy paths |

### 8.3 ML

- **Training**: Cross-validation (5-fold)
- **Evaluation**: Hold-out test set (last 2 weeks)
- **Monitoring**: Prediction drift detection

---

## 9. Deployment Architecture

### 9.1 Development

```
docker-compose.yml:
  - postgres (PostGIS)
  - redis
  - osrm
  - backend (FastAPI)
  - celery worker
```

### 9.2 Production (VPS / Cloud)

```
┌─────────────┐
│   Nginx     │  (reverse proxy, SSL)
└──────┬──────┘
       │
┌──────▼──────┐
│  FastAPI    │  (2-4 Gunicorn workers)
└──────┬──────┘
       │
┌──────▼──────┐
│ PostgreSQL  │  (PostGIS enabled)
└─────────────┘

┌─────────────┐
│   Redis     │  (cache, Celery broker)
└─────────────┘

┌─────────────┐
│   OSRM      │  (routing engine)
└─────────────┘

┌─────────────┐
│   Celery    │  (background jobs)
└─────────────┘
```

---

## 10. Monitoring & Observability

### 10.1 Metrics

- **Business**:
  - Orders per hour
  - Average delivery time
  - Courier utilization
  
- **System**:
  - API response time (p50, p95, p99)
  - Database query time
  - ML inference latency
  - Cache hit rate

### 10.2 Logging

- **Structured logging**: JSON format
- **Levels**: DEBUG, INFO, WARNING, ERROR
- **Centralized**: ELK stack or Loki (optional)

### 10.3 Alerting

- API error rate > 5%
- Prediction accuracy drops > 20%
- Database connection pool exhausted

---

## 11. Assumptions & Limitations

### 11.1 Assumptions

1. Orders have fixed delivery locations (not real-time updates)
2. Couriers accept assigned routes (no rejections)
3. Traffic conditions are approximated by time-of-day
4. Zones are pre-defined (not dynamic clustering)
5. Single depot for all couriers (can be extended)

### 11.2 Limitations

1. Does not handle last-minute cancellations
2. No multi-modal routing (e.g., bike + train)
3. Time window constraints are soft (not hard)
4. Weather impact is simplified
5. No real-time courier location tracking (simulated)

### 11.3 Future Extensions

- Real-time re-routing on traffic changes
- Multi-depot support
- Customer preferences (courier rating, vehicle type)
- Carbon footprint optimization
- Integration with payment systems

---

## 12. Research Contribution

### 12.1 Novel Aspects

1. **Integrated System**: Most research focuses on either forecasting OR routing, not both
2. **Proactive Allocation**: Couriers positioned before demand peaks (not reactive)
3. **What-If Analysis**: Mobile interface for decision support
4. **Production-Ready**: Not just algorithm, but full system architecture

### 12.2 Academic Value

- **Reproducible**: Docker-based setup, open datasets
- **Measurable**: Clear KPIs, A/B comparison
- **Extensible**: Clean architecture allows adding new models
- **Documented**: Every decision justified

---

## 13. Next Steps

See [docs/09-IMPLEMENTATION-ROADMAP.md](./09-IMPLEMENTATION-ROADMAP.md) for detailed implementation phases.

**Immediate Actions**:
1. ✅ Scaffold backend project structure
2. ✅ Set up PostgreSQL + PostGIS
3. ✅ Implement core domain models
4. ✅ Create synthetic data generator
5. ✅ Build baseline ML model (LightGBM)

---

*This architecture document is a living document. Update as design evolves.*
