"""Exercise the generated skill provider against the plugin's twilight simulator."""
import json
import math
from pathlib import Path
import socket
import time
from stargazer.main import route, RouteState

def rpc(action="sim.status", **args):
    with socket.socket(socket.AF_UNIX) as conn:
        conn.settimeout(10)
        conn.connect(str(Path.home()/".local/state/robonix-dsh/simulation.sock"))
        conn.sendall(json.dumps([action, args]).encode()+b"\n")
        state=json.load(conn.makefile("rb"))
    if not state.get("ok") or state.get("paused") or not state.get("lift"):
        raise RuntimeError(state.get("error") or "Start the twilight scene from its initial pose")
    return state

def choose(stage):
    s=rpc()
    lift=s["lift"]
    decision=route(RouteState(stage=stage, floor=lift["floor"], moving=lift["moving"], door=lift["door"])).action
    print(stage,decision,round(s["x"],2),round(s["z"],2),lift,flush=True)
    return decision

def wait(test):
    deadline=time.monotonic()+150
    while time.monotonic()<deadline:
        if test(rpc()):return
        time.sleep(.15)
    raise TimeoutError("Motion timed out")

def drive(x):
    rpc("sim.goal",x=x,y=0)
    wait(lambda s:math.hypot(s["x"]-x,s["y"])<.05)

def lift(floor):
    rpc("sim.goal",liftFloor=floor)
    wait(lambda s:s["lift"]["floor"]==floor and not s["lift"]["moving"] and s["lift"]["door"]=="open")

def expect(stage,action):
    if choose(stage)!=action:raise RuntimeError("Unexpected skill decision at "+stage)

if __name__=="__main__":
    initial=rpc()
    if math.hypot(initial["x"],initial["y"])>.1 or initial["z"]>1:
        raise RuntimeError("Reset the twilight scene first")
    expect("outside","approach")
    drive(4.6)
    if choose("lobby")=="call":lift(1)
    expect("lobby","enter")
    drive(6.6)
    expect("cabin","ride")
    lift(2)
    expect("cabin","exit")
    drive(4)
    if rpc()["z"]<3:raise RuntimeError("Robot failed to reach floor 2")
    expect("lounge","done")
