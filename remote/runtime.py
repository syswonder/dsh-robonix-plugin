"""One JSON request per invocation, on the trusted Linux development host."""
import fcntl
import json
import os
from pathlib import Path
import platform
import re
import shutil
import signal
import socket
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


def run(args, cwd, env=None, timeout=None):
    with tempfile.TemporaryFile() as stream:
        result = subprocess.run(args, cwd=cwd, stdin=subprocess.DEVNULL,
                                stdout=stream, stderr=subprocess.STDOUT,
                                env=env, timeout=timeout)
        return dict(ok=result.returncode == 0, output=tail(stream),
                    error=f"{args[1] if len(args) > 1 else args[0]} exited {result.returncode}" if result.returncode else "")


def run_capture(args, cwd=None, env=None, timeout=15):
    try:
        proc = subprocess.run(args, cwd=cwd, stdin=subprocess.DEVNULL,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              text=True, env=env, timeout=timeout)
        return proc.returncode, proc.stdout, proc.stderr
    except (OSError, subprocess.TimeoutExpired) as exc:
        return -1, "", str(exc)


def find_rbnx(configured="rbnx", robonix_home=""):
    binary = os.path.expanduser(configured or "rbnx")
    require(binary == "rbnx" or (os.path.isabs(binary) and Path(binary).name == "rbnx"),
            "expected rbnx or an absolute path ending in /rbnx")
    cli = shutil.which(binary)
    if cli or binary != "rbnx":
        return cli
    candidates = [
        Path.home() / ".cargo" / "bin" / "rbnx",
        Path.home() / ".local" / "bin" / "rbnx",
        Path("/usr/local/bin/rbnx"),
        Path("/opt/homebrew/bin/rbnx"),
    ]
    if robonix_home:
        candidates.insert(0, Path(robonix_home).expanduser() / "bin" / "rbnx")
    for candidate in candidates:
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return str(candidate)
    return None


def parse_atlas(value):
    text = str(value or "").strip()
    if not text:
        text = os.environ.get("ROBONIX_ATLAS", "").strip() or "localhost:50051"
    if text.startswith("http://"):
        text = text[7:]
    elif text.startswith("https://"):
        text = text[8:]
    text = text.rstrip("/")
    require(len(text) <= 260 and not re.search(r"[\s\x00-\x1f]", text), "invalid atlas endpoint")
    return text


def probe_tcp(endpoint, timeout=1.5):
    host, sep, port_str = endpoint.rpartition(":")
    if not sep or not port_str.isdigit():
        return False
    host = host.strip("[]") or "127.0.0.1"
    try:
        with socket.create_connection((host, int(port_str)), timeout=timeout):
            return True
    except OSError:
        return False


def read_robonix_config(robonix_home=""):
    home = Path(robonix_home).expanduser() if robonix_home else Path.home() / ".robonix"
    info = dict(home=str(home) if home.is_dir() else "", source_path="", atlas="")
    cfg_file = home / "config.yaml"
    if cfg_file.is_file():
        try:
            text = cfg_file.read_text(errors="replace")
            m = re.search(r"^\s*robonix_source_path\s*:\s*['\"]?([^'\"\n#]+)", text, re.M)
            if m:
                info["source_path"] = m.group(1).strip()
            m2 = re.search(r"^\s*atlas(?:_endpoint)?\s*:\s*['\"]?([^'\"\n#]+)", text, re.M)
            if m2:
                info["atlas"] = m2.group(1).strip()
        except OSError:
            pass
    return info


