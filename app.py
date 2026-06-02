import streamlit as st
import json
import os
from scheduler import run_scheduler, load_scenario

st.set_page_config(page_title="Bus Charging Scheduler", layout="wide")
st.title("🚌Bus Charging Scheduler")

# Loaad all scenario files -------------------------------------------------------------
SCENARIO_FILES = sorted([f for f in os.listdir('.') if f.startswith('scenario_') and f.endswith('.json')])
scenario_names = []
for f in SCENARIO_FILES:
    data = json.load(open(f))
    scenario_names.append(data['name'])

# Dropdown-------------------------------------------------------------------------
selected_index = st.selectbox(
    "Pick a Scenario",
    range(len(scenario_names)),
    format_func=lambda i: scenario_names[i]
)

scenario = load_scenario(SCENARIO_FILES[selected_index])
results, station_log = run_scheduler(scenario)

# View-1 Scenario Input---------------------------------------------------
st.header("Scenario Input")

col1, col2 = st.columns(2)

with col1:
    st.subheader("weights")
    st.json(scenario["weights"])

    st.subheader("Stations & Chargers")
    for stn in scenario['stations']:
        st.write(f"Station {stn['name']} - {stn['chargers']} charger(s)")


with col2:
    st.subheader("Buses")
    bus_rows= []
    for b in scenario['buses']:
        bus_rows.append({
            "Bus ID": b['id'],
            "Operator": b['operator'],
            "Direction": "Bengaluru -> Kochi" if b['direction'] =='BK' else "Kochi -> Bengaluru",
            "Departure": b['departure']
        })
    st.dataframe(bus_rows, width='stretch')


# View2  per bus timetable


st.header("Per-Bus Timetable")

for r in results:
    direction = "Bengaluru -> Kochi" if r['direction'] == 'BK' else "Kochi -> Bengaluru"
    label = f"{r['bus_id']} | {r['operator'].upper()} | {direction} | Departs {r['departure']} | Arrives {r['arrival']} | Total wait: {r['total_wait_min']} min"

    with st.expander(label):
        if r['timeline']:
            rows = []
            for stop in r['timeline']:
                rows.append({
                    "station": stop['station'],
                    "Arrived": stop['arrive'],
                    "Waited(min)": stop['wait_min'],
                    "Charge Start": stop['charge_start'],
                    "Departure": stop['depart']
                })
            st.dataframe(rows, width='stretch')
        else:
            st.write("No charging stop recorded")


# View 3 Per station view------------------------

st.header(" Per-Station Charging order")

for stn_name, events in station_log.items():
    st.subheader(f"Station {stn_name}")

    if events:
        rows=[]
        for i, e in enumerate(events):
            rows.append({
                "#": i+1,
                "Bus_ID": e['bus_id'],
                "Operator": e['operator'],
                "Arrived": e['arrive'],
                "Waited (min)": e['wait_min'],
                "Charge Start": e['charge_start'],
                "Charge end": e['charge_end']

            })
        st.dataframe(rows, width='stretch')
    else:
        st.write("No Buses charged here")