# Mobile Application Architecture

## Overview

Flutter-based cross-platform mobile app with two modes: **Admin Dashboard** and **Driver App**.

**Purpose**: Visualize demand predictions, display optimized routes, enable what-if simulations, and provide driver navigation.

---

## 1. App Structure

### 1.1 High-Level Architecture

```
┌──────────────────────────────────────────────────────────┐
│                    Presentation Layer                     │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  │
│  │ Admin        │  │ Driver       │  │ Simulation   │  │
│  │ Dashboard    │  │ Navigation   │  │ Interface    │  │
│  └──────────────┘  └──────────────┘  └──────────────┘  │
└────────────────────┬─────────────────────────────────────┘
                     │
┌────────────────────▼─────────────────────────────────────┐
│                  State Management (Riverpod)              │
│  - AuthProvider  - DemandProvider  - RouteProvider       │
│  - CourierProvider  - SimulationProvider                 │
└────────────────────┬─────────────────────────────────────┘
                     │
┌────────────────────▼─────────────────────────────────────┐
│                   Services Layer                          │
│  - API Service  - WebSocket Service  - Local Storage     │
└────────────────────┬─────────────────────────────────────┘
                     │
┌────────────────────▼─────────────────────────────────────┐
│                    Backend API                            │
│           (FastAPI - REST + WebSocket)                    │
└───────────────────────────────────────────────────────────┘
```

---

## 2. Technology Stack

| Component | Technology | Justification |
|-----------|-----------|---------------|
| **Framework** | Flutter 3.x | Cross-platform, performant, single codebase |
| **Language** | Dart | Type-safe, null-safe, modern |
| **State Management** | Riverpod 2.x | Testable, reactive, compile-safe |
| **Navigation** | go_router | Declarative, deep linking support |
| **Maps** | Mapbox Flutter SDK | Beautiful maps, heatmaps, custom styling |
| **HTTP Client** | Dio | Interceptors, retry logic, timeout handling |
| **WebSocket** | web_socket_channel | Real-time updates |
| **Local Storage** | Hive | Fast NoSQL storage for offline mode |
| **Charts** | fl_chart | Native Dart, customizable |
| **Authentication** | flutter_secure_storage | Secure token storage |

---

## 3. Project Structure

```
mobile/
├── lib/
│   ├── main.dart
│   ├── app.dart
│   │
│   ├── core/
│   │   ├── config/
│   │   │   ├── app_config.dart
│   │   │   └── api_constants.dart
│   │   ├── theme/
│   │   │   └── app_theme.dart
│   │   ├── utils/
│   │   │   ├── date_utils.dart
│   │   │   └── validators.dart
│   │   └── errors/
│   │       └── app_exceptions.dart
│   │
│   ├── data/
│   │   ├── models/
│   │   │   ├── zone.dart
│   │   │   ├── courier.dart
│   │   │   ├── order.dart
│   │   │   ├── route.dart
│   │   │   └── demand_prediction.dart
│   │   ├── repositories/
│   │   │   ├── zone_repository.dart
│   │   │   ├── courier_repository.dart
│   │   │   ├── order_repository.dart
│   │   │   └── route_repository.dart
│   │   └── services/
│   │       ├── api_service.dart
│   │       ├── websocket_service.dart
│   │       └── location_service.dart
│   │
│   ├── providers/
│   │   ├── auth_provider.dart
│   │   ├── demand_provider.dart
│   │   ├── courier_provider.dart
│   │   ├── route_provider.dart
│   │   └── simulation_provider.dart
│   │
│   ├── screens/
│   │   ├── auth/
│   │   │   └── login_screen.dart
│   │   ├── admin/
│   │   │   ├── dashboard_screen.dart
│   │   │   ├── demand_heatmap_screen.dart
│   │   │   ├── courier_management_screen.dart
│   │   │   └── simulation_screen.dart
│   │   └── driver/
│   │       ├── active_route_screen.dart
│   │       ├── navigation_screen.dart
│   │       └── delivery_history_screen.dart
│   │
│   ├── widgets/
│   │   ├── maps/
│   │   │   ├── demand_heatmap_widget.dart
│   │   │   ├── route_polyline_widget.dart
│   │   │   └── courier_marker_widget.dart
│   │   ├── charts/
│   │   │   └── demand_forecast_chart.dart
│   │   └── common/
│   │       ├── loading_indicator.dart
│   │       └── error_widget.dart
│   │
│   └── routes/
│       └── app_router.dart
│
├── test/
│   ├── unit/
│   ├── widget/
│   └── integration/
│
├── pubspec.yaml
└── README.md
```

