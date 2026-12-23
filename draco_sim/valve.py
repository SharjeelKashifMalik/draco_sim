import rclpy
from rclpy.node import Node
from std_msgs.msg import Bool
from std_srvs.srv import SetBool


class Valve(Node):
    """Simulates one valve that opens or closes on command after a short delay."""

    def __init__(self):
        super().__init__("valve")

        # Parameters: settings chosen when the node is started
        self.declare_parameter("tag", "PB2")
        self.declare_parameter("normally_open", False)
        self.declare_parameter("actuation_delay_s", 0.3)

        self.tag = self.get_parameter("tag").value
        self.normally_open = self.get_parameter("normally_open").value
        self.delay = self.get_parameter("actuation_delay_s").value

        # A valve starts in its normal (unpowered) position
        self.is_open = self.normally_open
        self.target = self.is_open
        self.move_timer = None

        self.state_pub = self.create_publisher(Bool, f"/valves/{self.tag}/state", 10)
        self.timer = self.create_timer(0.1, self.publish_state)

        self.set_srv = self.create_service(SetBool, f"/valves/{self.tag}/set", self.handle_set)

        start = "OPEN" if self.is_open else "CLOSED"
        self.get_logger().info(f"Valve {self.tag} ready, starts {start}")

    def publish_state(self):
        msg = Bool()
        msg.data = self.is_open
        self.state_pub.publish(msg)

    def handle_set(self, request, response):
        word = "OPEN" if request.data else "CLOSED"

        if request.data == self.target:
            response.success = True
            response.message = f"{self.tag} already {word}"
            return response

        self.target = request.data
        if self.move_timer is not None:
            self.move_timer.cancel()
            self.destroy_timer(self.move_timer)
        self.move_timer = self.create_timer(self.delay, self.finish_move)
        self.get_logger().info(f"{self.tag} commanded {word}, moving ({self.delay} s)")

        response.success = True
        response.message = f"{self.tag} moving to {word}"
        return response

    def finish_move(self):
        self.move_timer.cancel()
        self.destroy_timer(self.move_timer)
        self.move_timer = None
        self.is_open = self.target
        word = "OPEN" if self.is_open else "CLOSED"
        self.get_logger().info(f"{self.tag} now {word}")


def main(args=None):
    rclpy.init(args=args)
    node = Valve()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    node.destroy_node()
    rclpy.try_shutdown()
