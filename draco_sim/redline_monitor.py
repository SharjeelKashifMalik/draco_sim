import rclpy
from rclpy.node import Node
from std_msgs.msg import Float64, String
from std_srvs.srv import Trigger


class RedlineMonitor(Node):
    """Watches sensor readings and requests an abort if one crosses its limit."""

    def __init__(self):
        super().__init__('redline_monitor')

        # Demo limits, not the lab's official redlines
        self.declare_parameter('chamber_max_psi', 600.0)
        self.chamber_max = self.get_parameter('chamber_max_psi').value
        self.declare_parameter('lox_upstream_max_psi', 1100.0)
        self.lox_max = self.get_parameter('lox_upstream_max_psi').value
        self.declare_parameter('fuel_upstream_max_psi', 1100.0)
        self.fuel_max = self.get_parameter('fuel_upstream_max_psi').value
        self.declare_parameter('muscle_min_psi', 85.0)
        self.muscle_min = self.get_parameter('muscle_min_psi').value

        self.state = 'IDLE'
        self.tripped = False

        self.create_subscription(String, '/sequencer/state', self.on_state, 10)
        self.create_subscription(Float64, '/sensors/pt0_chamber', self.on_chamber, 10)
        self.create_subscription(Float64, '/sensors/pt2_lox_upstream', self.on_lox, 10)
        self.create_subscription(Float64, '/sensors/pt12_fuel_upstream', self.on_fuel, 10)
        self.create_subscription(Float64, '/sensors/pt31_muscle', self.on_muscle, 10)

        self.abort_client = self.create_client(Trigger, '/sequencer/abort')
        self.get_logger().info('Redline monitor ready')

    def on_state(self, msg):
        self.state = msg.data

    def on_chamber(self, msg):
        if msg.data > self.chamber_max:
            self.trip(f'Chamber {msg.data:.0f} psi, limit {self.chamber_max:.0f}')

    def on_lox(self, msg):
        if msg.data > self.lox_max:
            self.trip(f'LOX Upstream {msg.data:.0f} psi, limit {self.lox_max:.0f}')

    def on_fuel(self, msg):
        if msg.data > self.fuel_max:
            self.trip(f'Fuel Upstream {msg.data:.0f} psi, limit {self.fuel_max:.0f}')

    def on_muscle(self, msg):
        if msg.data < self.muscle_min:
            self.trip(f'Muscle Bus {msg.data:.0f} psi, minimum {self.muscle_min:.0f}')

    def trip(self, reason):
        if self.tripped or self.state not in ('ARMED', 'FIRING'):
            return
        if not self.abort_client.service_is_ready():
            self.get_logger().error('Abort service is not answering')
            return
        self.tripped = True
        self.get_logger().error(f'REDLINE: {reason}')
        future = self.abort_client.call_async(Trigger.Request())
        future.add_done_callback(self.on_abort_reply)

    def on_abort_reply(self, future):
        response = future.result()
        self.get_logger().warn(f'Abort reply: {response.success}, {response.message}')


def main(args=None):
    rclpy.init(args=args)
    node = RedlineMonitor()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    node.destroy_node()
    rclpy.try_shutdown()
