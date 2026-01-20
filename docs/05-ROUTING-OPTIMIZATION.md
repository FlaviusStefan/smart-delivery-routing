# Routing & Optimization Design

## Overview

This document details the route optimization component, formulating and solving the Vehicle Routing Problem (VRP) with capacity constraints.

**Goal**: Minimize total delivery time while respecting courier capacity constraints.

---

## 1. Problem Formulation

### 1.1 Capacitated Vehicle Routing Problem (CVRP)

**Given**:
- Set of delivery locations $D = \{d_1, d_2, ..., d_n\}$
- Set of couriers $C = \{c_1, c_2, ..., c_m\}$
- Capacity constraint $Q_i$ for each courier $c_i$
- Distance/time matrix $T_{ij}$ between locations

**Objective**:

$$
\min \sum_{i \in C} \sum_{j,k \in D} T_{jk} \cdot x_{ijk}
$$

**Subject to**:

$$
\begin{align}
&\sum_{j \in D} x_{ijk} = 1 && \forall k \in D && \text{(each delivery assigned once)} \\
&\sum_{k \in D} d_k \cdot x_{ijk} \leq Q_i && \forall i \in C && \text{(capacity)} \\
&x_{ijk} \in \{0, 1\} && && \text{(binary decision)}
\end{align}
$$

### 1.2 Simplified Version (Single Courier Multi-Stop)

For initial implementation, solve per-courier:

**Traveling Salesman Problem (TSP)**:

Given courier $c$ with assigned orders $D_c = \{d_1, ..., d_n\}$, find optimal visit sequence minimizing total distance.

**Complexity**: NP-hard, but solvable for practical sizes (< 100 stops)

---

## 2. Routing Engine Integration

### 2.1 OSRM (Open Source Routing Machine)

**Why OSRM**:
- Open-source, self-hosted
- Fast routing (< 100ms for typical queries)
- Based on real road networks (OpenStreetMap)
- Docker-ready

**Setup**:

```bash
# Download OSM data for Romania
wget http://download.geofabrik.de/europe/romania-latest.osm.pbf

# Extract and prepare routing graph
docker run -t -v $(pwd):/data osrm/osrm-backend osrm-extract -p /opt/car.lua /data/romania-latest.osm.pbf
docker run -t -v $(pwd):/data osrm/osrm-backend osrm-partition /data/romania-latest.osrm
docker run -t -v $(pwd):/data osrm/osrm-backend osrm-customize /data/romania-latest.osrm

# Run OSRM server
docker run -t -i -p 5000:5000 -v $(pwd):/data osrm/osrm-backend osrm-routed --algorithm mld /data/romania-latest.osrm
```

**API Usage**:

```python
import requests

def get_distance_matrix(locations: List[Tuple[float, float]]) -> np.ndarray:
    """
    Get distance/time matrix between all locations.
    
    Args:
        locations: List of (lat, lon) tuples
    
    Returns:
        Matrix where M[i,j] = travel time from i to j (seconds)
    """
    coords = ";".join([f"{lon},{lat}" for lat, lon in locations])
    
    response = requests.get(
        f"http://localhost:5000/table/v1/driving/{coords}",
        params={"annotations": "duration,distance"}
    )
    
    data = response.json()
    duration_matrix = np.array(data['durations'])
    
    return duration_matrix
```

### 2.2 Route Geometry

```python
def get_route_geometry(locations: List[Tuple[float, float]]) -> dict:
    """
    Get full route geometry (polyline) for visualization.
    
    Returns:
        {
            'geometry': LineString,
            'distance': float (meters),
            'duration': float (seconds)
        }
    """
    coords = ";".join([f"{lon},{lat}" for lat, lon in locations])
    
    response = requests.get(
        f"http://localhost:5000/route/v1/driving/{coords}",
        params={"overview": "full", "geometries": "geojson"}
    )
    
    data = response.json()
    route = data['routes'][0]
    
    return {
        'geometry': shape(route['geometry']),
        'distance': route['distance'],
        'duration': route['duration']
    }
```

---

