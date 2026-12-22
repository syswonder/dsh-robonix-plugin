# Check Stargazer through Atlas and MCP

Run this from the harness checkout on Linux after generating the Stargazer
lesson and implementing its route function. Use the Robonix environment with
`rbnx`, `robonix-atlas`, `robonix-codegen`, the Python MCP SDK and gRPC
installed. The CLI must resolve the source tree via `rbnx path capabilities`.

```bash
pkg="$HOME/Code/stargazer-demo/skills/stargazer"
rbnx build -p "$pkg" --no-update-check
python3 examples/stargazer/scripts/atlas_smoke.py "$pkg"
```

The script starts a temporary Atlas on loopback, runs the package's
`scripts/start.sh` with its generated Python bindings and discovers both
endpoints through `rbnx inspect`. It sends INIT and ACTIVATE over gRPC,
checks for inactive and active states, then calls the provider's
`next_action` tool over MCP Streamable HTTP. Seven fixed sensor readings
must produce `approach → call → enter → ride → wait → exit → done`.
The script stops its provider and Atlas on exit.

This check exercises the provider without a simulator, GPU or Soma deployment.
To supply live sensor data, call `run_provider(package, callback)` from
synchronous code. The async callback receives the discovered MCP URL. See
`check` for session setup and `next_action` for a single request.
