from launch import LaunchDescription
from launch_ros.actions import Node

VALVES = [
    ("S1", False, 0.05),
    ("S2", False, 0.05),
    ("S4", False, 0.05),
    ("S5", False, 0.05),
    ("PB1", True, 0.3),
    ("PB2", False, 0.3),
    ("PB3", True, 0.3),
    ("PB4", False, 0.3),
]

def generate_launch_description():
    nodes = []
    for tag, normally_open, delay in VALVES:
        nodes.append(Node(
            package="draco_sim",
            executable="valve",
            name=f"valve_{tag}",
            output="screen",
            parameters=[{"tag": tag, "normally_open": normally_open, "actuation_delay_s": delay}]
        ))
    return LaunchDescription(nodes)