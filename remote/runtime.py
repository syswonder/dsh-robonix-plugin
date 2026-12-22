"""One JSON request per invocation, on the trusted Linux development host."""
import fcntl
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time

LIMIT = 32768


def require(condition, message):
    if not condition:
        raise ValueError(message)


def inside(root, relative):
    path = Path(relative)
    require(not path.is_absolute() and ".." not in path.parts, "expected relative project path")
    target = (root / path).resolve()
    require(target == root or root in target.parents, "path escapes project")
    return target


def tail(stream):
    stream.seek(max(0, stream.seek(0, 2) - LIMIT))
    return stream.read().decode(errors="replace")


def read_log(path):
    if not path.is_file():
        return ""
    with path.open("rb") as stream:
        return tail(stream)


def run(args, cwd):
    with tempfile.TemporaryFile() as stream:
        result = subprocess.run(args, cwd=cwd, stdin=subprocess.DEVNULL,
                                stdout=stream, stderr=subprocess.STDOUT)
        return dict(ok=result.returncode == 0, output=tail(stream),
                    error=f"{args[1]} exited {result.returncode}" if result.returncode else "")


def source_info(root):
    def git(*args):
        with tempfile.TemporaryFile() as stream:
            proc = subprocess.run(["git", "--no-optional-locks", *args], cwd=root,
                                  stdin=subprocess.DEVNULL, stdout=stream,
                                  stderr=subprocess.DEVNULL, timeout=3)
            return tail(stream).strip() if proc.returncode == 0 else None

    branch, revision, dirty = "", "", None
    try:
        branch = git("symbolic-ref", "--short", "-q", "HEAD") or ""
        revision = git("rev-parse", "--short", "--verify", "HEAD") or ""
        status = git("status", "--porcelain", "--ignore-submodules=all")
        if status is not None:
            dirty = bool(status)
    except (OSError, subprocess.TimeoutExpired):
        pass
    return dict(branch=branch, revision=revision, dirty=dirty)


def inventory(root):
    info = source_info(root)
    skip = {"node_modules", "target", "__pycache__", "rbnx-build", "rbnx-boot", "venv"}
    pending, manifests, packages = [root], [], []
    remaining = 50000
    truncated = False
    while pending and remaining:
        directory = pending.pop()
        with os.scandir(directory) as entries:
            for entry in entries:
                if not remaining:
                    truncated = True
                    break
                remaining -= 1
                if entry.name.startswith(".") or entry.is_symlink():
                    continue
                relative = Path(entry.path).relative_to(root)
                if entry.is_dir(follow_symlinks=False):
                    if entry.name not in skip:
                        if len(relative.parts) <= 12:
                            pending.append(Path(entry.path))
                        else:
                            truncated = True
                elif entry.is_file(follow_symlinks=False):
                    if entry.name == "package_manifest.yaml":
                        packages.append(str(relative.parent))
                    elif re.fullmatch(r"robonix_manifest(\..+)?\.ya?ml", entry.name):
                        manifests.append(str(relative))
    truncated |= bool(pending) or max(len(manifests), len(packages)) > 256
    manifests, packages = sorted(manifests)[:256], sorted(packages)[:256]
    output = f"{len(manifests)} deployments, {len(packages)} packages"
    if truncated:
        output += " (partial scan)"
    return dict(info, ok=True, output=output, manifests=manifests, packages=packages,
                truncated=truncated)


def package_process(action, pkg, cli, root):
    directory = pkg / "rbnx-boot"
    private = directory / ".dsh-package"
    for path in (directory, private):
        require(not path.is_symlink(), "linked package runtime directory")
        path.mkdir(mode=0o700, exist_ok=True)
    owner, log, lockfile = private / "owner.json", private / "start.log", private / "lock"
    require(not any(p.is_symlink() for p in (owner, log, lockfile)), "linked package files")
    with lockfile.open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if action == "project.logs":
            return dict(output=read_log(log))
        pid = owned(owner, pkg, cli)
        result = dict(running=bool(pid), pid=pid or None)
        if pid:
            require(pid > 1 and os.getsid(pid) == pid and os.getpgid(pid) == pid,
                    "package session mismatch")
        if action == "project.status" or (action == "project.start" and pid):
            return dict(result, output=f"Running (PID {pid})" if pid else "Stopped")
        if action == "project.stop":
            if not pid:
                return dict(result, output="Already stopped")
            require(owned(owner, pkg, cli) == pid, "package identity changed")
            os.killpg(pid, signal.SIGTERM)
            for _ in range(50):
                if not owned(owner, pkg, cli):
                    return dict(running=False, pid=None, output="Stopped")
                time.sleep(0.1)
            return dict(result, ok=False, error="Package still running. Check logs.")
        require(action == "project.start", "unknown package action")
        require((pkg / "package_manifest.yaml").is_file(), "missing package manifest")
        with log.open("wb") as stream:
            child = subprocess.Popen([cli, "start", "-p", pkg], cwd=root,
                                     stdin=subprocess.DEVNULL, stdout=stream,
                                     stderr=subprocess.STDOUT, start_new_session=True)
        ticket = dict(pid=child.pid, ticks=ticks(child.pid), manifest=str(pkg), cli=cli)
        with tempfile.NamedTemporaryFile(mode="w", dir=private, delete=False) as temp:
            json.dump(ticket, temp)
        os.replace(temp.name, owner)
        try:
            code = child.wait(timeout=0.5)
        except subprocess.TimeoutExpired:
            return dict(running=True, pid=child.pid, output=read_log(log))
        return dict(ok=code == 0, error=f"start exited {code}" if code else "",
                    output=read_log(log))


