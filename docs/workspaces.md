# Project templates

Use **Manage** for the configured source tree, package manifests and deployments. **Workspaces** is optional. It copies a selected template directory from the remote project into a new workspace under the SSH user's local state directory. Use only a trusted template. Its code can run with the SSH user's privileges. A copied directory is not a sandbox.

Create a directory in your project and add a `workspace.json` file.

```json
{
  "targets": {"lab": "robonix_manifest.lab.yaml"},
  "editable": ["service.py", "tests.py"],
  "required": ["service.py", "tests.py"],
  "build": "build.py",
  "runner": "run.py"
}
```

Supply your manifest and both Python scripts. Use existing parent directories for editable files. The worker runs the build with Python 3 in the copied directory and checks that sources stayed unchanged. Put generated files under `rbnx-build`. The runner receives the target ID and relative manifest path. It must handle cancellation via `.cancel` and update `evidence/<target>.json` atomically, preserving the initial source digest. Report `state` and `passed` with any project-specific details. A runner that exits without updating its record leaves the result incomplete.

Ask DSH to call `dev.create` with a unique name and the project-relative template directory. Use `dev.inspect` for available targets, editable files and results, then `dev.write` or `dev.patch`, `dev.build` and `dev.run` with the selected target as `robot`. Read back the result. Run scripts only after reviewing the template. Workspaces made before template support remain readable. Create a fresh workspace to use the new build and run contract.

The [example template](../kit/workspace.json) defines its own services, robot descriptions and test procedure. These files stay in the repository.
