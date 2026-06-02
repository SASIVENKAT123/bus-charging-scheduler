# Bus Charging Scheduler

A Python + Streamlit application that schedules electric bus charging across a shared charging network using a **Discrete Event Simulation (DES)** framework.

The scheduler determines:

* Which charging stations each bus should use
* The charging order at every station
* Waiting times caused by charger contention
* Complete trip timelines from origin to destination

The system is designed to be configurable, scalable, and easy to extend as operational requirements evolve.

---

## Problem Overview

Electric buses operate on the following route:

```text
Bengaluru → A → B → C → D → Kochi
```

### Route Distances

| Segment       | Distance (km) |
| ------------- | ------------- |
| Bengaluru → A | 100           |
| A → B         | 120           |
| B → C         | 100           |
| C → D         | 120           |
| D → Kochi     | 100           |

### Constraints

* Battery range: **240 km**
* Charging time: **25 minutes**
* Charging always restores the battery to full
* Each station has **1 charger**
* Buses must never exceed their maximum range between charges
* Stations must be visited in route order

The scheduler balances three competing objectives:

* **Individual Bus Performance** – minimize excessive wait times
* **Operator Performance** – keep fleets running smoothly
* **Overall Network Efficiency** – minimize total system delay

All optimization weights are configurable through scenario files.

---

## Architecture

The scheduling engine uses a **Discrete Event Simulation (DES)** powered by a priority queue.

Instead of advancing the simulation minute-by-minute, the system processes only meaningful events:

* Bus arrival
* Charging start
* Charging completion
* Departure

This approach scales significantly better as fleet size and scheduling complexity increase.

For detailed design decisions, see:

```text
ARCHITECTURE.md
```

---

## Project Structure

```text
.
├── app.py
├── scheduler.py
├── scenario_1.json
├── scenario_2.json
├── scenario_3.json
├── scenario_4.json
├── scenario_5.json
├── requirements.txt
├── README.md
└── ARCHITECTURE.md
```

---

## Running Locally

### 1. Clone the Repository

```bash
git clone <repository-url>
cd bus-charging-scheduler
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Start the Application

```bash
streamlit run app.py
```

The application will open in your browser automatically.

---

## Available Scenarios

The repository includes five predefined scenarios from the assessment:

| Scenario   | Description                 |
| ---------- | --------------------------- |
| Scenario 1 | Evenly spaced departures    |
| Scenario 2 | Early departure clustering  |
| Scenario 3 | Asymmetric directional load |
| Scenario 4 | Operator-heavy traffic      |
| Scenario 5 | Maximum station contention  |

Use the dropdown in the Streamlit interface to switch between scenarios.

---

## Application Views

### Scenario View

Displays the complete input configuration:

* Bus schedules
* Operators
* Directions
* Weight configuration

### Per-Bus Timetable

Shows:

* Charging stations used
* Charging start/end times
* Waiting times
* Final arrival time

### Per-Station Schedule

Shows:

* Charging sequence
* Queue order
* Charger utilization

---

## Modifying Scheduler Weights

Scheduling priorities are controlled entirely through scenario configuration files.

Example:

```json
{
  "weights": {
    "individual": 1.0,
    "operator": 2.0,
    "overall": 1.0
  }
}
```

### Weight Definitions

| Weight     | Purpose                                          |
| ---------- | ------------------------------------------------ |
| individual | Reduce excessive wait times for individual buses |
| operator   | Improve fleet-level performance for operators    |
| overall    | Improve total network efficiency                 |

No code changes are required when tuning weights.

---

## Adding a New Scenario

Create a new JSON file:

```text
scenario_6.json
```

and place it in the project directory.

The application automatically discovers and loads new scenarios.

Example:

```json
{
  "scenario_name": "Scenario 6",
  "weights": {
    "individual": 1.0,
    "operator": 1.0,
    "overall": 1.0
  },
  "buses": [...]
}
```

---

## Adding a New Scheduling Rule

The scheduling engine was designed for extensibility.

Most new soft constraints can be introduced by:

1. Adding a new configuration value
2. Extending the priority calculation

Example:

```python
def get_priority(...):
    return (
        weights["individual"] * individual_score +
        weights["operator"] * operator_score +
        weights["overall"] * network_score +
        weights["vip"] * vip_score
    )
```

See **ARCHITECTURE.md** for additional examples and design rationale.

---

## Assumptions

* All buses travel at a constant speed
* Charging always takes exactly 25 minutes
* Charging always restores the battery to full
* Stations have fixed charger counts
* Buses do not dynamically reroute after departure
* Buses remain in a charging queue once joined

---

## Technology Stack

* Python
* Streamlit
* Heap Queue (Priority Queue)
* JSON Configuration Files

---

## Future Enhancements

The current architecture can support future requirements such as:

* Variable charger speeds
* Multiple chargers per station
* New bus models with different ranges
* Dynamic electricity pricing
* Priority buses
* Additional routes
* Shared charging infrastructure
* Station outages

without requiring a rewrite of the scheduling engine.

---

## Author

Built as part of the Bus Charging Scheduler Take-Home Assessment.