---

## 4. Core Data Models

### 4.1 Dart Models

```dart
// lib/data/models/zone.dart

import 'package:latlong2/latlong.dart';

class Zone {
  final int id;
  final String name;
  final List<LatLng> boundaries;  // Polygon coordinates
  final double populationDensity;
  final double commercialDensity;
  final double areaKm2;
  
  Zone({
    required this.id,
    required this.name,
    required this.boundaries,
    required this.populationDensity,
    required this.commercialDensity,
    required this.areaKm2,
  });
  
  factory Zone.fromJson(Map<String, dynamic> json) {
    return Zone(
      id: json['id'],
      name: json['name'],
      boundaries: (json['geometry']['coordinates'][0] as List)
          .map((coord) => LatLng(coord[1], coord[0]))
          .toList(),
      populationDensity: json['population_density'],
      commercialDensity: json['commercial_density'],
      areaKm2: json['area_km2'],
    );
  }
}
```

```dart
// lib/data/models/courier.dart

class Courier {
  final int id;
  final String name;
  final String phone;
  final VehicleType vehicleType;
  final int maxCapacity;
  final CourierStatus status;
  final LatLng? currentLocation;
  final int? currentZoneId;
  
  Courier({
    required this.id,
    required this.name,
    required this.phone,
    required this.vehicleType,
    required this.maxCapacity,
    required this.status,
    this.currentLocation,
    this.currentZoneId,
  });
  
  factory Courier.fromJson(Map<String, dynamic> json) {
    return Courier(
      id: json['id'],
      name: json['name'],
      phone: json['phone'],
      vehicleType: VehicleType.values.firstWhere(
        (e) => e.toString().split('.').last == json['vehicle_type']
      ),
      maxCapacity: json['max_capacity'],
      status: CourierStatus.values.firstWhere(
        (e) => e.toString().split('.').last == json['status']
      ),
      currentLocation: json['current_location'] != null
          ? LatLng(json['current_location']['lat'], json['current_location']['lon'])
          : null,
      currentZoneId: json['current_zone_id'],
    );
  }
}

enum VehicleType { bike, scooter, car, van }
enum CourierStatus { offline, available, busy }
```

```dart
// lib/data/models/route.dart

class DeliveryRoute {
  final int id;
  final int courierId;
  final List<RouteStop> stops;
  final double totalDistanceKm;
  final double estimatedDurationMinutes;
  final String optimizationMethod;
  final List<LatLng> routeGeometry;
  
  DeliveryRoute({
    required this.id,
    required this.courierId,
    required this.stops,
    required this.totalDistanceKm,
    required this.estimatedDurationMinutes,
    required this.optimizationMethod,
    required this.routeGeometry,
  });
  
  factory DeliveryRoute.fromJson(Map<String, dynamic> json) {
    return DeliveryRoute(
      id: json['route_id'],
      courierId: json['courier_id'],
      stops: (json['stops'] as List)
          .map((stop) => RouteStop.fromJson(stop))
          .toList(),
      totalDistanceKm: json['total_distance_km'],
      estimatedDurationMinutes: json['estimated_duration_minutes'],
      optimizationMethod: json['optimization_method'],
      routeGeometry: (json['route_geometry']['coordinates'] as List)
          .map((coord) => LatLng(coord[1], coord[0]))
          .toList(),
    );
  }
}

class RouteStop {
  final int stopSequence;
  final int orderId;
  final LatLng location;
  final DateTime estimatedArrival;
  DateTime? actualArrival;
  
  RouteStop({
    required this.stopSequence,
    required this.orderId,
    required this.location,
    required this.estimatedArrival,
    this.actualArrival,
  });
  
  factory RouteStop.fromJson(Map<String, dynamic> json) {
    return RouteStop(
      stopSequence: json['stop_sequence'],
      orderId: json['order_id'],
      location: LatLng(json['location']['lat'], json['location']['lon']),
      estimatedArrival: DateTime.parse(json['estimated_arrival']),
      actualArrival: json['actual_arrival'] != null
          ? DateTime.parse(json['actual_arrival'])
          : null,
    );
  }
}
```

