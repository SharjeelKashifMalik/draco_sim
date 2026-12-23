from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from ament_index_python.packages import get_package_share_directory

DEFAULT_CSV = get_package_share_directory("draco_sim") + "/sample_data/sample_hotfire.csv"

# (tag, normally open, actuation delay in seconds)
VALVES = [
    ("S1", False, 0.05),
    ("S2", False, 0.05),
    ("S3", False, 0.05),
    ("S4", False, 0.05),
    ("S5", False, 0.05),
    ("PB1", True, 0.3),
    ("PB2", False, 0.3),
    ("PB3", True, 0.3),
    ("PB4", False, 0.3),
    ("PB5", False, 0.3),
    ("PB6", False, 0.3),
]


def generate_launch_description():
    nodes = []

    # Demo limits, not the lab's official redlines
    nodes.append(DeclareLaunchArgument(
        "chamber_max_psi",
        default_value="600.0",
        description="Abort if chamber pressure goes above this",
    ))

    nodes.append(DeclareLaunchArgument(
        "csv_path",
        default_value=str(DEFAULT_CSV),
        description="Hot fire CSV file to replay",
    ))

    for tag, normally_open, delay in VALVES:
        nodes.append(Node(
            package="draco_sim",
            executable="valve",
            name=f"valve_{tag}",
            output="screen",
            parameters=[{"tag": tag, "normally_open": normally_open, "actuation_delay_s": delay}]
        ))

    nodes.append(Node(
        package="draco_sim",
        executable="sensor_replay",
        name="sensor_replay",
        output="screen",
        parameters=[{"csv_path": LaunchConfiguration("csv_path")}],
    ))

    nodes.append(Node(
        package="draco_sim",
        executable="sequencer",
        name="sequencer",
        output="screen",
    ))

    chamber_max = ParameterValue(
        LaunchConfiguration("chamber_max_psi"), value_type=float)

    nodes.append(Node(
        package="draco_sim",
        executable="redline_monitor",
        name="redline_monitor",
        output="screen",
        parameters=[{"chamber_max_psi": chamber_max}]
    ))
    return LaunchDescription(nodes)
