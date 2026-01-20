# Smart Delivery Routing System - Master Context

**Project**: Smart Delivery Routing System with ML Demand Prediction  
**Purpose**: Master's Dissertation in Mobile Applications and Internet Technologies in E-Business  
**Created**: January 19, 2026  
**Last Updated**: January 19, 2026

---

## 🎯 Project Summary

### Problem Statement
Build an intelligent delivery routing system that combines machine learning demand forecasting with route optimization to reduce delivery times and improve operational efficiency.

### Core Innovation
**Proactive courier allocation** based on predicted demand, allowing couriers to be positioned in high-demand zones before orders arrive, rather than reacting after orders are placed.

### Key Components
1. **ML Demand Forecasting**: Predict hourly order volume per zone
2. **Route Optimization**: Multi-stop delivery routing using VRP solvers
3. **Courier Allocation**: Assign couriers to zones based on predictions
4. **Mobile App**: Visualize demand, routes, and enable what-if simulations
5. **Simulation Engine**: Compare baseline vs optimized strategies

---

## 📚 Document Index

### Core Documentation

| Document | Purpose | Key Content |
|----------|---------|-------------|
| [01-ARCHITECTURE.md](./01-ARCHITECTURE.md) | System design | Components, tech stack, design decisions |
| [02-DATA-MODELS.md](./02-DATA-MODELS.md) | Database schema | Tables, relationships, data generation |
| [03-API-SPECIFICATION.md](./03-API-SPECIFICATION.md) | REST API | Endpoints, request/response formats |
| [04-ML-PIPELINE.md](./04-ML-PIPELINE.md) | Machine learning | Feature engineering, training, inference |
| [05-ROUTING-OPTIMIZATION.md](./05-ROUTING-OPTIMIZATION.md) | Route optimization | VRP formulation, algorithms, OSRM |
| [06-MOBILE-APP.md](./06-MOBILE-APP.md) | Flutter app | Screens, state management, maps |
| [07-RESEARCH-METHODOLOGY.md](./07-RESEARCH-METHODOLOGY.md) | Experiments | Research questions, hypotheses, metrics |
| [08-IMPLEMENTATION-ROADMAP.md](./08-IMPLEMENTATION-ROADMAP.md) | Build plan | Phases, tasks, validation criteria |

---

## 🏗️ System Architecture (Quick Reference)

### High-Level Components

```
Mobile App (Flutter)
    ↓ REST API
Backend (FastAPI)
    ├── ML Service (demand prediction)
    ├── Routing Service (route optimization)
    ├── Courier Service (allocation)
    └── Simulation Service (what-if analysis)
    ↓
Database (PostgreSQL + PostGIS)
    ↓
External Services (OSRM routing engine)
```

### Technology Stack

**Backend**:
- FastAPI (async Python web framework)
- PostgreSQL 14 + PostGIS (geospatial database)
- LightGBM (ML forecasting)
- Google OR-Tools (VRP solver)
- OSRM (routing engine)
- Redis (caching, Celery broker)

**Mobile**:
- Flutter 3.x (cross-platform)
- Riverpod (state management)
- Mapbox SDK (maps and heatmaps)
- Dio (HTTP client)

**Infrastructure**:
- Docker + Docker Compose
- GitHub Actions (CI/CD)

---

## 🗄️ Data Model (Quick Reference)

### Core Entities

**Zone**: Geographic service area
- Polygon boundary
- Population/commercial density
- Used for demand aggregation

**Courier**: Delivery personnel
- Vehicle type (bike/scooter/car/van)
- Capacity (max orders)
- Status (offline/available/busy)
- Current location

**Order**: Delivery request
- Pickup/delivery locations
- Created timestamp
- Status (pending/assigned/in_transit/delivered)
- Assigned courier/route

**Route**: Optimized delivery path
- Courier assignment
- Ordered list of stops
- Total distance/time
- Route geometry (for visualization)

**DemandPrediction**: ML forecast
- Zone + time window
- Predicted order count
- Actual count (for evaluation)
- Model version

---

## 🤖 Machine Learning (Quick Reference)

### Problem Type
Time-series regression: Predict # of orders per zone per hour

### Models
1. **LightGBM** (primary) - gradient boosting
2. **Prophet** (comparison) - time-series decomposition
3. **LSTM** (optional) - deep learning

