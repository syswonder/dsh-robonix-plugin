# TIAGo library through Robonix

This Linux example follows [Robonix services on simulated robots](https://github.com/enkerewpo/EmbodiedOSWorld/blob/main/docs/robonix-services.md). The official EOW ROS 2 bridge feeds eight simulated primitive instances and the stock mapping, Nav2 and arm manipulation services. It runs separately from the DSH simulation worker. Stop that worker before reserving the GPU.

Use an idle, trusted simulation host with no other ROS participants on domain 97. Docker uses host networking and IPC. The wrapper checks reserved container names and loopback ports before launch. The upstream launchers can remove same-name containers, so keep the host reserved throughout. The VLM settings are inert placeholders. No language commands are needed.

Follow the linked guide to prepare the EOW virtual environment, ROS 2 image and prebuilt library deployment. Set these paths in both launch terminals if they differ from the defaults.

```bash
export EOW_HOME="$HOME/EmbodiedOSWorld"
export EOW_PRIMITIVES="$HOME/primitive-embodiedosworld-rbnx"
export ROBONIX_HOME="$HOME/.robonix"
export RBNX_BIN="$HOME/.cargo/bin"
```

From the repository root, check the installed EOW venv, Robonix source build, local Docker images, cached manifests and ports.

```bash
examples/bridge/library.sh check
```

Check `nvidia-smi` for existing graphics and compute work. The script selects the sole NVIDIA device by UUID and requires Filament with the NVIDIA Vulkan driver. Its compute-process guard alone cannot detect other graphics clients. In terminal A run

```bash
examples/bridge/library.sh world
```

Wait for the robot state publisher. In terminal B run

```bash
examples/bridge/library.sh services
```

The services command waits for one odometry message, then copies the prebuilt library deployment cache into a fresh directory under `~/.local/state/robonix-dsh/bridge/` and boots with update checks disabled. Allow about 2.4 GiB per run plus recordings. Watch for warnings about local changes in the source cache. Preserve its deployment lock and logs when comparing results. Rebuilding from branch heads can change behavior.

In terminal C inspect a sensor message without sending motion commands.

```bash
docker exec eow_ros2 bash -c 'source /eow/ros2/install/setup.bash && timeout 10 ros2 topic echo --once /camera/head/color/image_raw sensor_msgs/msg/Image --no-arr'
```

Stop terminal B with Ctrl+C and wait for shutdown before stopping A with Ctrl+C. Check `docker ps` for leftovers. The check command tests prerequisites only. An active provider does not demonstrate route completion or a scored episode.
