# API Specification

## Overview

RESTful API for the Smart Delivery Routing System using FastAPI.

**Base URL**: `http://localhost:8000/api/v1`

**Authentication**: JWT Bearer tokens

**Content-Type**: `application/json`

---

## 1. API Conventions

### 1.1 Request Format

All POST/PUT requests use JSON:

```json
{
  "field": "value"
}
```

### 1.2 Response Format

```json
{
  "success": true,
  "data": { ... },
  "meta": {
    "timestamp": "2026-01-19T10:30:00Z",
    "request_id": "abc123-def456"
  },
  "pagination": {  // Optional, for list endpoints
    "page": 1,
    "limit": 50,
    "total": 237,
    "total_pages": 5
  }
}
```

### 1.3 Error Response

```json
{
  "success": false,
  "error": {
    "code": "RESOURCE_NOT_FOUND",
    "message": "Zone with ID 999 not found",
    "details": {
      "zone_id": 999
    }
  },
  "meta": {
    "timestamp": "2026-01-19T10:30:00Z",
    "request_id": "abc123-def456"
  }
}
```

### 1.4 HTTP Status Codes

| Code | Meaning | Usage |
|------|---------|-------|
| 200 | OK | Successful GET, PUT, DELETE |
| 201 | Created | Successful POST |
| 400 | Bad Request | Invalid input |
| 401 | Unauthorized | Missing/invalid token |
| 403 | Forbidden | Insufficient permissions |
| 404 | Not Found | Resource doesn't exist |
| 422 | Unprocessable Entity | Validation error |
| 500 | Internal Server Error | Server-side error |

---

## 2. Authentication

### 2.1 Login

```http
POST /api/v1/auth/login
```

**Request**:
```json
{
  "username": "admin",
  "password": "secure_password"
}
```

**Response**:
```json
{
  "success": true,
  "data": {
    "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "token_type": "bearer",
    "expires_in": 3600,
    "user": {
      "id": 1,
      "username": "admin",
      "role": "admin"
    }
  }
}
```

### 2.2 Token Usage

Include token in Authorization header:

```http
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

---

## 3. Zones API

### 3.1 List Zones

```http
GET /api/v1/zones
```

**Query Parameters**:
- `page` (int, default: 1)
- `limit` (int, default: 50)

**Response**:
```json
{
  "success": true,
  "data": [
    {
      "id": 1,
      "name": "City Center",
      "population_density": 5000.0,
      "commercial_density": 1000.0,
      "area_km2": 2.5,
      "geometry": {
        "type": "Polygon",
        "coordinates": [[[23.60, 46.75], ...]]
      }
    }
  ],
  "pagination": { ... }
}
```

### 3.2 Get Zone Details

```http
GET /api/v1/zones/{zone_id}
```

**Response**:
```json
{
  "success": true,
  "data": {
    "id": 1,
    "name": "City Center",
    "population_density": 5000.0,
    "commercial_density": 1000.0,
    "area_km2": 2.5,
    "geometry": { ... },
    "current_couriers": 5,
    "pending_orders": 12
  }
}
```

### 3.3 Get Zone Demand Heatmap

```http
GET /api/v1/zones/{zone_id}/heatmap
```

**Query Parameters**:
- `start_time` (ISO 8601)
- `end_time` (ISO 8601)
- `interval` (string: "hour", "day")

**Response**:
```json
{
  "success": true,
  "data": {
    "zone_id": 1,
    "time_series": [
      {
        "timestamp": "2026-01-19T10:00:00Z",
        "predicted_orders": 15.3,
        "actual_orders": 14,
        "confidence_interval": [12.0, 18.0]
      }
    ]
  }
}
```

---

## 4. Couriers API

### 4.1 List Couriers

```http
GET /api/v1/couriers
```

**Query Parameters**:
- `status` (string: "available", "busy", "offline")
- `zone_id` (int)
- `vehicle_type` (string)

**Response**:
```json
{
  "success": true,
  "data": [
    {
      "id": 1,
      "name": "Courier_1",
      "phone": "+40741234567",
      "vehicle_type": "scooter",
      "max_capacity": 10,
      "status": "available",
      "current_location": {
        "lat": 46.7712,
        "lon": 23.6236
      },
      "current_zone_id": 1,
      "current_orders": 0
    }
  ]
}
```

### 4.2 Get Courier Details

```http
GET /api/v1/couriers/{courier_id}
```

**Response**:
```json
{
  "success": true,
  "data": {
    "id": 1,
    "name": "Courier_1",
    "phone": "+40741234567",
    "vehicle_type": "scooter",
    "max_capacity": 10,
    "status": "busy",
    "current_location": { ... },
    "current_zone_id": 1,
    "active_route": {
      "route_id": 42,
      "remaining_stops": 3,
      "estimated_completion": "2026-01-19T12:30:00Z"
    },
    "stats": {
      "total_deliveries_today": 15,
      "avg_delivery_time_minutes": 22.5
    }
  }
}
```

### 4.3 Update Courier Status

```http
PUT /api/v1/couriers/{courier_id}/status
```

**Request**:
```json
{
  "status": "available",
  "location": {
    "lat": 46.7712,
    "lon": 23.6236
  }
}
```

### 4.4 Allocate Couriers

```http
POST /api/v1/couriers/allocate
```

**Request**:
```json
{
  "time_window": {
    "start": "2026-01-19T11:00:00Z",
    "end": "2026-01-19T12:00:00Z"
  },
  "method": "demand_based"
}
```

**Response**:
```json
{
  "success": true,
  "data": {
    "allocations": [
      {
        "courier_id": 1,
        "zone_id": 1,
        "predicted_demand": 18.5,
        "travel_time_minutes": 5.2
      }
    ],
    "unallocated_couriers": [5, 6],
    "metrics": {
      "total_couriers": 10,
      "allocated": 8,
      "coverage": 0.8
    }
  }
}
```

---

## 5. Orders API

### 5.1 List Orders

```http
GET /api/v1/orders
```

**Query Parameters**:
- `status` (string)
- `zone_id` (int)
- `start_date` (ISO 8601)
- `end_date` (ISO 8601)
- `assigned_courier_id` (int)

**Response**:
```json
{
  "success": true,
  "data": [
    {
      "id": 1001,
      "customer_id": 5432,
      "pickup_location": { "lat": 46.77, "lon": 23.62 },
      "delivery_location": { "lat": 46.78, "lon": 23.63 },
      "zone_id": 1,
      "created_at": "2026-01-19T10:15:00Z",
      "status": "pending",
      "assigned_courier_id": null,
      "priority": 0
    }
  ],
  "pagination": { ... }
}
```

### 5.2 Create Order

```http
POST /api/v1/orders
```

**Request**:
```json
{
  "customer_id": 5432,
  "pickup_location": {
    "lat": 46.77,
    "lon": 23.62
  },
  "delivery_location": {
    "lat": 46.78,
    "lon": 23.63
  },
  "priority": 0
}
```

**Response**: `201 Created`

### 5.3 Get Order Details

```http
GET /api/v1/orders/{order_id}
```

**Response**:
```json
{
  "success": true,
  "data": {
    "id": 1001,
    "customer_id": 5432,
    "pickup_location": { ... },
    "delivery_location": { ... },
    "zone_id": 1,
    "created_at": "2026-01-19T10:15:00Z",
    "scheduled_delivery_time": null,
    "actual_delivery_time": null,
    "status": "assigned",
    "assigned_courier": {
      "id": 3,
      "name": "Courier_3"
    },
    "route_info": {
      "route_id": 42,
      "stop_sequence": 2,
      "estimated_arrival": "2026-01-19T11:30:00Z"
    }
  }
}
```

---

## 6. Routes API

### 6.1 Optimize Routes

```http
POST /api/v1/routes/optimize
```

**Request**:
```json
{
  "order_ids": [1001, 1002, 1003],
  "courier_id": 3,
  "method": "ortools",
  "constraints": {
    "max_route_duration_minutes": 120,
    "time_windows": false
  }
}
```

**Response**:
```json
{
  "success": true,
  "data": {
    "route_id": 42,
    "courier_id": 3,
    "stops": [
      {
        "stop_sequence": 1,
        "order_id": 1002,
        "location": { "lat": 46.77, "lon": 23.62 },
        "estimated_arrival": "2026-01-19T11:15:00Z"
      },
      {
        "stop_sequence": 2,
        "order_id": 1001,
        "location": { "lat": 46.78, "lon": 23.63 },
        "estimated_arrival": "2026-01-19T11:30:00Z"
      }
    ],
    "total_distance_km": 8.5,
    "estimated_duration_minutes": 35,
    "route_geometry": {
      "type": "LineString",
      "coordinates": [...]
    },
    "optimization_method": "ortools"
  }
}
```

### 6.2 Get Route Details

```http
GET /api/v1/routes/{route_id}
```

**Response**: Full route details with stops

### 6.3 Update Route Stop

```http
PUT /api/v1/routes/{route_id}/stops/{stop_id}
```

**Request**:
```json
{
  "actual_arrival": "2026-01-19T11:32:00Z",
  "status": "completed"
}
```

### 6.4 Compare Routes

```http
POST /api/v1/routes/compare
```

**Request**:
```json
{
  "order_ids": [1001, 1002, 1003],
  "courier_id": 3,
  "methods": ["greedy", "ortools"]
}
```

**Response**:
```json
{
  "success": true,
  "data": {
    "baseline": {
      "method": "greedy",
      "total_distance_km": 12.3,
      "estimated_duration_minutes": 45
    },
    "optimized": {
      "method": "ortools",
      "total_distance_km": 8.5,
      "estimated_duration_minutes": 35
    },
    "improvement": {
      "distance_reduction_percent": 30.9,
      "time_reduction_percent": 22.2
    }
  }
}
```

---

## 7. Machine Learning API

### 7.1 Predict Demand

```http
POST /api/v1/ml/predict
```

**Request**:
```json
{
  "zone_id": 1,
  "target_time": "2026-01-19T12:00:00Z",
  "model_version": "lightgbm_v1.2"
}
```

**Response**:
```json
{
  "success": true,
  "data": {
    "zone_id": 1,
    "target_time": "2026-01-19T12:00:00Z",
    "predicted_orders": 18.5,
    "confidence_interval": [15.2, 21.8],
    "model_version": "lightgbm_v1.2",
    "features": {
      "hour_of_day": 12,
      "day_of_week": 0,
      "is_weekend": false,
      "orders_last_hour": 16,
      "rolling_avg_3h": 17.2
    }
  }
}
```

### 7.2 Batch Predict

```http
POST /api/v1/ml/predict/batch
```

**Request**:
```json
{
  "zone_ids": [1, 2, 3],
  "start_time": "2026-01-19T12:00:00Z",
  "end_time": "2026-01-19T18:00:00Z",
  "interval": "hour"
}
```

**Response**: Array of predictions for each zone × time combination

### 7.3 Train Model

```http
POST /api/v1/ml/train
```

**Request**:
```json
{
  "model_type": "lightgbm",
  "training_config": {
    "start_date": "2025-12-01",
    "end_date": "2025-12-31",
    "test_size": 0.2,
    "hyperparameters": {
      "num_leaves": 31,
      "learning_rate": 0.1
    }
  }
}
```

**Response**:
```json
{
  "success": true,
  "data": {
    "model_id": 5,
    "model_version": "lightgbm_v1.3",
    "training_metrics": {
      "mae": 2.3,
      "rmse": 3.1,
      "mape": 12.5
    },
    "training_time_seconds": 45.2,
    "is_active": false
  }
}
```

### 7.4 Evaluate Model

```http
GET /api/v1/ml/models/{model_id}/evaluate
```

**Query Parameters**:
- `start_date` (ISO 8601)
- `end_date` (ISO 8601)

**Response**:
```json
{
  "success": true,
  "data": {
    "model_id": 5,
    "evaluation_period": { ... },
    "metrics": {
      "mae": 2.5,
      "rmse": 3.3,
      "mape": 13.1,
      "coverage_80": 0.85
    },
    "predictions_count": 1440,
    "error_distribution": {
      "p25": 1.2,
      "p50": 2.1,
      "p75": 3.5,
      "p95": 6.8
    }
  }
}
```

### 7.5 List Models

```http
GET /api/v1/ml/models
```

**Response**: List of trained models with metadata

---

## 8. Simulation API

### 8.1 Run Simulation

```http
POST /api/v1/simulations/run
```

**Request**:
```json
{
  "name": "Test: Add 10 couriers",
  "scenario": {
    "start_date": "2026-01-15",
    "end_date": "2026-01-16",
    "baseline": {
      "num_couriers": 50,
      "routing_method": "greedy",
      "use_demand_prediction": false
    },
    "optimized": {
      "num_couriers": 60,
      "routing_method": "ortools",
      "use_demand_prediction": true
    }
  }
}
```

**Response**:
```json
{
  "success": true,
  "data": {
    "simulation_id": 12,
    "status": "running",
    "estimated_completion": "2026-01-19T10:45:00Z",
    "progress_url": "/api/v1/simulations/12/status"
  }
}
```

### 8.2 Get Simulation Status

```http
GET /api/v1/simulations/{simulation_id}/status
```

**Response**:
```json
{
  "success": true,
  "data": {
    "simulation_id": 12,
    "status": "completed",
    "progress": 100,
    "started_at": "2026-01-19T10:30:00Z",
    "completed_at": "2026-01-19T10:44:00Z"
  }
}
```

### 8.3 Get Simulation Results

```http
GET /api/v1/simulations/{simulation_id}/results
```

**Response**:
```json
{
  "success": true,
  "data": {
    "simulation_id": 12,
    "name": "Test: Add 10 couriers",
    "scenario_config": { ... },
    "baseline_metrics": {
      "avg_delivery_time_minutes": 35.2,
      "p95_delivery_time_minutes": 58.1,
      "late_deliveries_percent": 12.3,
      "courier_utilization": 0.78,
      "total_distance_km": 1250.5
    },
    "optimized_metrics": {
      "avg_delivery_time_minutes": 28.1,
      "p95_delivery_time_minutes": 45.2,
      "late_deliveries_percent": 5.2,
      "courier_utilization": 0.71,
      "total_distance_km": 1180.3
    },
    "improvements": {
      "avg_delivery_time_reduction_percent": 20.2,
      "late_deliveries_reduction_percent": 57.7,
      "distance_reduction_percent": 5.6
    }
  }
}
```

---

## 9. WebSocket API

### 9.1 Real-Time Updates

```
ws://localhost:8000/api/v1/ws/{client_id}
```

**Authentication**: Send JWT token in first message

**Message Types**:

**Subscribe**:
```json
{
  "type": "subscribe",
  "channels": ["orders", "couriers", "routes"]
}
```

**Order Created**:
```json
{
  "type": "order.created",
  "data": { ... }
}
```

**Courier Status Updated**:
```json
{
  "type": "courier.status_updated",
  "data": {
    "courier_id": 3,
    "status": "busy",
    "location": { ... }
  }
}
```

**Route Progress**:
```json
{
  "type": "route.stop_completed",
  "data": {
    "route_id": 42,
    "stop_sequence": 2,
    "remaining_stops": 1
  }
}
```

---

## 10. FastAPI Implementation Example

```python
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from typing import List, Optional

app = FastAPI(
    title="Smart Delivery Routing API",
    version="1.0.0",
    description="ML-powered delivery optimization system"
)

security = HTTPBearer()

# Pydantic models
class CreateOrderRequest(BaseModel):
    customer_id: int
    pickup_location: dict
    delivery_location: dict
    priority: int = 0

class OrderResponse(BaseModel):
    id: int
    customer_id: int
    status: str
    created_at: str

# Dependency injection
async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    # Verify JWT token
    pass

# Endpoints
@app.post("/api/v1/orders", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
async def create_order(
    request: CreateOrderRequest,
    user = Depends(get_current_user)
):
    # Implementation
    pass

@app.get("/api/v1/zones/{zone_id}")
async def get_zone(zone_id: int, user = Depends(get_current_user)):
    # Implementation
    pass
```

---

*This API specification provides a complete interface for the mobile app and external integrations.*