def env_probe(config):
    rbnx_home = config.get("robonix_home") or ""
    rbnx_cfg = read_robonix_config(rbnx_home)
    cli = find_rbnx(config.get("rbnx") or "rbnx", rbnx_home)
    rbnx_version = ""
    if cli:
        code, out, err = run_capture([cli, "--version"], timeout=5)
        if code == 0:
            rbnx_version = (out or err).strip().splitlines()[0] if (out or err).strip() else ""
    ros_distros = []
    ros_root = Path("/opt/ros")
    if ros_root.is_dir():
        ros_distros = sorted(p.name for p in ros_root.iterdir() if p.is_dir())
    projects = []
    seen = set()

    def maybe_add(path):
        p = Path(path).expanduser()
        if not p.is_dir():
            return
        resolved = str(p.resolve())
        if resolved in seen:
            return
        markers = [p / "robonix_manifest.yaml", p / "package_manifest.yaml", p / "capabilities", p / "robots"]
        if any(m.exists() for m in markers):
            seen.add(resolved)
            projects.append(resolved)

    if config.get("project"):
        maybe_add(config["project"])
    if rbnx_cfg["source_path"]:
        maybe_add(rbnx_cfg["source_path"])
    for base in (Path.home() / "robonix", Path.home() / "Code", Path.home() / "robonix-mig"):
        if base.is_dir():
            maybe_add(base)
            try:
                for child in sorted(base.iterdir())[:24]:
                    if child.is_dir() and not child.name.startswith("."):
                        maybe_add(child)
            except OSError:
                pass
    atlas = parse_atlas(config.get("atlas") or rbnx_cfg["atlas"] or "localhost:50051")
    atlas_ok = probe_tcp(atlas)
    summary_parts = [socket.gethostname(), platform.system().lower() + "/" + platform.machine()]
    if rbnx_version:
        summary_parts.append(rbnx_version)
    elif cli:
        summary_parts.append("rbnx found")
    else:
        summary_parts.append("rbnx not found")
    summary_parts.append(f"atlas {atlas} ({'online' if atlas_ok else 'offline'})")
    return dict(
        ok=True,
        hostname=socket.gethostname(),
        platform=platform.platform(),
        arch=platform.machine(),
        rbnx=cli or "",
        rbnxVersion=rbnx_version,
        robonixHome=rbnx_cfg["home"],
        sourcePath=rbnx_cfg["source_path"],
        rosDistros=ros_distros,
        atlas=atlas,
        atlasReachable=atlas_ok,
        detectedProjects=projects[:12],
        output=" · ".join(summary_parts),
    )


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
    skip = {"node_modules", "target", "__pycache__", "rbnx-build", "rbnx-boot", "venv", ".venv"}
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


