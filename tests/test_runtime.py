import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

PLUGIN = Path(__file__).resolve().parents[1] / "remote" / "runtime.py"


class RuntimeTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.cli = self.root / "rbnx"
        self.cli.write_text('#!/bin/sh\nprintf "%s\\n" "$@"\n')
        self.cli.chmod(0o700)
        self.manifest = self.root / "robonix_manifest.yaml"
        self.manifest.write_text("name: demo\n")

    def call(self, action, **fields):
        config = dict(project=str(self.root), rbnx=str(self.cli))
        config.update(fields)
        out = subprocess.check_output([sys.executable, PLUGIN, action],
                                      input=json.dumps(config), text=True)
        return json.loads(out)

    def test_project_commands(self):
        new = self.call("project.new", name="arm", kind="primitive")
        self.assertEqual(new["output"].splitlines(), ["package-new", "arm", "-t", "primitive"])
        self.assertEqual(self.call("project.validate")["output"], f"validate\n{self.root}\n")
        self.assertEqual(self.call("project.codegen")["output"], f"codegen\n-p\n{self.root}\n")
        self.assertIn("build\n-f\n", self.call("project.build")["output"])
        self.assertIn("build\n-p\n", self.call("project.build", package=".")["output"])

    def test_package_codegen(self):
        self.assertFalse(self.call("project.codegen", codegen_scope="unknown")["ok"])
        self.assertFalse(self.call("project.codegen", codegen_scope="package")["ok"])
        caps = self.root / "capabilities"
        (caps / "lib").mkdir(parents=True)
        (caps / "contract.toml").touch()
        (self.root / "robonix-codegen").symlink_to(self.cli)
        generated = self.call("project.codegen", codegen_scope="package")
        self.assertEqual(generated["output"].splitlines(), [
            "--lang", "proto", "-I", str(caps / "lib"), "--contracts", str(caps),
            "-o", str(self.root / "rbnx-build/package-proto")])

    def test_unittest_requires_tests(self):
        self.assertFalse(self.call("project.test")["ok"])
        tests = self.root / "tests"
        tests.mkdir()
        self.assertFalse(self.call("project.test")["ok"])
        (tests / "test_example.py").write_text(
            "import unittest\nclass Example(unittest.TestCase):\n    def test_one(self): pass\n")
        self.assertTrue(self.call("project.test")["ok"])

    def test_bad_arguments(self):
        (self.root / "escape").symlink_to(self.root.parent)
        for name in ("--help", "foo;echo", "a/b", "../x"):
            self.assertFalse(self.call("project.new", name=name)["ok"])
        self.assertFalse(self.call("project.new", name="x", kind="bad")["ok"])
        self.assertFalse(self.call("runtime.start", manifest="../x")["ok"])
        self.assertFalse(self.call("project.validate", package="escape")["ok"])
        self.assertFalse(self.call("runtime.delete")["ok"])

    def test_foreign_state(self):
        self.assertFalse(self.call("runtime.status")["running"])
        state = self.root / "rbnx-boot" / "state.json"
        state.write_text("{}")
        for action in ("runtime.start", "runtime.stop"):
            self.assertFalse(self.call(action)["ok"])
            self.assertEqual(state.read_text(), "{}")

    @unittest.skipUnless(sys.platform == "linux", "Linux procfs")
    def test_pid_reuse(self):
        self.call("runtime.status")
        owner = self.root / "rbnx-boot" / ".dsh" / "owner.json"
        owner.write_text(json.dumps(dict(pid=os.getpid(), ticks=-1)))
        self.assertEqual(self.call("runtime.stop")["output"], "Already stopped")

    def test_inventory(self):
        (self.root / "package_manifest.yaml").touch()
        (self.root / "robonix_manifest.dev.yml").touch()
        for name in ("target", ".hidden", "rbnx-build", "service"):
            path = self.root / name
            path.mkdir()
            (path / "package_manifest.yaml").touch()
        (self.root / "alias").symlink_to(self.root / "service")
        (self.root / "robonix_manifest.link.yaml").symlink_to(self.manifest)
        data = self.call("project.list", rbnx="/missing/rbnx")
        self.assertTrue(data["ok"])
        self.assertEqual(data["packages"], [".", "service"])
        self.assertEqual(data["manifests"], ["robonix_manifest.dev.yml", self.manifest.name])
        self.assertFalse(data["truncated"])
        for n in range(260):
            (self.root / f"robonix_manifest.{n}.yaml").touch()
        data = self.call("project.list")
        self.assertTrue(data["truncated"])
        self.assertEqual(len(data["manifests"]), 256)

    def test_runtime_build(self):
        chosen = self.root / "alternate.yaml"
        chosen.touch()
        result = self.call("runtime.build", manifest=chosen.name, package=".")
        self.assertEqual(result["output"].splitlines(),
                         ["build", "-f", str(chosen), "--no-update-check"])
        self.assertFalse(self.call("runtime.build", manifest="../escape")["ok"])

    @unittest.skipUnless(sys.platform == "linux", "Linux procfs")
    def test_package_process(self):
        self.assertFalse(self.call("project.start")["ok"])
        self.assertFalse(self.call("project.start", package=".")["ok"])
        (self.root / "package_manifest.yaml").touch()
        self.cli.write_text(self.cli.read_text() + "exec sleep 10\n")
        started = self.call("project.start", package=".")
        self.addCleanup(self.call, "project.stop", package=".")
        self.assertTrue(started["running"])
        for action in ("project.start", "project.status"):
            self.assertEqual(self.call(action, package=".")["pid"], started["pid"])
        self.assertEqual(self.call("project.logs", package=".")["output"].splitlines(),
                         ["start", "-p", str(self.root)])
        self.assertFalse(self.call("runtime.status")["running"])
        self.assertTrue(self.call("project.stop", package=".")["ok"])
        self.assertFalse(self.call("project.status", package=".")["running"])
