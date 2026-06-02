# Architecture & Design Decisions

## Overview

This scheduling system is designed as a **Discrete Event Simulation (DES)** engine with all operational data externalized into configuration files.

The architecture prioritizes:

* Scalability
* Extensibility
* Configurability
* Separation of Concerns

The Python engine contains scheduling logic only. Business rules, infrastructure constraints, and operational parameters are defined entirely through JSON configuration.

---

# 1. Scheduling Framework

## Decision: Discrete Event Simulation (DES)

The scheduler is implemented using a **priority heap-based Discrete Event Simulation (DES)** rather than a traditional time-stepped simulation.

### Rationale

A time-stepped approach such as:

```python
for minute in range(1440):
    ...
```

introduces several limitations:

* Wastes computation during periods where no state changes occur.
* Becomes increasingly expensive as fleet size grows.
* Requires artificial time granularity.
* Breaks when non-integer event durations are introduced.

### Advantages of DES

The event-driven model processes only meaningful state transitions:

* Bus Arrival
* Charging Start
* Charging Completion
* Departure

Benefits include:

* Efficient scaling with larger fleets.
* Native support for fractional durations (e.g., 22.5-minute charging sessions).
* Reduced computational overhead.
* Easier future feature expansion.

---

# 2. Data Model Design

## Decision: Fully Externalized Configuration

All operational data is stored in JSON configuration files.

The scheduling engine contains **zero hardcoded physical assumptions** regarding:

* Routes
* Charging Stations
* Operators
* Fleet Composition
* Scheduling Priorities

### Schema Separation

| Layer     | Responsibility          |
| --------- | ----------------------- |
| Routes    | Physical road network   |
| Stations  | Charging infrastructure |
| Buses     | Fleet assets            |
| Operators | Ownership and grouping  |
| Weights   | Scheduling priorities   |

This separation ensures that business changes can be implemented without modifying the scheduling engine.

### Example Scenario Schema

```json
{
  "scenario_name": "Scenario 1",
  "weights": {
    "individual": 1.0,
    "operator": 1.0,
    "overall": 1.0
  },
  "route": {
    "segments": [
      { "from": "Bengaluru", "to": "A", "distance_km": 100 },
      { "from": "A", "to": "B", "distance_km": 120 },
      { "from": "B", "to": "C", "distance_km": 100 },
      { "from": "C", "to": "D", "distance_km": 120 },
      { "from": "D", "to": "Kochi", "distance_km": 100 }
    ]
  },
  "stations": [
    { "id": "A", "chargers": 1 },
    { "id": "B", "chargers": 1 },
    { "id": "C", "chargers": 1 },
    { "id": "D", "chargers": 1 }
  ],
  "buses": [
    {
      "id": "bus-BK-01",
      "operator": "kpn",
      "direction": "Bengaluru→Kochi",
      "departure_time": "19:00"
    }
  ]
}
```

This schema keeps infrastructure, business entities, and scheduling policies independent while remaining fully configurable through data.

---

# 3. Future-Proofing & Anticipated Changes

The architecture is intentionally designed to absorb new requirements through configuration updates rather than code changes.

## 3.1 Variable Charger Speeds

### Requirement

Different stations may have different charging capabilities.

### Solution

Add a station-specific attribute:

```json
{
  "station_id": "A",
  "charge_time_min": 15
}
```

The scheduler reads station-specific charging durations instead of relying on a global constant.

---

## 3.2 Different Bus Models

### Requirement

Future fleets may contain buses with different battery capacities.

### Solution

Add per-bus battery specifications:

```json
{
  "bus_id": "B101",
  "max_range_km": 300
}
```

Constraint evaluation becomes bus-specific without requiring engine modifications.

---

## 3.3 Dynamic Electricity Pricing

### Requirement

Electricity costs may vary throughout the day.

### Solution

Introduce:

```json
{
  "electricity_multiplier": 1.5
}
```

alongside station-level pricing schedules.

The priority calculation can immediately incorporate electricity cost optimization.

---

## 3.4 Station Outages

### Requirement

Chargers may become unavailable due to maintenance or failures.

### Solution

Modify station capacity:

```json
{
  "chargers": 0
}
```

The existing queue-management logic automatically handles the resulting congestion.

---

# 4. Scheduler Weight Configuration

Scheduling priorities are completely decoupled from the engine.

Adjustments require only configuration updates.

### Example

Increasing operator-level prioritization:

```json
{
  "weights": {
    "individual": 1.0,
    "operator": 5.0,
    "overall": 1.0
  }
}
```

### Impact

* Buses belonging to the same operator receive stronger prioritization.
* No Python code changes are required.
* Scheduler behavior can be tuned through configuration alone.

---

# 5. Extending the Rule Engine

The priority-queue architecture allows new soft rules to be added with minimal changes.

## Example: Priority Bus (VIP / Express Service)

### Step 1: Add Metadata

```json
{
  "priority_status": true
}
```

### Step 2: Add Weight Configuration

```json
{
  "vip_weight": 2.0
}
```

### Step 3: Update Priority Calculation

```python
def get_priority(bus_id, station):
    # Existing calculations

    bus = buses_by_id[bus_id]
    ind = bus_wait_map.get(bus_id, 0)
    op_w = op_wait_map.get(bus["operator"], 0)
    remaining = total_dist - bus_meta[bus_id]["dist_map"].get(station, 0)

    # New Rule
    is_vip = 1 if buses_by_id[bus_id].get("priority_status") else 0

    return (
        weights["individual"] * ind +
        weights["operator"] * op_w +
        weights["overall"] * remaining +
        weights["vip_weight"] * is_vip
    )
```

### Result

The new rule integrates seamlessly into the existing prioritization mechanism without requiring architectural changes.

---

# 6. Assumptions

The current implementation operates under the following assumptions.

## 6.1 Static Load Balancing

Charging plans are assigned based on historical station load at departure time.

The scheduler does not dynamically reroute buses during execution if congestion changes unexpectedly.

---

## 6.2 Queue Commitment

Once a bus joins a charging queue:

* It remains in that queue.
* It cannot abandon the queue and proceed to another station.
* Queue positions are preserved until service begins.

This simplifies simulation logic and ensures deterministic behavior.

---

# Design Principles

The system is built around four core principles.

## 1. Configuration over Code

Operational behavior should be modified through JSON whenever possible.

## 2. Event-Driven Execution

Compute only when meaningful state changes occur.

## 3. Separation of Concerns

Physical infrastructure, business entities, and scheduling policies remain independent.

## 4. Extensibility

New rules and constraints should require minimal engine modifications.

---

# Summary

The architecture prioritizes scalability, maintainability, and future adaptability.

By combining a Discrete Event Simulation engine with a fully externalized configuration model, the system can accommodate evolving business requirements while minimizing code changes and preserving scheduling performance.
