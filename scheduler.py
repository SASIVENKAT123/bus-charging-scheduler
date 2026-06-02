import json
import heapq
from itertools import combinations


# Constants------------------------------------------------------------------------------------
SPEED_KMH = 60
CHARGE_MIN = 25
BATTERY_KM = 240

# Time Helpers ----------------------------------------------------------------------------------

def time_to_min(t):
    # 19:30 = 1170 (minutes since midnight)
    h,m=map(int,t.split(':'))
    return h * 60 + m
def min_to_time(m):
    # 1170 minutes == 19:30 from midnight
    m=int(m)
    return f"{m// 60:02d}:{m % 60:02d}"
def load_scenario(path):
    with open(path) as f:
        return json.load(f)
    
# Route helpers---------------------------------------------------------------------------------

def get_dist_map(segments):
    """ 
    Turn a list of segments into a lookup table:
    {'Bengaluru' : 0 , 'A':100,'B':220,'C':320,'D':440,'Kochi':540}
    """
    
    d = {segments[0]['from']:0}
    cumulative=0
    for seg in segments:
        cumulative+=seg['distance_km']
        d[seg['to']] = cumulative
    return d

def get_valid_plans(ordered_stations,dist_map,total_dist):
    """
    Find every valid combination of charging stations for a bus
    A plan is valid when No single stretch exceeds BATTERY_KM(240 kms).
    """
    valid=[]
    n=len(ordered_stations)
    for r in range(2, n + 1):
        for combo in combinations(range(n), r):
            names= [ordered_stations[i] for i in combo]
            ok = True
            prev = 0
            for name in names:
                 if dist_map[name] - prev > BATTERY_KM:
                     ok = False
                     break
                 prev = dist_map[name]
            if ok and total_dist-prev > BATTERY_KM:
                ok = False
            if ok:
                valid.append(names)
    return valid

# def pick_plan(valid_plans, dist_map, total_dist):
#     """ 
#     From all valid plans , pick the best 2 stopplan.
#     'Best' = the plan whose shortest gap between stops is the largest.
#     (Most spread out= fewer chances for charger collision)
#     """

#     two_stop = [p for p in valid_plans if len(p) == 2]
#     candidates = two_stop if two_stop else valid_plans

#     def min_gap(plan):
#         pts = [0] + [dist_map[s] for s in plan] + [total_dist]
#         return min(pts[i + 1] - pts[i] for i in range(len(pts) - 1))
#     return max(candidates, key=min_gap)

# Main Scheduler ---------------------------------------------------------------------------------------------------