### Features
- **Temporal**: hour, day_of_week, is_weekend, is_holiday
- **Cyclical**: sin/cos encoding of hour, day
- **Lag**: orders 1h, 24h, 168h ago
- **Rolling**: moving averages (3h, 6h, 24h)
- **Spatial**: zone density, area

### Metrics
- **MAE** (Mean Absolute Error): < 3 orders target
- **MAPE** (Mean Absolute Percentage Error): < 20% target
- **Coverage**: % within ±20% actual

### Training
- 30 days historical data
- 80/10/10 train/validation/test split
- 5-fold time-series cross-validation

---

## 🚗 Routing Optimization (Quick Reference)

### Problem Type
Capacitated Vehicle Routing Problem (CVRP)

### Objective
Minimize total delivery time while respecting courier capacity

### Algorithms
1. **Greedy Nearest Neighbor** (baseline) - O(n²), fast but suboptimal
2. **Google OR-Tools** (primary) - near-optimal, <5s for 50 stops
3. **Genetic Algorithm** (optional) - research comparison

### Routing Engine
- **OSRM** (Open Source Routing Machine)
- Uses OpenStreetMap road network
- Provides distance/time matrices
- Self-hosted via Docker

### Expected Improvements
- OR-Tools vs Greedy: 15-30% distance reduction
- End-to-end system: 20%+ delivery time reduction

---

## 📱 Mobile App (Quick Reference)

### Admin Dashboard
- Demand heatmap (predicted order density by zone)
- Courier locations (real-time markers)
- Key metrics (active couriers, pending orders, avg delivery time)
- What-if simulation controls

### Driver App
- Active route display
- Turn-by-turn navigation
- Next stop details
- "Mark as Delivered" action

### Features
- Offline support (Hive local storage)
- Real-time updates (WebSocket)
- Beautiful maps (Mapbox)
- Charts (fl_chart)

---

## 🔬 Research Questions (Quick Reference)

### Primary (RQ1)
To what extent can ML-driven demand prediction improve routing efficiency vs reactive approaches?

### Secondary
- RQ2: Prediction accuracy (MAE target: < 3 orders)
- RQ3: Algorithm trade-offs (speed vs quality)
- RQ4: Impact on KPIs (delivery time, late deliveries)
- RQ5: Decision support effectiveness (what-if scenarios)

### Hypotheses
- H1: LightGBM achieves MAE < 3 orders
- H2: OR-Tools improves distance by ≥15% vs greedy
- H3: Integrated system reduces delivery time by ≥20%
- H4: LightGBM outperforms Prophet (p < 0.05)

### Evaluation Metrics
- **ML**: MAE, RMSE, MAPE, Coverage
- **Routing**: Total distance, computation time
- **System**: Avg delivery time, P95 time, late %, courier utilization

---

## 🛠️ Implementation Status

### Phase 1: Foundation (Week 1-2)
**Status**: Ready to start  
**Tasks**: Docker setup, database, project scaffolding  
**Deliverable**: Dev environment

### Phase 2: Data Layer (Week 3)
**Status**: Designed (see [02-DATA-MODELS.md](./02-DATA-MODELS.md))  
**Tasks**: Domain models, repositories, data generator  
**Deliverable**: Populated database

### Phase 3: ML Service (Week 4-5)
**Status**: Designed (see [04-ML-PIPELINE.md](./04-ML-PIPELINE.md))  
**Tasks**: Feature engineering, training, prediction API  
**Deliverable**: Trained model + API

### Phase 4: Routing Service (Week 6)
**Status**: Designed (see [05-ROUTING-OPTIMIZATION.md](./05-ROUTING-OPTIMIZATION.md))  
**Tasks**: OSRM integration, optimizers, route API  
**Deliverable**: Route optimization service

### Phase 5: Simulation (Week 7)
**Status**: Designed  
**Tasks**: Courier allocation, simulation engine  
**Deliverable**: Baseline vs optimized comparison

### Phase 6-11: API, Mobile, Experiments
**Status**: Fully planned (see [08-IMPLEMENTATION-ROADMAP.md](./08-IMPLEMENTATION-ROADMAP.md))

---

## 🚀 Quick Start Guide

### 1. Environment Setup

```bash
# Clone repository
git clone <repo_url>
cd smart-delivery-routing

# Start Docker services
docker-compose up -d

# Backend setup
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt

# Database migrations
alembic upgrade head

# Seed data (30 days)
python scripts/seed_database.py --days=30 --zones=10 --couriers=50
```

### 2. Train ML Model

