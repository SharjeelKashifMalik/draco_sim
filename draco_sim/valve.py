import rclpy
from rclpy.node import Node
from std_msgs.msg import Bool


class Valve(Node):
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

        self.state_pub = self.create_publisher(Bool,f"/valves/{self.tag}/state", 10)
        self.timer = self.create_timer(0.1,self.publish_state)

        start = "OPEN" if self.is_open else "CLOSED"
        self.get_logger().info(f"Valve {self.tag} ready, starts {start}")

    def publish_state(self):
        msg = Bool()
        msg.data = self.is_open
        self.state_pub.publish(msg)


def main(args=None):
    rclpy.init(args=args)
    node = Valve()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    node.destroy_node()
    rclpy.try_shutdown()


    