def run_scheduler(scenario):
    weights = scenario['weights']
    segs_bk = scenario['route']['segments']

    # Build reverse segments for Kochi -> Bengaluru buses

    segs_kb=[
        {'from': s['to'], 'to': s['from'], 'distance_km': s['distance_km']}
        for s in reversed(segs_bk)
    ]

    dist_bk = get_dist_map(segs_bk)
    dist_kb = get_dist_map(segs_kb)
    total_dist = max(dist_bk.values())

    stn_bk = [s['name'] for s in scenario['stations']]
    stn_kb = list(reversed(stn_bk))

    #  one list of free- times per charger, per station
    #  e.g Station B with 1 charger:  {'B': [0.0]}
    # station B with 2 chagers  {'B': [0.0,0.0]}

    charger_slots = {s['name']: [0.0] * s['chargers'] for s in scenario['stations']}

    # Buses Waiting at each station : List of (bus_id, ariival time ,plan_step)
    station_waiting = {s['name']: [] for s in scenario['stations']}

    # log of who charged where and when
    station_log = {s['name']: [] for s in scenario['stations']}

    # Running totals used to compute priority score
    bus_wait_map = {} 
    op_wait_map = {}

    buses_by_id = {b['id']: b for b in scenario['buses']}

    # Assign a charging paln to every bus
    station_count = {s['name']: 0 for s in scenario['stations']}

    bus_meta = {}
    for bus in scenario['buses']:
        d        = bus['direction']
        dist_map = dist_bk if d == 'BK' else dist_kb
        ordered  = stn_bk  if d == 'BK' else stn_kb
        valid    = get_valid_plans(ordered, dist_map, total_dist)

        # Get 2-stop candidates
        two_stop   = [p for p in valid if len(p) == 2]
        candidates = two_stop if two_stop else valid

        # Pick the plan whose stations are least loaded so far
        def plan_load(plan):
            return sum(station_count[s] for s in plan)

        plan = min(candidates, key=plan_load)

        # Update station counts
        for s in plan:
            station_count[s] += 1

        bus_meta[bus['id']] = {
            'plan':     plan,
            'dist_map': dist_map,
            'timeline': []
        }

    # Priority Score-------------------------------------------------------------------------
    def get_priority(bus_id, station):
        """
        Higher score = more urgent = goes first in the queue.
        Combines: how long THIS bus waited, how much ITS OPERATOR'S fleet
        waited in total, and how much of the route still remains.
        Weights from the scenario JSON control how much each factor matters.
        """
        bus = buses_by_id[bus_id]
        ind = bus_wait_map.get(bus_id,0)
        op_w = op_wait_map.get(bus['operator'], 0)
        remaining = total_dist - bus_meta[bus_id]['dist_map'].get(station, 0)
        return (weights['individual'] * ind +
                weights['operator'] * op_w +
                weights['overall'] * remaining)
    
    # Record one charging event

    def do_charge(bus_id,station, arrive_time, plan_step, charge_start):
        bus = buses_by_id[bus_id]
        meta = bus_meta[bus_id]

        wait = charge_start - arrive_time
        charge_end = charge_start + CHARGE_MIN

        bus_wait_map[bus_id] = bus_wait_map.get(bus_id, 0) + wait
        op_wait_map[bus['operator']] = op_wait_map.get(bus['operator'], 0) + wait

        meta['timeline'].append({
            'station': station,
            'arrive': min_to_time(arrive_time),
            'wait_min': round(wait,1),
            'charge_start': min_to_time(charge_start),
            'depart': min_to_time(charge_end)
        })

        station_log[station].append({
            'bus_id': bus_id,
            'operator': bus['operator'],
            'arrive': min_to_time(arrive_time),
            'wait_min': round(wait, 1),
            'charge_start': min_to_time(charge_start),
            'charge_end': min_to_time(charge_end)
        })
        return charge_end
    
        # ── Event-driven simulation ────────────────────────────────────────────────
    # Event types:  0 = bus arrives at station,  1 = bus finishes charging
    # Heap ordered by time. seq breaks ties so Python never compares bus_ids.

    _seq = [0]
    event_heap = []

    def push(time, etype, bus_id, station, plan_step):
        _seq[0]+=1
        heapq.heappush(event_heap, (time, _seq[0], etype, bus_id, station, plan_step))
    # seed the simulation: every bus heads to its first charging station

    for bus in scenario['buses']:
        meta = bus_meta[bus['id']]
        dep = time_to_min(bus['departure'])
        first_stn = meta['plan'][0]
        arrive = dep + meta['dist_map'][first_stn] / SPEED_KMH * 60
        push(arrive, 0, bus['id'], first_stn, 0)

    # Main loop---------------------------------------------------------------------
    while event_heap:
        time, _, etype, bus_id, station, plan_step =heapq.heappop(event_heap)

        if etype == 0:
            # Bus arrives at station
            slots = charger_slots[station]
            free = [(i, t) for i, t in enumerate(slots) if t <= time]

            if free:
                    # A charger is free — start charging right now
                idx = free[0][0]
                charge_end = do_charge(bus_id, station, time, plan_step, time)
                slots[idx] = charge_end
                push(charge_end, 1, bus_id, station, plan_step)  
            else:
                    # All chargers busy — join the waiting queue
                station_waiting[station].append((bus_id, time, plan_step))
        else:
            # Charging finished
            slots = charger_slots[station]
            idx = min(range(len(slots)),key=lambda i: slots[i])
            # If buses are waiting, pick the highest-priority one
            waiting = station_waiting[station]
            if waiting:
                waiting.sort(key=lambda x: -get_priority(x[0], station))
                next_bid, next_arrive, next_plan_step = waiting.pop(0)
                charge_end = do_charge(next_bid, station, next_arrive, next_plan_step, time)
                slots[idx] = charge_end
                push(charge_end, 1, next_bid, station, next_plan_step)
            else:
                slots[idx] = 0
                # charger is now free

            meta = bus_meta[bus_id]
            plan = meta['plan']
            dist_map = meta['dist_map']
            next_step = plan_step + 1
            if next_step < len(plan):
                current_km = dist_map[station]
                next_stn = plan[next_step]
                next_km = dist_map[next_stn]
                next_arrive = time + (next_km - current_km) / SPEED_KMH *60
                push(next_arrive, 0, bus_id, next_stn, next_step)

    # Output

    results = []
    for bus in scenario['buses']:
        meta = bus_meta[bus['id']]
        tl = meta['timeline']
        dist_map = meta['dist_map']

        if tl:
            last_km = dist_map[tl[-1]['station']]
            last_time = time_to_min(tl[-1]['depart'])
        else:
            last_km = 0
            last_time = time_to_min(bus['departure'])

        remaining = total_dist - last_km
        arrival = last_time + remaining / SPEED_KMH * 60
        dest = (scenario['route']['destination']
                if bus['direction'] =='BK'
                else scenario['route']['origin'])
        
        results.append({
            'bus_id': bus['id'],
            'operator': bus['operator'],
            'direction': bus['direction'],
            'departure': bus['departure'],
            'charging_plan': meta['plan'],
            'timeline': tl,
            'arrival': min_to_time(arrival),
            'total_wait_min': round(bus_wait_map.get(bus['id'], 0), 1),
            'destination': dest
        })
    return results, station_log
        




    

