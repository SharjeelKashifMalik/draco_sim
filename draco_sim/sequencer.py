import rclpy
from rclpy.node import Node
from std_msgs.msg import String
from std_srvs.srv import Trigger, SetBool
from rclpy.duration import Duration

CUTOFF_TIME = 7.90

VALVES = ["S1", "S2", "S4", "S5", "PB1", "PB2", "PB3", "PB4"]

TIMELINE = [
    (-3.00,"PB1",False),
    (-3.00,"PB3",False),
    (-3.00, "S1", True),
    (-3.00, "S2", True),
    (0.00, "S5", True),      # fuel purge on
    (0.10, "PB2", True),
    (0.40, "PB4", True),
    (1.00, "S5", False),
    (7.80, "S5", True),
    (7.80, "S4", True),
    (7.90, "PB2", False),
    (7.90, "S1", False),
    (7.90, "S2", False),
    (8.20, "PB4", False),
    (11.40, "S5", False),
    (11.40, "S4", False),
    (12.00, "PB1", True),    # vent LOX tank
    (12.00, "PB3", True),    # vent fuel tank
]

ABORT_STEPS = [
    ("PB2", False),
    ("PB4", False),
    ("S1", False),
    ("S2", False),
    ("S4", True),
    ("S5", True),
    ("PB1", True),
    ("PB3", True),

]
class Sequencer(Node):
    def __init__(self):
        super().__init__("sequencer")

        self.state = "IDLE"                                    # [1]

        # self.state_pub, a String publisher on "/sequencer/state"
        self.state_pub = self.create_publisher(String, "/sequencer/state",10)
        self.timer = self.create_timer(0.1, self.publish_state)
        self.step = 0
        self.fire_start = None
        self.seq_timer = self.create_timer(0.01, self.run_timeline)
        self.valve_clients = {}
        for tag in VALVES:
            self.valve_clients[tag] = self.create_client(SetBool, f"/valves/{tag}/set")
        self.start_srv = self.create_service(Trigger, "/sequencer/start", self.handle_start)   # [2]
        self.abort_srv = self.create_service(Trigger, "/sequencer/abort", self.handle_abort)
        self.get_logger().info("Sequencer ready, state is IDLE")

    
    def publish_state(self):
        msg = String()
        msg.data = self.state
        self.state_pub.publish(msg)


    def set_state(self, new_state):                            # [3]
        self.get_logger().info(f"State: {self.state} to {new_state}")
        self.state = new_state
        self.publish_state()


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

        not_ready = []
        for tag, client in self.valve_clients.items():
            if not client.service_is_ready():
                not_ready.append(tag)

        if not_ready:
            response.success = False
            response.message = f"Refused, valves not answering: {','.join(not_ready)}"
            return response

        self.set_state("ARMED")                                # [5]
        self.fire_start = self.get_clock().now() + Duration(seconds=3.0)
        self.step = 0
        response.success = True
        response.message = "Sequence armed"
        return response

    def handle_abort(self, request, response):
        if self.state not in ("ARMED", "FIRING"):
            response.success = False
            response.message = f"Refused, state is {self.state}"
            return response

        self.set_state("ABORT")
        for tag, open_it in ABORT_STEPS:
            self.get_logger().warn(f"ABORT {tag} open={open_it}")
            self.command_valve(tag, open_it)
        response.success = True
        response.message = "Abort sequence sent"
        return response


    def run_timeline(self):
        if self.state not in ("ARMED", "FIRING", "SAFING"):
            return
        t = (self.get_clock().now() - self.fire_start).nanoseconds/1e9
        if self.state == "ARMED" and t >= 0.0:
            self.set_state("FIRING")
        if self.state == "FIRING" and t >= CUTOFF_TIME:
            self.set_state("SAFING")
        while self.step < len(TIMELINE) and t >= TIMELINE[self.step][0]:
            step_time, tag, open_it = TIMELINE[self.step]
            self.get_logger().info(f"T{step_time:+.2f} {tag} open={open_it}")
            self.command_valve(tag, open_it)
            self.step += 1
        if self.step == len(TIMELINE):
            self.set_state("SAFE")


def main(args=None):
    rclpy.init(args=args)
    node = Sequencer()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    node.destroy_node()
    rclpy.try_shutdown()