#!/usr/bin/env python3
"""Generate bindings with python3 execute.py --generate, then run python3 execute.py."""
import argparse
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import uuid

import grpc

GEN = Path(__file__).resolve().parent / ".exec-gen"
sys.path.insert(0, str(GEN))


def generate(source):
    if source is None:
        paths = list((Path(os.environ["ROBONIX_HOME"]).parent / "target/release/build").glob(
            "robonix-executor-*/out/robonix_contracts.proto"))
        if len(paths) != 1:
            raise ValueError("Specify --proto-dir pointing to the Executor build's out directory")
        source = paths[0].parent
    GEN.mkdir(exist_ok=True)
    command = [sys.executable, "-m", "grpc_tools.protoc", "-I."]
    subprocess.run(command + [f"--python_out={GEN}", *sorted(p.name for p in source.glob("*.proto"))],
                   cwd=source, check=True)
    subprocess.run(command + [f"--grpc_python_out={GEN}", "robonix_contracts.proto"],
                   cwd=source, check=True)


def guide_plan():
    import pilot_pb2 as pilot
    uid = uuid.uuid4().hex
    plan = pilot.Plan(plan_id="guide-" + uid, session_id=uid, round=1, root_index=0)
    node = plan.nodes.add(node_kind=2, op_id="guide", description="Dispatch mission")
    node.call.call_id = "guide-call"
    node.call.provider_id = "dispatch_skill"
    node.call.contract_id = "robonix/skill/dispatch/guide"
    node.call.args_json = json.dumps({"destination": Path("job.json").read_text()})
    return plan


def result(plan, events):
    from executor_pb2 import RtdlEvent
    from pilot_pb2 import RtdlNodeState
    output = None
    for event in events:
        if event.event_kind == RtdlEvent.NODE_STATE:
            state = event.node_state
            if state.plan_id != plan.plan_id or state.node_index != 0:
                raise ValueError("Unexpected node identity")
            leaf = state.leaf_result
            if state.state in (RtdlNodeState.FAILED, RtdlNodeState.CANCELED, RtdlNodeState.TIMEOUT):
                raise ValueError(leaf.error or state.operator_detail or f"Guide failed ({state.state})")
            if state.state == RtdlNodeState.SUCCEEDED:
                if not leaf.success or leaf.call_id != plan.nodes[0].call.call_id:
                    raise ValueError(leaf.error or "Invalid guide result")
                output = json.loads(leaf.output)
        elif event.event_kind == RtdlEvent.PLAN_COMPLETE:
            done = event.plan_complete
            if done.plan_id != plan.plan_id or done.any_failed:
                raise ValueError("Plan failed or mismatched")
            if not isinstance(output, dict) or output.get("outcome") != "completed" or not isinstance(output.get("details"), str):
                raise ValueError(f"Completion unconfirmed: {output!r}")
            return output
    raise ValueError("Executor stream ended before PLAN_COMPLETE")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--generate", action="store_true", help="Generate bindings and exit without execution")
    parser.add_argument("--proto-dir", type=Path)
    parser.add_argument("--executor", default="127.0.0.1:59744")
    parser.add_argument("--timeout", type=float, default=180)
    args = parser.parse_args()
    if args.generate:
        generate(args.proto_dir)
        return
    if not math.isfinite(args.timeout) or args.timeout <= 0:
        parser.error("timeout must be finite and positive")
    from robonix_contracts_pb2_grpc import RobonixSystemExecutorExecuteStub
    plan = guide_plan()
    print(f"Submitting {plan.plan_id} to {args.executor}", file=sys.stderr, flush=True)
    with grpc.insecure_channel(args.executor) as channel:
        events = RobonixSystemExecutorExecuteStub(channel).Execute(plan, timeout=args.timeout)
        print(json.dumps(result(plan, events), ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, grpc.RpcError) as exc:
        sys.exit(f"Executor error: {exc}")