## 3. Optimization Algorithms

### 3.1 Baseline: Greedy Nearest Neighbor

**Algorithm**:
1. Start at courier's current location
2. Find nearest unvisited delivery
3. Move to that delivery, mark as visited
4. Repeat until all deliveries visited

**Time Complexity**: $O(n^2)$

**Implementation**:

```python
# backend/routing_service/domain/solvers/greedy_optimizer.py

from typing import List, Tuple
import numpy as np

class GreedyNearestNeighborOptimizer:
    """Baseline greedy routing algorithm."""
    
    def optimize(
        self,
        courier_location: Tuple[float, float],
        delivery_locations: List[Tuple[float, float]],
        distance_matrix: np.ndarray
    ) -> List[int]:
        """
        Find route using nearest neighbor heuristic.
        
        Args:
            courier_location: Starting position
            delivery_locations: List of delivery points
            distance_matrix: Pairwise distances (n+1 x n+1, includes courier)
        
        Returns:
            List of indices representing visit order
        """
        n = len(delivery_locations)
        visited = set()
        route = []
        current_idx = 0  # Courier position is index 0
        
        while len(visited) < n:
            # Find nearest unvisited location
            min_dist = float('inf')
            nearest_idx = None
            
            for i in range(1, n + 1):  # Deliveries are indices 1 to n
                if i not in visited:
                    dist = distance_matrix[current_idx, i]
                    if dist < min_dist:
                        min_dist = dist
                        nearest_idx = i
            
            visited.add(nearest_idx)
            route.append(nearest_idx - 1)  # Convert back to 0-indexed
            current_idx = nearest_idx
        
        return route
```

**Pros**: Fast, simple  
**Cons**: Suboptimal (typically 25-30% worse than optimal)

---

### 3.2 Google OR-Tools (Production Solver)

**Why OR-Tools**:
- Production-grade VRP solver
- Handles capacity, time windows, multiple vehicles
- Good balance of speed and quality
- Free, well-documented

**Installation**:

```bash
pip install ortools
```

**Implementation**:

```python
# backend/routing_service/domain/solvers/ortools_optimizer.py

from ortools.constraint_solver import routing_enums_pb2
from ortools.constraint_solver import pywrapcp
from typing import List, Tuple
import numpy as np

class ORToolsOptimizer:
    """Optimize routes using Google OR-Tools."""
    
    def __init__(self, time_limit_seconds: int = 30):
        self.time_limit_seconds = time_limit_seconds
    
    def optimize(
        self,
        courier_location: Tuple[float, float],
        delivery_locations: List[Tuple[float, float]],
        distance_matrix: np.ndarray,
        courier_capacity: int = 10
    ) -> dict:
        """
        Solve VRP using OR-Tools.
        
        Returns:
            {
                'route': List[int],  # Visit sequence
                'total_distance': float,
                'total_time': float
            }
        """
        # Create routing index manager
        num_locations = len(delivery_locations) + 1  # +1 for courier
        num_vehicles = 1
        depot_index = 0  # Courier starts at index 0
        
        manager = pywrapcp.RoutingIndexManager(
            num_locations,
            num_vehicles,
            depot_index
        )
        
        # Create routing model
        routing = pywrapcp.RoutingModel(manager)
        
        # Define cost callback (distance/time between locations)
        def distance_callback(from_index, to_index):
            from_node = manager.IndexToNode(from_index)
            to_node = manager.IndexToNode(to_index)
            return int(distance_matrix[from_node, to_node])
        
        transit_callback_index = routing.RegisterTransitCallback(distance_callback)
        routing.SetArcCostEvaluatorOfAllVehicles(transit_callback_index)
        
        # Add capacity constraint (if needed)
        def demand_callback(from_index):
            # Each delivery has demand of 1
            node = manager.IndexToNode(from_index)
            return 1 if node > 0 else 0  # Depot has 0 demand
        
        demand_callback_index = routing.RegisterUnaryTransitCallback(demand_callback)
        routing.AddDimensionWithVehicleCapacity(
            demand_callback_index,
            0,  # null capacity slack
            [courier_capacity],  # vehicle maximum capacities
            True,  # start cumul to zero
            'Capacity'
        )
        
        # Set search parameters
        search_parameters = pywrapcp.DefaultRoutingSearchParameters()
        search_parameters.first_solution_strategy = (
            routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC
        )
        search_parameters.local_search_metaheuristic = (
            routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH
        )
        search_parameters.time_limit.seconds = self.time_limit_seconds
        
        # Solve
        solution = routing.SolveWithParameters(search_parameters)
        
        if solution:
            return self._extract_solution(manager, routing, solution, distance_matrix)
        else:
            raise Exception("No solution found")
    
    def _extract_solution(self, manager, routing, solution, distance_matrix) -> dict:
        """Extract route from OR-Tools solution."""
        route = []
        index = routing.Start(0)
        total_distance = 0
        
        while not routing.IsEnd(index):
            node = manager.IndexToNode(index)
            route.append(node)
            previous_index = index
            index = solution.Value(routing.NextVar(index))
            total_distance += distance_matrix[
                manager.IndexToNode(previous_index),
                manager.IndexToNode(index)
            ]
        
        # Remove depot (first element)
        route = [r - 1 for r in route[1:]]  # Convert to 0-indexed
        
        return {
            'route': route,
            'total_distance': total_distance,
            'total_time': total_distance  # Assuming distance_matrix contains time
        }
```