def package_process(action, pkg, cli, root, atlas=""):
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
        env = dict(os.environ)
        if atlas:
            env["ROBONIX_ATLAS"] = atlas
        with log.open("wb") as stream:
            child = subprocess.Popen([cli, "start", "-p", pkg], cwd=root, env=env,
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


def find_pytest_command(pkg, root):
    for candidate in (pkg / ".venv" / "bin" / "pytest", root / ".venv" / "bin" / "pytest"):
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return [str(candidate), "-q", "tests"]
    code, _, _ = run_capture([sys.executable, "-m", "pytest", "--version"], cwd=pkg, timeout=5)
    if code == 0:
        return [sys.executable, "-m", "pytest", "-q", "tests"]
    return None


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
        atlas = parse_atlas(config.get("atlas")) if config.get("atlas") else ""
        return package_process(action, pkg, cli, root, atlas=atlas)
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
            pytest_cmd = find_pytest_command(pkg, root)
            if pytest_cmd:
                tests = run(pytest_cmd, pkg)
                if "no tests ran" in tests["output"].lower():
                    tests.update(ok=False, error="No tests discovered")
            else:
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
    require(sys.platform == "linux", "Process management requires Linux. Choose a Linux host in Settings.")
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


def try_json(text):
    raw = (text or "").strip()
    if not raw:
        return None
    try:
        return json.loads(raw)
    except ValueError:
        return None


def robot(action, config, cli, root):
    cwd = root if root else Path.home()
    atlas = parse_atlas(config.get("atlas"))
    if action == "robot.doctor":
        code, out, err = run_capture([cli, "doctor", "--json"], cwd=cwd, timeout=30)
        parsed = try_json(out)
        if code == 0 and parsed is not None:
            return dict(ok=True, report=parsed, output=json.dumps(parsed, indent=2)[:LIMIT])
        if "unrecognized subcommand 'doctor'" in (err + out):
            probe = env_probe(config)
            probe["note"] = "rbnx doctor requires recent Robonix; returned env.probe diagnostics"
            return probe
        fallback = run([cli, "doctor"], cwd, timeout=30)
        return fallback
    if action == "robot.inspect":
        code, out, err = run_capture([cli, "inspect", "--server", atlas], cwd=cwd, timeout=15)
        parsed = try_json(out)
        if code == 0 and parsed is not None:
            return dict(ok=True, atlas=atlas, state=parsed, output=json.dumps(parsed, indent=2)[:LIMIT])
        code2, out2, err2 = run_capture([cli, "caps", "--server", atlas, "--json"], cwd=cwd, timeout=15)
        parsed2 = try_json(out2)
        if code2 == 0 and parsed2 is not None:
            return dict(ok=True, atlas=atlas, state=parsed2, output=json.dumps(parsed2, indent=2)[:LIMIT])
        msg = (err or out or err2 or out2 or f"Cannot reach Atlas at {atlas}").strip()
        return dict(ok=False, atlas=atlas, error=msg[:1000], output=msg[:LIMIT])
    if action == "robot.caps":
        code, out, err = run_capture([cli, "caps", "--server", atlas, "--json"], cwd=cwd, timeout=15)
        parsed = try_json(out)
        if code == 0 and parsed is not None:
            return dict(ok=True, atlas=atlas, caps=parsed, output=json.dumps(parsed, indent=2)[:LIMIT])
        res = run([cli, "caps", "--server", atlas, "-v"], cwd, timeout=15)
        res["atlas"] = atlas
        return res
    if action == "robot.tools":
        code, out, err = run_capture([cli, "tools", "--server", atlas, "--json"], cwd=cwd, timeout=15)
        parsed = try_json(out)
        if code == 0 and parsed is not None:
            return dict(ok=True, atlas=atlas, tools=parsed, output=json.dumps(parsed, indent=2)[:LIMIT])
        res = run([cli, "tools", "--server", atlas], cwd, timeout=15)
        res["atlas"] = atlas
        return res
    if action == "robot.contracts":
        cmd = [cli, "contracts", "--server", atlas]
        prefix = str(config.get("prefix") or "").strip()
        if prefix:
            require(re.fullmatch(r"[A-Za-z0-9_./-]{1,128}", prefix), "invalid contract prefix")
            cmd.extend(["-p", prefix])
        res = run(cmd, cwd, timeout=15)
        res["atlas"] = atlas
        return res
    if action == "robot.describe":
        cmd = [cli, "describe", "--server", atlas]
        provider = str(config.get("provider") or "").strip()
        if provider:
            require(re.fullmatch(r"[A-Za-z0-9_./:-]{1,128}", provider), "invalid provider id")
            cmd.extend(["--provider", provider])
        res = run(cmd, cwd, timeout=15)
        res["atlas"] = atlas
        return res
    if action == "robot.channels":
        res = run([cli, "channels", "--server", atlas], cwd, timeout=15)
        res["atlas"] = atlas
        return res
    if action == "robot.logs":
        log_dir = None
        if config.get("logDir"):
            require(root is not None, "project must be set to use relative logDir")
            log_dir = inside(root, config["logDir"])
        elif root is not None:
            manifest_rel = config.get("manifest") or "robonix_manifest.yaml"
            candidate_manifest = root / Path(manifest_rel)
            if candidate_manifest.is_file():
                log_dir = candidate_manifest.parent / "rbnx-boot" / "logs"
            else:
                log_dir = root / "rbnx-boot" / "logs"
        cmd = [cli, "logs"]
        if log_dir is not None:
            cmd.extend(["-d", str(log_dir)])
        if config.get("listTags"):
            cmd.append("--list-tags")
        else:
            tag = str(config.get("tag") or "").strip()
            if tag:
                require(re.fullmatch(r"[A-Za-z0-9_.:/-]{1,128}", tag), "invalid log tag")
                cmd.extend(["-t", tag])
            level = str(config.get("level") or "").strip().lower()
            if level:
                require(level in ("debug", "info", "warn", "error"), "invalid log level")
                cmd.extend(["-l", level])
        res = run(cmd, cwd, timeout=20)
        if log_dir is not None:
            res["logDir"] = str(log_dir)
        return res
    if action == "robot.ask":
        prompt = str(config.get("prompt") or "").strip()
        require(1 <= len(prompt) <= 4096, "prompt must be 1-4096 characters")
        env = dict(os.environ)
        env["ROBONIX_ATLAS"] = atlas
        res = run([cli, "ask", prompt], cwd, env=env, timeout=120)
        res["atlas"] = atlas
        return res
    raise ValueError("unknown robot action")


def dispatch(action, config):
    if action == "env.probe":
        return env_probe(config)
    root = None
    if config.get("project"):
        candidate = Path(config["project"]).expanduser()
        require(candidate.is_absolute() and candidate.is_dir(), "project must be an existing absolute directory")
        root = candidate.resolve()
    elif not action.startswith("robot."):
        raise ValueError("project must be an existing absolute directory")

    if action in {"project.start", "project.stop", "runtime.start", "runtime.stop"}:
        require(sys.platform == "linux", "Process management requires Linux. Choose a Linux host in Settings.")
    if action == "project.list":
        return inventory(root)
    cli = find_rbnx(config.get("rbnx") or "rbnx", config.get("robonix_home") or "")
    require(cli, "rbnx executable not found")
    os.environ["PATH"] = os.path.dirname(cli) + os.pathsep + os.environ.get("PATH", "")
    if root is not None:
        os.environ["RBNX_INVOCATION_CWD"] = str(root)
    if config.get("robonix_home"):
        home = Path(config["robonix_home"]).expanduser()
        require(home.is_absolute() and home.is_dir(), "invalid robonix_home")
        os.environ["ROBONIX_HOME"] = str(home)
    if action.startswith("robot."):
        return robot(action, config, cli, root)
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
