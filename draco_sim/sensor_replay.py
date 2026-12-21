import csv
from rclpy.node import Node
from std_msgs.msg import Float64, String
import rclpy

# Dictionary for sensors
CHANNELS = {
    "PT0 Chamber (psi)": "/sensors/pt0_chamber",
    "PT2 LOX Upstream (psi)": "/sensors/pt2_lox_upstream",
    "PT12 Fuel Upstream (psi)": "/sensors/pt12_fuel_upstream",
    "PT31 Muscle Bus (psi)": "/sensors/pt31_muscle",
    "TC4 Venturi (degF)": "/sensors/tc4_venturi",
    "Thrust Combined (lbf)": "/sensors/thrust"
}


class SensorReplay(Node):
    def __init__(self):
        # super().__init__ with the node name
        super().__init__('sensor_replay')

        # Initialize Lists
        self.rows = []

        # Declare Parameters
        self.declare_parameter("csv_path","/home/arctu/ros2_ws/src/draco_sim/data/Draco_20261016_115012_op80.csv")
        self.declare_parameter("start_time_s", 147.84)
        self.declare_parameter("end_time_s", 175.0)
        self.declare_parameter('rate',1.0)

        # Get Parameters
        csv_path = self.get_parameter("csv_path").value
        start_time = self.get_parameter('start_time_s').value
        end_time = self.get_parameter('end_time_s').value
        self.rate = self.get_parameter('rate').value

        # Read CSV
        with open(csv_path) as csv_file:
            reader = csv.DictReader(csv_file)
            for row in reader:
                time = float(row['elapsed_s'])
                if start_time <= time <= end_time:
                    values = {}
                    values["t"] = time
                    for column in CHANNELS:
                        values[column] = float(row[column])
                    self.rows.append(values)
        # log how many rows were loaded
        self.get_logger().info(f"Loaded {len(self.rows)} rows from {csv_path}")
        # self.sensor_pubs dict: one publisher per channel
        self.sensor_pubs = {}
        for column, topic in CHANNELS.items():
            self.sensor_pubs[column] = self.create_publisher(Float64, topic, 10)
        # self.index = 0 and the 50 Hz timer
        self.index = 0
        self.timer = self.create_timer(0.02, self.publish_current)
        # Playback state: not playing until we hear FIRING
        self.playing = False
        self.play_start = None

        # Listen to the sequencer's state
        self.state_sub = self.create_subscription(String, "/sequencer/state", self.on_state, 10)


    def on_state(self, msg):
        if msg.data == "FIRING" and not self.playing:
            self.playing = True
            self.play_start = self.get_clock().now()
            self.get_logger().info("FIRING received, starting playback")


    def publish_current(self):
        if self.playing:
            elapsed = (self.get_clock().now() - self.play_start).nanoseconds / 1e9
            target_t = self.rows[0]["t"] + elapsed * self.rate
            while self.index < len(self.rows) - 1 and self.rows[self.index + 1]["t"] <= target_t:
                self.index += 1
        # get the current row, publish each channel
        row = self.rows[self.index]
        for column, pub in self.sensor_pubs.items():
            msg = Float64()
            msg.data = row[column]
            pub.publish(msg)


# main() (copy from pressure_publisher and change the class name)
def main(args=None):
    rclpy.init(args=args)
    node = SensorReplay()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    node.destroy_node()
    rclpy.try_shutdown()