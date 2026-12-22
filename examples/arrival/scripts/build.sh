#!/usr/bin/env bash
set -euo pipefail
cd "${RBNX_PACKAGE_ROOT:-$(dirname "$0")/..}"
# Generate just this package and the shared provider lifecycle.
caps=$(rbnx path capabilities)
runtime=$(rbnx path runtime-proto)
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
out=rbnx-build/codegen
mkdir -p "$stage/lib" "$stage/proto" "$out/proto_gen"
cp -R "$caps/lib/lifecycle" "$stage/lib/"
robonix-codegen --lang proto -I "$stage/lib" -I capabilities/lib \
    --contracts "$caps/lifecycle" --contracts capabilities -o "$stage/proto"
python3 -m grpc_tools.protoc -I "$runtime" -I "$stage/proto" \
    --python_out="$out/proto_gen" --grpc_python_out="$out/proto_gen" \
    "$runtime/atlas.proto" "$stage/proto/"*.proto
robonix-codegen --lang mcp -I capabilities/lib --contracts capabilities \
    -o "$out/robonix_mcp_types"
