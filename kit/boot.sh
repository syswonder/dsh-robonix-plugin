#!/usr/bin/env bash
set -euo pipefail
f="${2:?Supply the deployment manifest}"
test ! -f rbnx-boot/state.json || { echo 'Stop existing deployment first' >&2; exit 1; }
exec env -i HOME="$HOME" PATH="$PATH" ROBONIX_HOME="${ROBONIX_HOME:?Set ROBONIX_HOME}" \
  ROBONIX_PROVIDER_BIND_HOST=127.0.0.1 VLM_API_KEY=none VLM_BASE_URL=http://127.0.0.1:9/v1 \
  VLM_MODEL=none PYTHONUNBUFFERED=1 rbnx boot -f "$f" --no-update-check -v