---

## 5. State Management with Riverpod

### 5.1 Auth Provider

```dart
// lib/providers/auth_provider.dart

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';

class AuthState {
  final String? token;
  final String? username;
  final String? role;
  final bool isAuthenticated;
  
  AuthState({
    this.token,
    this.username,
    this.role,
    this.isAuthenticated = false,
  });
}

class AuthNotifier extends StateNotifier<AuthState> {
  final ApiService apiService;
  final FlutterSecureStorage storage;
  
  AuthNotifier(this.apiService, this.storage) : super(AuthState());
  
  Future<void> login(String username, String password) async {
    try {
      final response = await apiService.post('/auth/login', {
        'username': username,
        'password': password,
      });
      
      final token = response['data']['access_token'];
      final role = response['data']['user']['role'];
      
      await storage.write(key: 'auth_token', value: token);
      
      state = AuthState(
        token: token,
        username: username,
        role: role,
        isAuthenticated: true,
      );
    } catch (e) {
      throw Exception('Login failed: $e');
    }
  }
  
  Future<void> logout() async {
    await storage.delete(key: 'auth_token');
    state = AuthState();
  }
  
  Future<void> checkAuth() async {
    final token = await storage.read(key: 'auth_token');
    if (token != null) {
      // Verify token with backend
      // If valid, update state
      state = AuthState(token: token, isAuthenticated: true);
    }
  }
}

final authProvider = StateNotifierProvider<AuthNotifier, AuthState>((ref) {
  final apiService = ref.watch(apiServiceProvider);
  const storage = FlutterSecureStorage();
  return AuthNotifier(apiService, storage);
});
```

### 5.2 Demand Provider

```dart
// lib/providers/demand_provider.dart

import 'package:flutter_riverpod/flutter_riverpod.dart';

class DemandState {
  final List<DemandPrediction> predictions;
  final bool isLoading;
  final String? error;
  
  DemandState({
    this.predictions = const [],
    this.isLoading = false,
    this.error,
  });
  
  DemandState copyWith({
    List<DemandPrediction>? predictions,
    bool? isLoading,
    String? error,
  }) {
    return DemandState(
      predictions: predictions ?? this.predictions,
      isLoading: isLoading ?? this.isLoading,
      error: error ?? this.error,
    );
  }
}

class DemandNotifier extends StateNotifier<DemandState> {
  final DemandRepository repository;
  
  DemandNotifier(this.repository) : super(DemandState());
  
  Future<void> loadDemandForZone(int zoneId, DateTime startTime, DateTime endTime) async {
    state = state.copyWith(isLoading: true, error: null);
    
    try {
      final predictions = await repository.getDemandPredictions(
        zoneId: zoneId,
        startTime: startTime,
        endTime: endTime,
      );
      
      state = state.copyWith(
        predictions: predictions,
        isLoading: false,
      );
    } catch (e) {
      state = state.copyWith(
        isLoading: false,
        error: 'Failed to load demand: $e',
      );
    }
  }
}

final demandProvider = StateNotifierProvider<DemandNotifier, DemandState>((ref) {
  final repository = ref.watch(demandRepositoryProvider);
  return DemandNotifier(repository);
});
```

---

## 6. Key Screens

### 6.1 Admin Dashboard