```bash
python scripts/train_model.py \
    --start-date=2026-01-01 \
    --end-date=2026-01-30 \
    --model-type=lightgbm \
    --test-size=0.2
```

### 3. Start Backend API

```bash
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

Access Swagger docs: http://localhost:8000/docs

### 4. Run Simulation

```bash
python scripts/run_simulation.py \
    --date=2026-01-20 \
    --baseline-couriers=50 \
    --optimized-couriers=50 \
    --replications=10
```

### 5. Mobile App

```bash
cd mobile
flutter pub get
flutter run
```

---

## 📊 Key Metrics & Targets

### ML Performance
- **MAE**: < 3 orders (minimum: < 5)
- **MAPE**: < 20%
- **Training time**: < 2 minutes
- **Inference time**: < 100ms

### Routing Performance
- **OR-Tools improvement**: ≥15% vs greedy
- **Computation time**: < 5s for 50 orders
- **Solution quality**: Within 5% of optimal (small instances)

### System Performance (Simulation)
- **Avg delivery time**: < 30 min (baseline: 35-40 min)
- **P95 delivery time**: < 50 min (baseline: 60-70 min)
- **Late deliveries**: < 10% (baseline: 15-20%)
- **Courier utilization**: 70-80%

### Statistical Significance
- **Alpha level**: 0.05
- **Effect size**: Cohen's d > 0.8 (large)
- **Replications**: 10 per condition

---

## 🎓 Dissertation Outline

### Chapter 1: Introduction
- Problem statement and motivation
- Research questions
- Contributions
- Dissertation structure

### Chapter 2: Literature Review
- Demand forecasting in logistics
- Vehicle routing problem
- Machine learning for time-series
- Existing delivery optimization systems

### Chapter 3: System Design
- Architecture overview
- Component design
- Data model
- Technology choices

### Chapter 4: Implementation
- Development methodology
- Key modules (ML, routing, mobile)
- Integration challenges

### Chapter 5: Experimental Setup
- Data generation strategy
- Baseline definition
- Evaluation metrics
- Simulation design

### Chapter 6: Results
- ML model performance
- Routing optimization results
- End-to-end system evaluation
- What-if scenario analysis

### Chapter 7: Discussion
- Hypothesis validation
- Interpretation of results
- Limitations
- Threats to validity

### Chapter 8: Conclusion
- Summary of contributions
- Practical implications
- Future work
- Final remarks

**Target Length**: 60-80 pages + appendices

---

## ⚠️ Known Limitations

### Data
- Synthetic data (not real orders)
- Simplified demand patterns
- No customer preferences

### Routing
- Static traffic (no real-time updates)
- Single depot assumption
- No order cancellations
- Soft time windows only

### System
- Simulated courier locations (not GPS tracking)
- No driver rejection behavior
- No multi-modal routing (e.g., bike + bus)

### Scalability
- Current design: 1 city, 50 couriers, 10 zones
- Future: Multi-city requires partitioning

---

## 🔮 Future Enhancements

### Near-Term
- Time window constraints (hard)
- Multi-depot support
- Real-time re-routing on traffic
- Weather impact modeling

### Medium-Term
- LSTM demand forecasting
- Genetic algorithm routing
- Customer rating system
- Driver preference modeling

### Long-Term
- Real-time GPS tracking
- Multi-city deployment
- Carbon footprint optimization
- Integration with payment/CRM systems

---

## 📞 Troubleshooting

### Database Connection Issues
```bash
# Check PostgreSQL is running
docker ps | grep postgres

# Test connection
psql -h localhost -U delivery_user -d delivery_routing_db
```

### OSRM Not Responding
```bash
# Check OSRM container
docker logs <osrm_container_id>