def project(action, config, cli, root):
    if action == "project.new":
        name, kind = config["name"], config.get("kind", "service")
        require(re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,63}", name), "invalid package name")
        require(kind in ("primitive", "service", "skill"), "invalid package kind")
        inside(root, kind + "s/" + name)
        return run([cli, "package-new", name, "-t", kind], root)

    pkg = inside(root, config.get("package") or ".")
    require(pkg.is_dir(), "missing package directory")
    if action in ("project.start", "project.status", "project.stop", "project.logs"):
        require(config.get("package"), "select a package first")
        return package_process(action, pkg, cli, root)
    if action == "project.build":
        if not config.get("package") and not (root / "package_manifest.yaml").exists():
            manifest = deployment(root, config)
            return run([cli, "build", "-f", manifest, "--no-update-check"], root)
        return run([cli, "build", "-p", pkg, "--no-update-check"], root)
    if action == "project.codegen":
        scope = config.get("codegen_scope") or "global"
        require(scope in ("package", "global"), "invalid codegen_scope")
        if scope == "package":
            caps = inside(pkg, "capabilities")
            lib = inside(pkg, "capabilities/lib")
            require(lib.is_dir() and any(caps.rglob("*.toml")),
                    "package codegen requires capabilities/lib and contract TOMLs")
            out = inside(pkg, "rbnx-build/package-proto")
            out.mkdir(parents=True, exist_ok=True)
            return run(["robonix-codegen", "--lang", "proto", "-I", lib,
                        "--contracts", caps, "-o", out], pkg)
        return run([cli, "codegen", "-p", pkg], root)
    require(action in ("project.validate", "project.test"), "unknown project action")
    result = run([cli, "validate", pkg], root)
    if action == "project.test" and result["ok"]:
        if not (pkg / "tests").is_dir():
            return dict(ok=False, output=result["output"], error="No tests/ directory")
        tests = run([sys.executable, "-m", "unittest", "discover", "-s", "tests"], pkg)
        if "Ran 0 tests in " in tests["output"]:
            tests.update(ok=False, error="No tests discovered")
        tests["output"] = (result["output"] + "\n" + tests["output"])[-LIMIT:]
        return tests
    return result


def deployment(root, config):
    path = inside(root, config.get("manifest") or "robonix_manifest.yaml")
    require(path.is_file(), "missing deployment manifest")
    return path


def ticks(pid):
    try:
        fields = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()
        return int(fields[19]) if fields[0] != "Z" else None
    except FileNotFoundError:
        return None


def owned(owner, manifest, cli):
    if not owner.exists():
        return False
    ticket = json.loads(owner.read_text())
    pid = ticket["pid"]
    if not ticket["ticks"] or ticks(pid) != ticket["ticks"]:
        return False
    require(ticket["manifest"] == str(manifest) and ticket["cli"] == cli,
            "another deployment owns this directory")
    return pid