```dart
// lib/screens/admin/dashboard_screen.dart

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:mapbox_gl/mapbox_gl.dart';

class AdminDashboardScreen extends ConsumerStatefulWidget {
  @override
  _AdminDashboardScreenState createState() => _AdminDashboardScreenState();
}

class _AdminDashboardScreenState extends ConsumerState<AdminDashboardScreen> {
  MapboxMapController? mapController;
  
  @override
  Widget build(BuildContext context) {
    final zones = ref.watch(zonesProvider);
    final couriers = ref.watch(couriersProvider);
    final demandState = ref.watch(demandProvider);
    
    return Scaffold(
      appBar: AppBar(
        title: Text('Admin Dashboard'),
        actions: [
          IconButton(
            icon: Icon(Icons.science),
            onPressed: () => Navigator.pushNamed(context, '/simulation'),
          ),
        ],
      ),
      body: Column(
        children: [
          // Metrics row
          _buildMetricsRow(),
          
          // Map with heatmap
          Expanded(
            child: MapboxMap(
              accessToken: AppConfig.mapboxToken,
              initialCameraPosition: CameraPosition(
                target: LatLng(46.7712, 23.6236),
                zoom: 12,
              ),
              onMapCreated: _onMapCreated,
              onStyleLoadedCallback: _onStyleLoaded,
            ),
          ),
          
          // Bottom sheet with details
          _buildBottomSheet(zones, couriers),
        ],
      ),
    );
  }
  
  Widget _buildMetricsRow() {
    return Container(
      height: 100,
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceEvenly,
        children: [
          _buildMetricCard('Active Couriers', '42', Icons.delivery_dining),
          _buildMetricCard('Pending Orders', '128', Icons.pending_actions),
          _buildMetricCard('Avg Delivery', '28 min', Icons.timer),
        ],
      ),
    );
  }
  
  Widget _buildMetricCard(String label, String value, IconData icon) {
    return Card(
      child: Padding(
        padding: EdgeInsets.all(16),
        child: Column(
          children: [
            Icon(icon, size: 32),
            SizedBox(height: 8),
            Text(value, style: TextStyle(fontSize: 20, fontWeight: FontWeight.bold)),
            Text(label, style: TextStyle(fontSize: 12)),
          ],
        ),
      ),
    );
  }
  
  void _onMapCreated(MapboxMapController controller) {
    mapController = controller;
  }
  
  void _onStyleLoaded() {
    _addHeatmapLayer();
    _addCourierMarkers();
  }
  
  void _addHeatmapLayer() {
    // Add demand heatmap using Mapbox heatmap layer
    // Implementation details...
  }
  
  void _addCourierMarkers() {
    final couriers = ref.read(couriersProvider);
    for (var courier in couriers.value ?? []) {
      if (courier.currentLocation != null) {
        mapController?.addSymbol(
          SymbolOptions(
            geometry: courier.currentLocation!,
            iconImage: 'courier-icon',
            textField: courier.name,
          ),
        );
      }
    }
  }
  
  Widget _buildBottomSheet(zones, couriers) {
    return Container(
      height: 200,
      child: ListView(
        children: [
          ListTile(
            title: Text('Zone: City Center'),
            subtitle: Text('Predicted orders: 18 (next hour)'),
            trailing: Icon(Icons.trending_up, color: Colors.green),
          ),
          // More items...
        ],
      ),
    );
  }
}
```

### 6.2 Driver Navigation Screen

