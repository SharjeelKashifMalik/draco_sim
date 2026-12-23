# Draco Test Stand Simulation

A ROS 2 simulation of a liquid rocket engine test stand. It replays sensor data, simulates 11 valves, runs an automated hot-fire sequence, and aborts if a pressure crosses its limit.

I built it to learn ROS 2, using the Draco test stand at my university rocket lab as the model.

## How it works

The launch file starts 14 nodes:

| Node | Count | What it does |
|---|---|---|
| `valve` | 11 | Opens or closes on command after a short delay, and publishes its position |
| `sequencer` | 1 | Runs the countdown, burn and shutdown, and commands the valves |
| `sensor_replay` | 1 | Publishes pressures, temperature and thrust from a CSV file |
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

In a second terminal, start the hot fire:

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
ros2 launch draco_sim hotfire.launch.py chamber_max_psi:=400
```

To run it again, stop the launch with Ctrl+C and start it over.

## Data

`sample_data/sample_hotfire.csv` is synthetic. I tested the simulation with data from a real hot fire, but that data belongs to the lab and is not included. To use your own file with the same columns:

```bash
ros2 launch draco_sim hotfire.launch.py csv_path:=/path/to/file.csv
```

## Limitations

- The sensors are a recording, so they do not react to the valves. After an abort, the replay still shows the full burn.
- There is no physics model of the tanks, lines or engine.
- The redline limits and the abort order are my own demo choices, not lab procedure.
- The sequence commands 8 of the 11 valves. The other three (S3, PB5, PB6) are simulated and can be commanded by hand.
- Valves are only checked before the start. If one stops responding mid-burn, the sequencer logs an error and continues.

## License

Apache 2.0