**Pros**: Near-optimal solutions, handles constraints  
**Cons**: Slower than greedy (but still < 5s for 50 stops)

---

### 3.3 Optional: Genetic Algorithm

For research comparison:

```python
class GeneticAlgorithmOptimizer:
    """GA-based TSP solver."""
    
    def __init__(
        self,
        population_size: int = 100,
        generations: int = 500,
        mutation_rate: float = 0.01
    ):
        self.population_size = population_size
        self.generations = generations
        self.mutation_rate = mutation_rate
    
    def optimize(self, distance_matrix: np.ndarray) -> List[int]:
        """Solve TSP using genetic algorithm."""
        n = distance_matrix.shape[0] - 1  # Exclude depot
        
        # Initialize population
        population = [self._random_route(n) for _ in range(self.population_size)]
        
        for generation in range(self.generations):
            # Evaluate fitness
            fitness = [self._fitness(route, distance_matrix) for route in population]
            
            # Select parents
            parents = self._select_parents(population, fitness)
            
            # Crossover
            offspring = self._crossover(parents)
            
            # Mutate
            offspring = [self._mutate(route) for route in offspring]
            
            # Replace population
            population = offspring
        
        # Return best route
        fitness = [self._fitness(route, distance_matrix) for route in population]
        best_idx = np.argmax(fitness)
        return population[best_idx]
    
    def _fitness(self, route: List[int], distance_matrix: np.ndarray) -> float:
        """Calculate route fitness (inverse of total distance)."""
        total_dist = 0
        prev = 0  # Start at depot
        for node in route:
            total_dist += distance_matrix[prev, node + 1]
            prev = node + 1
        return 1.0 / (total_dist + 1)
    
    # ... (implement selection, crossover, mutation)
```

---

## 4. Route Service Architecture

### 4.1 Domain Layer

```python
# backend/routing_service/domain/models/route.py

from dataclasses import dataclass
from typing import List, Optional
from enum import Enum

class OptimizationMethod(str, Enum):
    GREEDY = "greedy"
    ORTOOLS = "ortools"
    GENETIC = "genetic"

@dataclass
class RouteOptimizationRequest:
    courier_id: int
    order_ids: List[int]
    method: OptimizationMethod
    max_duration_minutes: Optional[int] = None

@dataclass
class RouteOptimizationResult:
    route_id: int
    courier_id: int
    stops: List['RouteStop']
    total_distance_km: float
    estimated_duration_minutes: float
    optimization_method: OptimizationMethod
    route_geometry: Optional[dict]  # GeoJSON LineString

@dataclass
class RouteStop:
    stop_sequence: int
    order_id: int
    location: Tuple[float, float]
    estimated_arrival: datetime
```