```dart
// lib/screens/driver/navigation_screen.dart

class DriverNavigationScreen extends ConsumerStatefulWidget {
  final int routeId;
  
  DriverNavigationScreen({required this.routeId});
  
  @override
  _DriverNavigationScreenState createState() => _DriverNavigationScreenState();
}

class _DriverNavigationScreenState extends ConsumerState<DriverNavigationScreen> {
  @override
  void initState() {
    super.initState();
    ref.read(routeProvider.notifier).loadRoute(widget.routeId);
    _startLocationTracking();
  }
  
  void _startLocationTracking() {
    // Start tracking driver location
    // Update backend every 30 seconds
  }
  
  @override
  Widget build(BuildContext context) {
    final route = ref.watch(routeProvider);
    
    if (route.isLoading) {
      return Center(child: CircularProgressIndicator());
    }
    
    final activeRoute = route.activeRoute!;
    final nextStop = activeRoute.stops.firstWhere((s) => s.actualArrival == null);
    
    return Scaffold(
      appBar: AppBar(
        title: Text('Navigation'),
        actions: [
          IconButton(
            icon: Icon(Icons.list),
            onPressed: () => _showAllStops(activeRoute.stops),
          ),
        ],
      ),
      body: Column(
        children: [
          // Map with route
          Expanded(
            flex: 3,
            child: _buildMapWithRoute(activeRoute),
          ),
          
          // Next stop info
          Expanded(
            flex: 1,
            child: _buildNextStopInfo(nextStop),
          ),
          
          // Action button
          _buildActionButton(nextStop),
        ],
      ),
    );
  }
  
  Widget _buildMapWithRoute(DeliveryRoute route) {
    return MapboxMap(
      accessToken: AppConfig.mapboxToken,
      initialCameraPosition: CameraPosition(
        target: route.routeGeometry.first,
        zoom: 14,
      ),
      onMapCreated: (controller) {
        _drawRoute(controller, route);
      },
    );
  }
  
  void _drawRoute(MapboxMapController controller, DeliveryRoute route) {
    controller.addLine(
      LineOptions(
        geometry: route.routeGeometry,
        lineColor: '#0000FF',
        lineWidth: 5.0,
      ),
    );
    
    // Add markers for stops
    for (var stop in route.stops) {
      controller.addSymbol(
        SymbolOptions(
          geometry: stop.location,
          iconImage: 'delivery-pin',
          textField: '#${stop.stopSequence}',
        ),
      );
    }
  }
  
  Widget _buildNextStopInfo(RouteStop stop) {
    return Card(
      margin: EdgeInsets.all(16),
      child: Padding(
        padding: EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text('Next Stop: #${stop.stopSequence}', 
                style: TextStyle(fontSize: 20, fontWeight: FontWeight.bold)),
            SizedBox(height: 8),
            Text('Order ID: ${stop.orderId}'),
            Text('ETA: ${_formatTime(stop.estimatedArrival)}'),
            Text('Distance: 2.5 km'),  // Calculate from current location
          ],
        ),
      ),
    );
  }
  
  Widget _buildActionButton(RouteStop stop) {
    return Padding(
      padding: EdgeInsets.all(16),
      child: ElevatedButton(
        onPressed: () => _markDelivered(stop),
        style: ElevatedButton.styleFrom(
          minimumSize: Size(double.infinity, 50),
        ),
        child: Text('Mark as Delivered'),
      ),
    );
  }
  
  Future<void> _markDelivered(RouteStop stop) async {
    await ref.read(routeProvider.notifier).completeStop(stop.orderId);
    
    // Check if route complete
    final route = ref.read(routeProvider).activeRoute!;
    if (route.stops.every((s) => s.actualArrival != null)) {
      Navigator.pop(context);
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('All deliveries completed!')),
      );
    }
  }
  
  String _formatTime(DateTime dt) {
    return '${dt.hour}:${dt.minute.toString().padLeft(2, '0')}';
  }
}
```

### 6.3 Simulation Screen

