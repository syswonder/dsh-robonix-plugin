# GPU simulation on a Linux host

The CLI uses Python's standard library. The persistent worker requires an editable EmbodiedOSWorld checkout with Filament-enabled MuJoCo, Pillow, USD and the selected robot assets. The default interpreter is `~/.venvs/embodiedosworld/bin/python`. Set `simPython` to another trusted absolute or home-relative interpreter path if needed. Preload assets as the remote user before starting. Startup allows 45 seconds.

Use a host with one available NVIDIA GPU, `nvidia-smi`, `vulkaninfo` (vulkan-tools) and `/usr/share/vulkan/icd.d/nvidia_icd.json`. Check GPU availability before starting. The worker restricts Vulkan to the NVIDIA driver and verifies the Vulkan device UUID matches the GPU selected through nvidia-smi. A missing GPU, driver or renderer fails startup. No software renderer is used.

## Choose a scene and a robot

Open **Simulation** and select a mobile robot. The worker reads the configured simulator’s registry and reports entries that expose a base. Open **Scene library** to create or save a scene. Select a saved scene and press **Start**. The camera list comes from the loaded model. Stop the preview before switching scenes or changing resolution.

In chat, ask DSH to run `sim.catalog` and `scene.list`, then use `sim.start` with a returned robot ID and either `savedScene` or an inline `sceneJSON` string. For example, [scene.v1](../knowledge/simulation.md) describes a room with lighting. Inspect `sim.status` first. An active preview survives a desktop restart.

| Mode | Filament preset | Resolution | JPEG |
| --- | --- | --- | --- |
| Quality (default) | quality, 4× MSAA on the tested backend | 1920 × 1080 | 94, 4:4:4 |
| Performance | fast | 1280 × 720 | 86, 4:2:0 |

Use `fast=true` for performance mode. Resolution is selected at startup. The desktop frame counter measures displayed frames, including transport and decoding.

## Controls

Use **Fly camera** to inspect the scene independently. In **Drive**, focus the viewport and use WASD or click the map. Space brakes. **Place robot** sets a ground-floor pose in metres and degrees. The tool uses radians. Pause freezes physics and reset restores the initial state. A navigation goal is accepted before arrival. Read back the pose to verify it.

Preview controls use simulator state and a local grid. Use the project's deployment manifest and provider logs for end-to-end Robonix verification. The preview does not provide SLAM.