# Test endpoint
curl "http://localhost:5000/route/v1/driving/23.62,46.77;23.63,46.78"
```

### ML Model Training Fails
- Check sufficient data (>1000 samples)
- Verify no NaN values in features
- Reduce model complexity (fewer trees)
- Check dependencies (lightgbm version)

### Mobile App Won't Compile
```bash
# Clean and rebuild
flutter clean
flutter pub get
flutter build apk --debug
```

---

## 🧪 Testing Strategy

### Backend
- **Unit tests**: Domain logic, feature engineering
- **Integration tests**: Repositories, API endpoints
- **E2E tests**: Full flows (order → route → delivery)

### Mobile
- **Unit tests**: Providers, models
- **Widget tests**: UI components
- **Integration tests**: Login flow, map interactions

### Performance
- **Load testing**: 1000 concurrent API requests (Locust)
- **Database**: Query optimization (EXPLAIN ANALYZE)

**Coverage Target**: 80% overall

---

## 📦 Deliverables Checklist

### Code
- [ ] Backend API (FastAPI)
- [ ] ML training scripts
- [ ] Mobile app (Flutter)
- [ ] Docker configuration
- [ ] Tests (>80% coverage)

### Documentation
- [ ] System architecture
- [ ] API documentation
- [ ] Setup instructions
- [ ] User manual (mobile app)

### Research
- [ ] Experimental results (CSV/JSON)
- [ ] Visualizations (plots, charts)
- [ ] Statistical analysis (p-values, effect sizes)
- [ ] Simulation logs

### Dissertation
- [ ] All chapters written
- [ ] Figures and tables
- [ ] Bibliography
- [ ] Appendices (code samples)

### Demo
- [ ] Demo video (5-10 minutes)
- [ ] Presentation slides
- [ ] Live demo script

---

## 💡 Key Design Decisions & Rationale

### Why PostgreSQL + PostGIS?
- Mature, ACID-compliant
- Native geospatial support (zones, distances)
- Good integration with Python ecosystem

### Why LightGBM over XGBoost?
- Faster training and inference
- Lower memory footprint
- Better handling of categorical features
- Similar accuracy in benchmarks

### Why OR-Tools over Custom Heuristic?
- Production-proven VRP solver
- Handles constraints (capacity, time windows)
- Good balance of speed and quality
- Free and well-documented

### Why Flutter over React Native?
- Better performance (compiled to native)
- Rich widget library
- Excellent map SDKs (Mapbox)
- Single codebase for iOS/Android

### Why Hexagonal Architecture?
- Testability (mock repositories, services)
- Flexibility (swap ML models, routing engines)
- Clear separation of concerns
- Scalability (easy to add new features)

---

## 🔗 External Resources

### Documentation
- [FastAPI Docs](https://fastapi.tiangolo.com/)
- [LightGBM Docs](https://lightgbm.readthedocs.io/)
- [OR-Tools Docs](https://developers.google.com/optimization)
- [Flutter Docs](https://flutter.dev/docs)
- [OSRM API](http://project-osrm.org/docs/v5.24.0/api/)

### Datasets (if needed)
- [OpenStreetMap](https://www.openstreetmap.org/)
- [Geofabrik OSM Extracts](https://download.geofabrik.de/)

### Academic References
- Vehicle Routing Problem: Toth & Vigo (2014)
- Time-Series Forecasting: Hyndman & Athanasopoulos (online book)
- Delivery Optimization: Industry reports (McKinsey, Deloitte)

---

## 📝 Notes for Future Sessions

### If Chat Session Resets
1. Read this file first (00-MASTER-CONTEXT.md)
2. Check current phase in [08-IMPLEMENTATION-ROADMAP.md](./08-IMPLEMENTATION-ROADMAP.md)
3. Review relevant technical doc (e.g., ML pipeline, API spec)
4. Ask: "What phase are we on? What needs to be implemented next?"

### Priority Order (if time-constrained)
1. **Must-have**: Backend (ML + routing) + basic simulation
2. **Should-have**: Mobile admin dashboard
3. **Nice-to-have**: Driver app, what-if UI
4. **Optional**: Advanced ML (LSTM), genetic algorithm

### When Stuck
- Refer to specific doc (e.g., "Check 04-ML-PIPELINE.md section 5")
- Simplify scope (fewer zones, shorter simulation)
- Use baseline approaches first, optimize later
- Ask for help with specific technical issue

---

## 🎉 Success Criteria Recap

### Minimum Viable (Pass)
- ✅ System implemented and functional
- ✅ ML model trains (MAE < 5)
- ✅ Route optimization works
- ✅ Basic mobile app
- ✅ Dissertation complete

### Target (Good Grade)
- ✅ All above
- ✅ ML model MAE < 3
- ✅ Delivery time reduction > 15%
- ✅ Statistical significance shown
- ✅ Multiple scenarios evaluated

### Excellent (Top Grade)
- ✅ All above
- ✅ Delivery time reduction > 20%
- ✅ Multiple ML models compared
- ✅ Comprehensive sensitivity analysis
- ✅ Production-quality code
- ✅ Publishable results

---

**This master context document serves as your single source of truth. Bookmark it, refer to it often, and update it as the project evolves.**

**Good luck with your dissertation! 🚀**