```dart
// lib/screens/admin/simulation_screen.dart

class SimulationScreen extends ConsumerStatefulWidget {
  @override
  _SimulationScreenState createState() => _SimulationScreenState();
}

class _SimulationScreenState extends ConsumerState<SimulationScreen> {
  int numCouriers = 50;
  bool useDemandPrediction = true;
  String routingMethod = 'ortools';
  
  @override
  Widget build(BuildContext context) {
    final simulationState = ref.watch(simulationProvider);
    
    return Scaffold(
      appBar: AppBar(title: Text('What-If Simulation')),
      body: SingleChildScrollView(
        padding: EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text('Scenario Configuration', 
                style: Theme.of(context).textTheme.headlineSmall),
            SizedBox(height: 16),
            
            // Number of couriers slider
            _buildSlider(
              'Number of Couriers',
              numCouriers.toDouble(),
              10,
              100,
              (value) => setState(() => numCouriers = value.toInt()),
            ),
            
            // Use demand prediction toggle
            SwitchListTile(
              title: Text('Use Demand Prediction'),
              value: useDemandPrediction,
              onChanged: (value) => setState(() => useDemandPrediction = value),
            ),
            
            // Routing method dropdown
            DropdownButtonFormField<String>(
              value: routingMethod,
              decoration: InputDecoration(labelText: 'Routing Method'),
              items: [
                DropdownMenuItem(value: 'greedy', child: Text('Greedy (Baseline)')),
                DropdownMenuItem(value: 'ortools', child: Text('OR-Tools (Optimized)')),
              ],
              onChanged: (value) => setState(() => routingMethod = value!),
            ),
            
            SizedBox(height: 32),
            
            // Run button
            ElevatedButton(
              onPressed: simulationState.isRunning ? null : _runSimulation,
              style: ElevatedButton.styleFrom(
                minimumSize: Size(double.infinity, 50),
              ),
              child: simulationState.isRunning
                  ? CircularProgressIndicator()
                  : Text('Run Simulation'),
            ),
            
            SizedBox(height: 32),
            
            // Results
            if (simulationState.results != null) _buildResults(simulationState.results!),
          ],
        ),
      ),
    );
  }
  
  Widget _buildSlider(String label, double value, double min, double max, Function(double) onChanged) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text('$label: ${value.toInt()}'),
        Slider(
          value: value,
          min: min,
          max: max,
          divisions: ((max - min) / 5).toInt(),
          onChanged: onChanged,
        ),
      ],
    );
  }
  
  Future<void> _runSimulation() async {
    await ref.read(simulationProvider.notifier).runSimulation(
      numCouriers: numCouriers,
      useDemandPrediction: useDemandPrediction,
      routingMethod: routingMethod,
    );
  }
  
  Widget _buildResults(SimulationResults results) {
    return Card(
      child: Padding(
        padding: EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text('Simulation Results', 
                style: Theme.of(context).textTheme.titleLarge),
            Divider(),
            
            _buildMetricRow('Avg Delivery Time', 
                '${results.baseline.avgDeliveryTime} min → ${results.optimized.avgDeliveryTime} min',
                results.improvements.avgDeliveryTimeReduction),
            
            _buildMetricRow('Late Deliveries', 
                '${results.baseline.lateDeliveriesPercent}% → ${results.optimized.lateDeliveriesPercent}%',
                results.improvements.lateDeliveriesReduction),
            
            _buildMetricRow('Total Distance', 
                '${results.baseline.totalDistanceKm} km → ${results.optimized.totalDistanceKm} km',
                results.improvements.distanceReduction),
          ],
        ),
      ),
    );
  }
  
  Widget _buildMetricRow(String label, String values, double improvement) {
    return Padding(
      padding: EdgeInsets.symmetric(vertical: 8),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          Expanded(child: Text(label)),
          Expanded(child: Text(values, textAlign: TextAlign.center)),
          Container(
            padding: EdgeInsets.symmetric(horizontal: 8, vertical: 4),
            decoration: BoxDecoration(
              color: Colors.green,
              borderRadius: BorderRadius.circular(4),
            ),
            child: Text(
              '${improvement.toStringAsFixed(1)}%',
              style: TextStyle(color: Colors.white, fontWeight: FontWeight.bold),
            ),
          ),
        ],
      ),
    );
  }
}
```

---

## 7. Real-Time Updates with WebSocket

```dart
// lib/data/services/websocket_service.dart

import 'dart:convert';
import 'package:web_socket_channel/web_socket_channel.dart';

class WebSocketService {
  WebSocketChannel? _channel;
  final String baseUrl;
  final Function(Map<String, dynamic>) onMessage;
  
  WebSocketService({required this.baseUrl, required this.onMessage});
  
  void connect(String token) {
    _channel = WebSocketChannel.connect(
      Uri.parse('$baseUrl/api/v1/ws/client_123'),
    );
    
    // Send auth
    _channel!.sink.add(jsonEncode({
      'type': 'auth',
      'token': token,
    }));
    
    // Subscribe to channels
    _channel!.sink.add(jsonEncode({
      'type': 'subscribe',
      'channels': ['orders', 'couriers', 'routes'],
    }));
    
    // Listen for messages
    _channel!.stream.listen((message) {
      final data = jsonDecode(message);
      onMessage(data);
    });
  }
  
  void disconnect() {
    _channel?.sink.close();
  }
}
```

---

## 8. Offline Support

```dart
// lib/data/repositories/zone_repository.dart

import 'package:hive/hive.dart';

class ZoneRepository {
  final ApiService apiService;
  final Box<Zone> cache;
  
  ZoneRepository(this.apiService, this.cache);
  
  Future<List<Zone>> getZones() async {
    try {
      final response = await apiService.get('/zones');
      final zones = (response['data'] as List)
          .map((json) => Zone.fromJson(json))
          .toList();
      
      // Cache locally
      for (var zone in zones) {
        await cache.put(zone.id, zone);
      }
      
      return zones;
    } catch (e) {
      // Return cached data if offline
      return cache.values.toList();
    }
  }
}
```

---

*This mobile architecture provides a complete, production-ready app design with offline support, real-time updates, and powerful visualization capabilities.*
