#!/usr/bin/env bash
set -euo pipefail
case "${1:-}" in
    tiago) f=robonix_manifest.yaml ;;
    go2) f=robonix_manifest.go2.yaml ;;
    *) echo 'usage: bash boot.sh tiago|go2' >&2; exit 2 ;;
esac
test ! -f rbnx-boot/state.json || { echo 'Stop existing deployment first' >&2; exit 1; }
exec env -i HOME="$HOME" PATH="$PATH" ROBONIX_HOME="${ROBONIX_HOME:?Set ROBONIX_HOME}" \
  ROBONIX_PROVIDER_BIND_HOST=127.0.0.1 VLM_API_KEY=none VLM_BASE_URL=http://127.0.0.1:9/v1 \
  VLM_MODEL=none PYTHONUNBUFFERED=1 rbnx boot -f "$f" --no-update-check -v
