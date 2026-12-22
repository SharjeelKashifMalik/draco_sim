import rclpy
from rclpy.node import Node
from std_msgs.msg import String
from std_srvs.srv import Trigger, SetBool


VALVES = ["S5"]

class Sequencer(Node):
    def __init__(self):
        super().__init__("sequencer")

        self.state = "IDLE"                                    # [1]

        # self.state_pub, a String publisher on "/sequencer/state"
        self.state_pub = self.create_publisher(String, "/sequencer/state",10)
        # YOU 2: self.timer, calls self.publish_state every 0.1 s
        self.timer = self.create_timer(0.1, self.publish_state)
        self.valve_clients = {}
        for tag in VALVES:
            self.valve_clients[tag] = self.create_client(SetBool, f"/valves/{tag}/set")
        self.start_srv = self.create_service(Trigger, "/sequencer/start", self.handle_start)   # [2]
        self.get_logger().info("Sequencer ready, state is IDLE")

    # publish_state(self): make a String, set .data to self.state, publish it
    def publish_state(self):
        msg = String()
        msg.data = self.state
        self.state_pub.publish(msg)


    def set_state(self, new_state):                            # [3]
        self.get_logger().info(f"State: {self.state} to {new_state}")
        self.state = new_state

    def command_valve(self, tag, open_it):
        client = self.valve_clients[tag]
        if not client.service_is_ready():
            self.get_logger().error(f"{tag} is not answering")
            return
        request = SetBool.Request()
        request.data = open_it
        future = client.call_async(request)
        future.add_done_callback(self.on_valve_reply)

    def on_valve_reply(self,future):
            response = future.result()
            self.get_logger().info(response.message)

    def handle_start(self, request, response):
        if self.state != "IDLE":                               # [4]
            response.success = False
            response.message = f"Refused, state is {self.state}"
            return response

        self.set_state("ARMED")                                # [5]
        self.command_valve("S5", True)
        response.success = True
        response.message = "Sequence armed"
        return response


def main(args=None):
    rclpy.init(args=args)
    node = Sequencer()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    node.destroy_node()
    rclpy.try_shutdown()