#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
out=rbnx-build/package-proto
mkdir -p "$out"
robonix-codegen --lang proto -I capabilities/lib --contracts capabilities -o "$out"
python3 -m grpc_tools.protoc -I "$out" --python_out="$out" --grpc_python_out="$out" \
    "$out/temperature.proto" "$out/robonix_contracts.proto"
