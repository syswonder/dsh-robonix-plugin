"""Exercise a built Stargazer package against a private local Atlas."""
import asyncio
from contextlib import contextmanager
import json
import os
from pathlib import Path
import signal
import socket
import subprocess
import sys
import time

import grpc
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client


@contextmanager
def running(*command, **options):
    proc = subprocess.Popen(command, start_new_session=True, **options)
    try:
        yield proc
    finally:
        if proc.poll() is None:
            os.killpg(proc.pid, signal.SIGINT)
            try:
                proc.wait(timeout=6)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGTERM)
                proc.wait(timeout=5)


def run_provider(package, callback):
    package = Path(package).resolve()
    sys.path.insert(0, str(package / "rbnx-build/codegen/proto_gen"))
    import lifecycle_pb2
    import robonix_contracts_pb2_grpc

    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        endpoint = f"127.0.0.1:{sock.getsockname()[1]}"
    caps = subprocess.check_output(["rbnx", "path", "capabilities"], text=True).strip()
    with running("robonix-atlas", "--listen", endpoint, "--capabilities",
                 f"{caps},{package}/capabilities") as atlas:
        with grpc.insecure_channel(endpoint) as channel:
            grpc.channel_ready_future(channel).result(timeout=10)
        if atlas.poll() is not None:
            raise RuntimeError("Atlas exited")
        # Keep the provider in our process group. rbnx start detaches its child.
        generated = package / "rbnx-build/codegen"
        env = dict(os.environ, ROBONIX_ATLAS=endpoint, ROBONIX_PROVIDER_BIND_HOST="127.0.0.1",
                   RBNX_PACKAGE_ROOT=str(package),
                   PYTHONPATH=os.pathsep.join([str(generated / "proto_gen"),
                                              str(generated / "robonix_mcp_types"),
                                              os.getenv("PYTHONPATH", "")]))
        with running("bash", "scripts/start.sh", cwd=package, env=env) as skill:
            for _ in range(100):
                if skill.poll() is not None:
                    raise RuntimeError("Stargazer exited")
                state = json.loads(subprocess.check_output(
                    ["rbnx", "inspect", "--server", endpoint], timeout=5))
                registered = state["providers"].get("stargazer", {}).get("endpoints", [])
                if any(e["contract_id"] == "robonix/skill/stargazer/next_action" for e in registered):
                    break
                time.sleep(0.15)
            else:
                raise TimeoutError("Stargazer registration")
            provider = state["providers"]["stargazer"]
            endpoints = {e["contract_id"]: e["endpoint"] for e in provider["endpoints"]}
            print("Atlas registration", provider["registration_id"], endpoints)
            with grpc.insecure_channel(endpoints["robonix/lifecycle/driver"]) as channel:
                driver = robonix_contracts_pb2_grpc.RobonixLifecycleDriverStub(channel)
                for command, expected in [(0, "inactive"), (1, "active")]:
                    reply = driver.Driver(lifecycle_pb2.Driver_Request(
                        command=command, config_json="{}"), timeout=5, wait_for_ready=True)
                    print("Driver", reply)
                    if not reply.ok or reply.state != expected:
                        raise RuntimeError(reply.error)
                return asyncio.run(callback(endpoints["robonix/skill/stargazer/next_action"]))


async def next_action(session, stage, floor, moving, door):
    args = dict(stage=stage, floor=floor, moving=moving, door=door)
    result = await asyncio.wait_for(session.call_tool("next_action", args), 10)
    if result.isError:
        raise RuntimeError(str(result))
    return json.loads(result.content[0].text)["action"]


async def check(url):
    async with streamablehttp_client(url) as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tool, = (await session.list_tools()).tools
            if tool.name != "next_action":
                raise RuntimeError(tool.name)
            for stage, floor, moving, door, expected in [
                ("outside", 2, True, "closed", "approach"),
                ("lobby", 2, False, "open", "call"),
                ("lobby", 1, False, "open", "enter"),
                ("cabin", 1, False, "open", "ride"),
                ("cabin", 2, True, "closed", "wait"),
                ("cabin", 2, False, "open", "exit"),
                ("lounge", 2, False, "closed", "done"),
            ]:
                args = dict(stage=stage, floor=floor, moving=moving, door=door)
                action = await next_action(session, **args)
                if action != expected:
                    raise RuntimeError(f"{args} expected {expected}, got {action}")
                print(tool.name, args, "=>", expected)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: atlas_smoke.py PATH_TO_BUILT_STARGAZER")
    run_provider(sys.argv[1], check)