def runtime(action, config, cli, root):
    if action == "runtime.build":
        return run([cli, "build", "-f", deployment(root, config), "--no-update-check"], root)
    require(action in ("runtime.start", "runtime.stop", "runtime.status", "runtime.logs"),
            "unknown runtime action")
    manifest = deployment(root, config)
    directory = manifest.parent / "rbnx-boot"
    require(not directory.is_symlink(), "refusing linked runtime directory")
    directory.mkdir(exist_ok=True)
    state = directory / "state.json"
    private = directory / ".dsh"
    require(not private.is_symlink(), "refusing linked state directory")
    private.mkdir(mode=0o700, exist_ok=True)
    owner, log = private / "owner.json", private / "boot.log"
    require(not any(p.is_symlink() for p in (owner, log, state)), "linked runtime files")
    with (private / "lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        pid = owned(owner, manifest, cli)
        result = dict(running=bool(pid), pid=pid or None)
        if action == "runtime.logs":
            return dict(result, output=read_log(log))
        if not pid and state.exists():
            return dict(result, ok=False, error="Foreign or stale boot state. Inspect state.json.")
        if action == "runtime.status":
            return dict(result, output=f"Running (PID {pid})" if pid else "Stopped")
        if action == "runtime.start":
            if pid:
                return dict(result, output="Already running")
            with log.open("wb") as stream:
                child = subprocess.Popen([cli, "boot", "-f", manifest, "--no-update-check", "-v"],
                                         cwd=root, stdin=subprocess.DEVNULL, stdout=stream,
                                         stderr=subprocess.STDOUT, start_new_session=True)
            ticket = dict(pid=child.pid, ticks=ticks(child.pid), manifest=str(manifest), cli=cli)
            temporary = private / "owner.tmp"
            temporary.write_text(json.dumps(ticket))
            temporary.replace(owner)
            for _ in range(20):
                time.sleep(0.1)
                if child.poll() is not None:
                    return dict(ok=False, error=f"boot exited {child.returncode}", output=read_log(log))
                if state.exists():
                    break
            return dict(running=True, pid=child.pid, output=read_log(log))
        if not pid:
            return dict(result, output="Already stopped")
        if not state.exists():
            return dict(result, ok=False, error="No boot state yet. Check logs and retry.")
        boot = json.loads(state.read_text())
        if (boot.get("boot_pid") != pid or boot.get("boot_start_time_ticks") != ticks(pid)
                or boot.get("manifest_path") != str(manifest) or not boot.get("boot_id")
                or not owned(owner, manifest, cli)):
            return dict(result, ok=False, error="Boot identity mismatch, refusing shutdown")
        stopped = run([cli, "shutdown", "-f", manifest], root)
        for _ in range(50):
            if not owned(owner, manifest, cli):
                return dict(stopped, running=False, pid=None)
            time.sleep(0.1)
        return dict(stopped, **result, ok=False, error="Boot process still running. Check logs.")


def dispatch(action, config):
    root = Path(config["project"]).expanduser()
    require(root.is_absolute() and root.is_dir(), "project must be an existing absolute directory")
    root = root.resolve()
    if action == "project.list":
        return inventory(root)
    binary = os.path.expanduser(config.get("rbnx") or "rbnx")
    require(binary == "rbnx" or (os.path.isabs(binary) and Path(binary).name == "rbnx"),
            "expected rbnx or an absolute path ending in /rbnx")
    cli = shutil.which(binary)
    require(cli, "rbnx executable not found")
    os.environ["PATH"] = os.path.dirname(cli) + os.pathsep + os.environ.get("PATH", "")
    os.environ["RBNX_INVOCATION_CWD"] = str(root)
    if config.get("robonix_home"):
        home = Path(config["robonix_home"]).expanduser()
        require(home.is_absolute() and home.is_dir(), "invalid robonix_home")
        os.environ["ROBONIX_HOME"] = str(home)
    if action.startswith("lesson."):
        pkg = inside(root, "skills/stargazer")
        if action == "lesson.create":
            require(not pkg.exists(), "skills/stargazer already exists")
            res = project("project.new", {"kind":"skill", "name":"stargazer"}, cli, root)
            if not res["ok"]:
                return res
            for path, content in config["files"].items():
                target = inside(pkg, path)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(content)
            return dict(ok=True, output="Created skills/stargazer. Implement stargazer/logic.py with lesson.write.")
        logic = inside(pkg, "stargazer/logic.py")
        require((pkg / "package_manifest.yaml").is_file(), "Run lesson.create first")
        if action == "lesson.write":
            compile(config["code"], "logic.py", "exec")
            with logic.open("x") as stream:
                stream.write(config["code"])
            return dict(ok=True, output="Created skills/stargazer/stargazer/logic.py")
        if action == "lesson.run":
            api = subprocess.check_output([cli,"path","robonix-api"], cwd=pkg, text=True).strip()
            gen = pkg / "rbnx-build/codegen"
            os.environ["PYTHONPATH"] = os.pathsep.join(map(str,[api,pkg,gen/"proto_gen",gen/"robonix_mcp_types"]))
            return run([sys.executable,"scripts/run_preview.py"],pkg)
        require(action == "lesson.check", "Unknown lesson action")
        args = [config[k] for k in ("stage", "floor", "moving", "door")]
        code = "import sys,json;from stargazer.logic import next_action;print(next_action(*json.loads(sys.argv[1])))"
        return run([sys.executable, "-B", "-c", code, json.dumps(args)], pkg)
    handler = project if action.startswith("project.") else runtime
    return handler(action, config, cli, root)


if __name__ == "__main__":
    response = dict(ok=True, running=False, output="", error="")
    try:
        require(len(sys.argv) == 2, "expected one action")
        response.update(dispatch(sys.argv[1], json.load(sys.stdin)))
    except Exception as exc:
        response.update(ok=False, error=str(exc))
    print(json.dumps(response))
