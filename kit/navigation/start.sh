#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
out="$PWD/rbnx-build/codegen"
export PYTHONPATH="$(rbnx path robonix-api):$PWD/..:$out/proto_gen:$out/robonix_mcp_types:${PYTHONPATH:-}"
exec python3 -B provider.py
