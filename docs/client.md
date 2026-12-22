# Robonix Client

Run the official [robonix-client](https://github.com/syswonder/robonix-client) separately on the DSH server at `127.0.0.1:7860`. Use Node.js 22.4+ with global WebSocket enabled. The plugin never launches the client. Only the DSH owner panel should dispatch these actions.

Open **Manage → Client**. Set the robot IP and Atlas port in **Open Client**. The SSH address in Settings is independent. Click **Connect** first. It reads `/api/defaults` and shows the configured Atlas target. This confirms client access only. Verify the robot and its surroundings before sending anything. Configure `ROBONIX_ROBOT_HOST` and `ROBONIX_ATLAS_PORT` when launching the client. A missing host or invalid port blocks submission. The client’s explicit Liaison endpoint and audio device defaults also apply. Browser-local settings and caller-supplied target overrides are ignored.

- `client.task` sends `{text}` to the configured robot. Tasks can cause physical motion.
- `client.voice` starts capture with the configured audio devices. `client.finish` submits recognized speech. `client.stop` ends capture without requesting submission.
- `client.abort` requests cancellation during an open stream. It can affect running plans and motion. Verify actual robot state independently. Disconnecting does not guarantee cancellation.
- `client.events` reads the last 12,000 characters of in-memory output. Poll while active. A successful dispatch indicates local acceptance only. Check subsequent events for results or errors.

One generated conversation ID and one active interaction are shared by owner tabs within a DSH server process. Restarting DSH clears the transcript and session ID. No automatic retries are issued.

Under **Manage → Client**, **Check system** reads the official Client's `GET /api/system`. The agent can request the same read-only snapshot via `robonix_client` with `client.system`. The plugin reads the launch target from `GET /api/defaults` and passes it to the system query. Compare its endpoint with your intended deployment. The response includes counts and up to 64 provider IDs and states. The agent cannot access the voice stream or task transcript.
