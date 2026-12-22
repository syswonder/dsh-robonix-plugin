"""Drive the EOW preview from decisions made by a registered Robonix provider."""
import asyncio
import json
import math
from pathlib import Path
import socket
import time

from atlas_smoke import run_provider, next_action
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

PACKAGE = Path(__file__).resolve().parents[1]


def rpc(action="sim.status", **args):
    with socket.socket(socket.AF_UNIX) as conn:
        conn.settimeout(10)
        conn.connect(str(Path.home()/".local/state/robonix-dsh/simulation.sock"))
        conn.sendall(json.dumps([action, args]).encode()+b"\n")
        state = json.load(conn.makefile("rb"))
    if not state.get("ok") or state.get("paused") or state.get("preset") != "twilight":
        raise RuntimeError(state.get("error") or "Start the twilight scene from its initial pose")
    return state


async def wait_for(predicate):
    deadline = time.monotonic() + 75
    while time.monotonic() < deadline:
        if predicate(rpc()):
            return
        await asyncio.sleep(.1)
    raise TimeoutError("Motion timed out")


async def drive(goal):
    rpc("sim.goal", goal=goal)
    await wait_for(lambda s: math.hypot(s["x"]-goal[0], s["y"]-goal[1]) < .05)


async def move_lift(floor):
    rpc("sim.goal", liftFloor=floor)
    await wait_for(lambda s: s["lift"]["floor"] == floor and not s["lift"]["moving"]
                   and s["lift"]["door"] == "open")


async def execute(url):
    points = json.loads((PACKAGE / "scripts/waypoints.json").read_text())
    stage = "outside"
    async with streamablehttp_client(url) as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()
            for _ in range(60):
                state = rpc()
                lift = state["lift"]
                action = await next_action(session, stage, lift["floor"], lift["moving"], lift["door"])
                print(stage, action, round(state["x"], 3), round(state["z"], 3), flush=True)
                open_floor = lift["floor"] if not lift["moving"] and lift["door"] == "open" else None
                if action == "wait":
                    await asyncio.sleep(.25)
                elif action == "approach" and stage == "outside":
                    await drive(points["lobby"])
                    stage = "lobby"
                elif action == "call" and stage == "lobby":
                    await move_lift(1)
                elif action == "enter" and stage == "lobby" and open_floor == 1:
                    await drive(points["cabin"])
                    stage = "cabin"
                elif action == "ride" and stage == "cabin" and lift["floor"] == 1:
                    await move_lift(2)
                elif action == "exit" and stage == "cabin" and open_floor == 2:
                    await drive(points["lounge"])
                    stage = "lounge"
                elif action == "done" and stage == "lounge" and state["z"] > 3:
                    return
                else:
                    raise RuntimeError(f"Invalid action {action} in {stage} with {lift}")
    raise TimeoutError("Decision budget exhausted")


if __name__ == "__main__":
    initial = rpc()
    if math.hypot(initial["x"], initial["y"]) > .1 or initial["z"] > 1:
        raise RuntimeError("Reset the twilight scene first")
    run_provider(PACKAGE, execute)
