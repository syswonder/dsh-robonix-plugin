"""Standalone loopback server for a package-local Robonix contract."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys

import grpc

sys.path.insert(0, str(Path(__file__).resolve().parent / "rbnx-build" / "package-proto"))
import robonix_contracts_pb2_grpc as rpc
import temperature_pb2 as messages


class Converter(rpc.RobonixServiceTemperatureConvertServicer):
    def Convert(self, request, context):
        if not request.HasField("input"):
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, "Celsius input required")
        degrees = request.input.value * 1.8 + 32
        return messages.Convert_Response(output=messages.Fahrenheit(value=degrees))


def serve():
    server = grpc.server(ThreadPoolExecutor(max_workers=2))
    rpc.add_RobonixServiceTemperatureConvertServicer_to_server(Converter(), server)
    port = server.add_insecure_port("127.0.0.1:0")
    server.start()
    return server, f"127.0.0.1:{port}"


if __name__ == "__main__":
    server, endpoint = serve()
    print(f"Temperature service listening on {endpoint}", flush=True)
    try:
        server.wait_for_termination()
    finally:
        server.stop(0).wait()
