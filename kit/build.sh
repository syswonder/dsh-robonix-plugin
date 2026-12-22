#!/usr/bin/env bash
set -euo pipefail
cd "${RBNX_PACKAGE_ROOT:-$PWD}"
root=$(cd .. && pwd)
caps=$(rbnx path capabilities)
runtime=$(rbnx path runtime-proto)
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
out=rbnx-build/codegen
mkdir -p "$stage/lib" "$stage/proto" "$out/proto_gen"
cp -R "$caps/lib/lifecycle" "$stage/lib/"
mkdir -p "$stage/contracts/navigation/navigate" "$stage/contracts/map"
cp "$caps/service/navigation/navigate.v1.toml" "$stage/contracts/navigation/"
cp "$caps/service/navigation/navigate/"{status,cancel}.v1.toml "$stage/contracts/navigation/navigate/"
cp "$caps/service/map/get_pose.v1.toml" "$stage/contracts/map/"
cp -R "$caps/lib/"{navigation,map,builtin_interfaces} "$stage/lib/"
cp -R "$caps/lib/common_interfaces/"{geometry_msgs,std_msgs} "$stage/lib/"
args=(--contracts "$stage/contracts")
for pkg in primitive navigation skill; do
    path="$root/$pkg/capabilities"
    args+=(-I "$path/lib" --contracts "$path")
done
robonix-codegen --lang proto -I "$stage/lib" --contracts "$caps/lifecycle" "${args[@]}" -o "$stage/proto"
python3 -m grpc_tools.protoc -I "$runtime" -I "$stage/proto" --python_out="$out/proto_gen" --grpc_python_out="$out/proto_gen" "$runtime/atlas.proto" "$stage/proto/"*.proto
robonix-codegen --lang mcp -I "$root/skill/capabilities/lib" --contracts "$root/skill/capabilities" -o "$out/robonix_mcp_types"
