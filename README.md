# Draco Valve Sequence Simulation

A ROS 2 simulation of valve actuation on a rocket engine test stand during a hot-fire sequence. It runs 11 simulated valves, plays back recorded data from a real hot fire, and aborts automatically if a pressure crosses its limit.

[Watch the demo](https://youtu.be/KTi3Cj4elGc)

I built it to learn ROS 2, using the Draco test stand at Embry-Riddle's Experimental Rocket Propulsion Lab (ERPL) as the model.

## How it works

The launch file starts 14 nodes:

| Node | Count | What it does |
|---|---|---|
| `valve` | 11 | Opens or closes on command after a short delay, and publishes its position |
| `sequencer` | 1 | Runs the countdown, burn and shutdown, and commands the valves |
| `sensor_replay` | 1 | Plays back pressures, temperature and thrust from a CSV file, and stops at an abort |
| `redline_monitor` | 1 | Checks four pressures against limits and calls for an abort |

```mermaid
flowchart LR
    CSV[CSV file] --> R[sensor_replay]
    R -->|/sensors/*| M[redline_monitor]
    M -->|/sequencer/abort| S[sequencer]
    S -->|/sequencer/state| R
    S -->|/sequencer/state| M
    S -->|/valves/TAG/set| V[11 valve nodes]
```

Sensor readings and states are topics, because they stream all the time. Valve commands, start and abort are services, because each one needs a reply.

A normal run goes `IDLE`, `ARMED`, `FIRING`, `SAFING`, `SAFE`. If a pressure crosses its limit during `ARMED` or `FIRING`, or someone calls `/sequencer/abort`, the sequencer switches to `ABORT`. It shuts off the propellants and tank pressurization, then purges the engine and vents the tanks.

The sequencer refuses to start if any valve it commands is not answering.

## What the valves do

To Fire:

- S1, S2: Open to pressurize the liquid oxygen (LOX) and fuel tanks
- PB2, PB4: Open to feed LOX and fuel to the engine, close to end the burn

To Make It Safe:

- S4, S5: Open to purge the LOX and fuel lines with nitrogen
- PB1, PB3: Open to vent the LOX and fuel tanks

In an abort, the "To Fire" valves close and the "To Make It Safe" valves open right away.

S = solenoid valve, PB = pneumatic ball valve.

## Run it

Needs Ubuntu 24.04 with ROS 2 Jazzy.

```bash
mkdir -p ~/ros2_ws/src
cd ~/ros2_ws/src
git clone https://github.com/SharjeelKashifMalik/draco_sim.git
cd ~/ros2_ws
source /opt/ros/jazzy/setup.bash
colcon build --packages-select draco_sim
source install/setup.bash
ros2 launch draco_sim hotfire.launch.py
```

In a second terminal, start the sequence:

```bash
source /opt/ros/jazzy/setup.bash
source ~/ros2_ws/install/setup.bash
ros2 service call /sequencer/start std_srvs/srv/Trigger
```

Plot the chamber pressure while it runs:

```bash
ros2 run rqt_plot rqt_plot /sensors/pt0_chamber/data
```

To see an automatic abort, launch with a lower chamber pressure limit:

```bash
ros2 launch draco_sim hotfire.launch.py chamber_max_psi:=490
```

To run it again, stop the launch with Ctrl+C and start it over.

## Data

`sample_data/hotfire.csv` is a 27 second slice of a real hot fire from October 16, 2026, with six channels, shared with ERPL's permission. The main valve timing in the sequencer comes from the same test. To use your own file with the same columns:

```bash
ros2 launch draco_sim hotfire.launch.py csv_path:=/path/to/file.csv
```

## Notes

- Pressures and thrust are recorded, so they do not react to the valves. The replay stops at an abort.
- The abort limits and abort order are my own choices, not lab procedure.
- The sequence commands 8 of the 11 valves. The other three (S3, PB5, PB6) can be commanded by hand.

## License

Apache 2.0