### 4.2 Application Layer (Use Case)

```python
# backend/routing_service/application/optimize_routes_usecase.py

class OptimizeRoutesUseCase:
    """Use case for route optimization."""
    
    def __init__(
        self,
        order_repository: OrderRepository,
        courier_repository: CourierRepository,
        route_repository: RouteRepository,
        routing_engine: RoutingEngine,
        optimizer_factory: OptimizerFactory
    ):
        self.order_repo = order_repository
        self.courier_repo = courier_repository
        self.route_repo = route_repository
        self.routing_engine = routing_engine
        self.optimizer_factory = optimizer_factory
    
    async def execute(
        self,
        request: RouteOptimizationRequest
    ) -> RouteOptimizationResult:
        """Optimize delivery route for courier."""
        
        # 1. Fetch data
        courier = await self.courier_repo.get_by_id(request.courier_id)
        orders = await self.order_repo.get_by_ids(request.order_ids)
        
        # 2. Prepare locations
        courier_location = courier.current_location
        delivery_locations = [order.delivery_location for order in orders]
        
        all_locations = [courier_location] + delivery_locations
        
        # 3. Get distance/time matrix from routing engine
        distance_matrix = await self.routing_engine.get_distance_matrix(all_locations)
        
        # 4. Optimize
        optimizer = self.optimizer_factory.create(request.method)
        
        if request.method == OptimizationMethod.ORTOOLS:
            solution = optimizer.optimize(
                courier_location,
                delivery_locations,
                distance_matrix,
                courier_capacity=courier.max_capacity
            )
        else:
            route_indices = optimizer.optimize(
                courier_location,
                delivery_locations,
                distance_matrix
            )
            solution = {'route': route_indices}
        
        # 5. Build route stops
        stops = []
        cumulative_time = 0
        
        for seq, order_idx in enumerate(solution['route'], start=1):
            order = orders[order_idx]
            
            # Estimate arrival time
            if seq == 1:
                travel_time = distance_matrix[0, order_idx + 1]
            else:
                prev_idx = solution['route'][seq - 2]
                travel_time = distance_matrix[prev_idx + 1, order_idx + 1]
            
            cumulative_time += travel_time
            estimated_arrival = datetime.now() + timedelta(seconds=cumulative_time)
            
            stops.append(RouteStop(
                stop_sequence=seq,
                order_id=order.id,
                location=order.delivery_location,
                estimated_arrival=estimated_arrival
            ))
        
        # 6. Get route geometry for visualization
        ordered_locations = [courier_location] + [orders[i].delivery_location for i in solution['route']]
        route_geom = await self.routing_engine.get_route_geometry(ordered_locations)
        
        # 7. Save route to database
        route = await self.route_repo.create(
            courier_id=courier.id,
            stops=stops,
            total_distance=route_geom['distance'],
            estimated_duration=route_geom['duration'],
            optimization_method=request.method,
            route_geometry=route_geom['geometry']
        )
        
        # 8. Update orders
        for stop in stops:
            await self.order_repo.assign_to_route(stop.order_id, route.id, stop.stop_sequence)
        
        return RouteOptimizationResult(
            route_id=route.id,
            courier_id=courier.id,
            stops=stops,
            total_distance_km=route_geom['distance'] / 1000,
            estimated_duration_minutes=route_geom['duration'] / 60,
            optimization_method=request.method,
            route_geometry=route_geom['geometry']
        )
```

---

## 5. Batch Route Optimization

For multiple couriers:

