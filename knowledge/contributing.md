# Contributing to Robonix

Use the active checkout's `AGENTS.md`, `CONTRIBUTING.md`, component `README.md`, and CI workflows as the source of truth. This guide covers `syswonder/robonix` (`dev` branch, 1.2 monorepo layout: `system/`, `tools/`, `capabilities/`, `pylib/`, `primitives/`, `services/`, `skills/`, `robots/`) and `syswonder/robonix-client` (`main` branch).

1. Inspect the Git root, branch, upstream, and local changes before editing. Preserve existing work. Reproduce bugs with a minimal failing test and capture exact error output without secrets.
2. For `syswonder/robonix` (`dev`):
   - Trace failing contracts across producer and consumer in `capabilities/{primitive,service,system}/` and `capabilities/lib/`.
   - Use Rust 2024, `rustfmt`, `clippy` with warnings denied, `snake_case` functions, `CamelCase` types, and 4-space Python indentation.
   - Add `MulanPSL-2.0` SPDX headers to new original source files (after any shebang).
   - Run focused crate/package tests plus `make build`, `make check`, and `cargo test --workspace --all-targets`.
   - For package/skill/service changes, verify `rbnx validate`, `rbnx build -p <pkg>`, unit tests (`pytest`/`unittest`), and live Atlas registration (`rbnx inspect` / `rbnx tools` / `rbnx logs`).
3. For `syswonder/robonix-client` (`main`):
   - Run Python unit tests (`pytest` / `unittest`) and frontend build + unit/visual checks (`cd frontend && npm run build`).
   - Verify desktop and mobile viewports, dark/light themes, reconnection, and cancellation without leaking tokens or voice data.
4. Review staged, unstaged, and untracked files, generated bindings, compatibility, and rollback impact. Use Conventional Commits in imperative mood. A human contributor reviews and accepts responsibility for every commit and PR.
5. Use `robonix_contribute` (`stage: "pr"`) to assemble a structured PR draft with verified evidence. Never auto-publish, force-push, or merge without explicit user approval.
