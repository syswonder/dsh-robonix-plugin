"""ROS-free Robonix services for the local MuJoCo world."""
from pathlib import Path

from robonix_api import Primitive
import eosbase_pb2 as pb
from simulation import rpc

BASE = "robonix/primitive/eos"
provider = Primitive(id="eos", namespace=BASE, pkg_root=Path(__file__).resolve().parent)


def call(action, **args):
    reply = rpc(action, args)
    if reply is None:
        raise RuntimeError("Start the local EOS simulation first")
    return reply


@provider.grpc(BASE + "/sense")
def sense(request):
    state = call("sim.sense" if request.input.include_scan else "sim.status")
    if not state["ok"]:
        raise RuntimeError(state["error"])
    elevator = state["lift"] or {}
    return pb.Sense_Response(output=pb.SenseOutput(
        x=state["x"], y=state["y"], z=state["z"], yaw=state["yaw"],
        scan=state.get("scan", []), robot=state["robot"],
        has_lift=state["lift"] is not None, floor=elevator.get("floor", 0),
        moving=elevator.get("moving", False), door=elevator.get("door", ""),
    ))


@provider.grpc(BASE + "/twist")
def twist(request):
    cmd = request.input
    reply = call("sim.twist", drive=[cmd.linear, cmd.angular])
    return pb.Twist_Response(output=pb.TwistOutput(accepted=reply["ok"]))


@provider.grpc(BASE + "/lift")
def lift(request):
    reply = call("sim.lift", floor=request.input.floor)
    return pb.Lift_Response(output=pb.LiftOutput(accepted=reply["ok"]))


if __name__ == "__main__":
    provider.run()