```python
async def optimize_all_couriers(
    self,
    pending_order_ids: List[int],
    available_courier_ids: List[int]
) -> List[RouteOptimizationResult]:
    """
    Assign and optimize routes for all available couriers.
    
    Strategy:
    1. Cluster orders by zone
    2. Assign zones to couriers (based on location, capacity)
    3. Optimize route for each courier
    """
    results = []
    
    # 1. Get data
    orders = await self.order_repo.get_by_ids(pending_order_ids)
    couriers = await self.courier_repo.get_by_ids(available_courier_ids)
    
    # 2. Cluster orders by zone
    zone_orders = defaultdict(list)
    for order in orders:
        zone_orders[order.zone_id].append(order)
    
    # 3. Assign zones to couriers
    assignments = self._assign_couriers_to_zones(couriers, zone_orders)
    
    # 4. Optimize each assignment
    for courier_id, order_list in assignments.items():
        request = RouteOptimizationRequest(
            courier_id=courier_id,
            order_ids=[o.id for o in order_list],
            method=OptimizationMethod.ORTOOLS
        )
        
        result = await self.execute(request)
        results.append(result)
    
    return results
```

---

## 6. Comparison Framework

### 6.1 Compare Methods

```python
async def compare_optimization_methods(
    self,
    order_ids: List[int],
    courier_id: int,
    methods: List[OptimizationMethod] = [OptimizationMethod.GREEDY, OptimizationMethod.ORTOOLS]
) -> dict:
    """Compare different optimization methods."""
    results = {}
    
    for method in methods:
        request = RouteOptimizationRequest(
            courier_id=courier_id,
            order_ids=order_ids,
            method=method
        )
        
        start_time = time.time()
        result = await self.execute(request)
        computation_time = time.time() - start_time
        
        results[method.value] = {
            'total_distance_km': result.total_distance_km,
            'estimated_duration_minutes': result.estimated_duration_minutes,
            'computation_time_seconds': computation_time,
            'route': result.stops
        }
    
    # Calculate improvements
    baseline = results['greedy']
    optimized = results['ortools']
    
    improvement = {
        'distance_reduction_percent': 100 * (baseline['total_distance_km'] - optimized['total_distance_km']) / baseline['total_distance_km'],
        'time_reduction_percent': 100 * (baseline['estimated_duration_minutes'] - optimized['estimated_duration_minutes']) / baseline['estimated_duration_minutes']
    }
    
    return {
        'baseline': baseline,
        'optimized': optimized,
        'improvement': improvement
    }
```

---

## 7. Real-World Constraints

### 7.1 Time Windows

Add time window constraints to OR-Tools:

```python
# Add time dimension
routing.AddDimension(
    transit_callback_index,
    30,  # allow waiting time (minutes)
    180,  # maximum time per vehicle (minutes)
    False,  # Don't force start cumul to zero
    'Time'
)

time_dimension = routing.GetDimensionOrDie('Time')

# Set time windows for each location
for location_idx, time_window in enumerate(time_windows):
    if location_idx == 0:
        continue  # Skip depot
    
    index = manager.NodeToIndex(location_idx)
    time_dimension.CumulVar(index).SetRange(
        time_window[0],  # earliest
        time_window[1]   # latest
    )
```

### 7.2 Pickup and Delivery

For orders with both pickup and delivery:

```python
# Add pickup and delivery constraints
for order in orders:
    pickup_index = manager.NodeToIndex(order.pickup_node)
    delivery_index = manager.NodeToIndex(order.delivery_node)
    
    routing.AddPickupAndDelivery(pickup_index, delivery_index)
    
    # Pickup must come before delivery
    routing.solver().Add(
        routing.VehicleVar(pickup_index) == routing.VehicleVar(delivery_index)
    )
    routing.solver().Add(
        time_dimension.CumulVar(pickup_index) <= time_dimension.CumulVar(delivery_index)
    )
```

---

## 8. Performance Benchmarks

### 8.1 Expected Performance

| Method | Orders | Time | Quality | Use Case |
|--------|--------|------|---------|----------|
| Greedy | 50 | < 0.1s | 70% | Baseline |
| OR-Tools | 50 | 2-5s | 95% | Production |
| Genetic | 50 | 10-30s | 85% | Research |

### 8.2 Scalability

- **OR-Tools**: Handles up to 200 stops efficiently (< 30s)
- **Greedy**: Scales linearly, fast for any size
- For > 200 stops: Consider clustering first

---

*This routing optimization design provides multiple solver options with clear trade-offs between speed and quality.*
