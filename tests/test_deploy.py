"""Exercise the deployment CLI without Docker, network access or a real library."""

import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import deploy


class DeploymentTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.root = self.base / "bridge"
        self.stack = self.root / "examples" / "romm"
        self.stack.mkdir(parents=True)
        for path in [self.root / "Dockerfile", self.root / "compose.yaml", self.stack / "compose.yaml"]:
            path.touch()
        self.source = self.base / "天马 G"
        game = self.source / "Roms" / "GBA"
        game.mkdir(parents=True)
        (game / "metadata.pegasus.txt").write_text(
            "collection: GBA\ngame: Pilot\nfile: 001.gba\n", encoding="utf8"
        )
        (game / "001.gba").write_bytes(b"synthetic sample")
        self.library = self.base / "游戏库" / "library"
        self.library.parent.mkdir()
        self.commands = []
        self.context = "unix:///var/run/docker.sock"
        self.running = True
        self.mounts = [
            {"Destination": "/romm/library", "Type": "bind", "Source": str(self.library), "RW": True}
        ]
        self.project_ids = ""
        self.project_volumes = ""
        self.project_dir = self.stack
        self.stack_env = self.stack / ".env"
        mocks = contextlib.ExitStack()
        self.addCleanup(mocks.close)
        mocks.enter_context(patch.dict(os.environ, {}, clear=True))
        mocks.enter_context(patch.object(deploy, "ROOT", self.root))
        mocks.enter_context(patch.object(deploy, "docker", self.docker))
        self.check_port = mocks.enter_context(patch.object(deploy, "check_port", return_value=None))
        self.wait = mocks.enter_context(patch.object(deploy, "wait_ready", return_value=None))

    def docker(self, *args, cwd=None):
        self.commands.append(args)
        if args[:2] == ("context", "inspect"):
            return self.context
        if args[0] == "ps":
            return self.project_ids
        if args[:2] == ("volume", "ls"):
            return self.project_volumes
        if args[0] == "inspect":
            self.assertIn("--format", args)
            fmt = args[args.index("--format") + 1]
            if ".Mounts" in fmt:
                return json.dumps(self.mounts)
            if "project.working_dir" in fmt:
                return str(self.project_dir)
            if "compose.service" in fmt:
                return "romm true" if args[-1] == "app-id" else "db true"
            if ".State.Running" in fmt:
                return json.dumps(self.running)
            self.fail("Unexpected inspect format: " + fmt)
        if "version" in args:
            return "2.30.0"
        return ""

    def snapshot(self):
        return {
            p.relative_to(self.base): p.read_bytes() if p.is_file() else None
            for p in self.base.rglob("*")
        }

    def invoke(self, *, execute=False, source=True, library=None, host="192.168.1.20",
               mode="new", rc=0):
        args = ["--mode", mode, "--library", str(library or self.library)]
        if mode == "existing":
            args.extend(["--container", "home-romm"])
        else:
            args.extend(["--host", host, "--port", "8080"])
        if source:
            args.extend(["--source", str(self.source), "--uid", "1000", "--gid", "1000"])
        if execute:
            args.append("--execute")
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            result = deploy.main(args)
        self.assertEqual(result, rc, err.getvalue())
        if not rc:
            data = json.loads(out.getvalue())
            self.assertEqual(data["mode"], mode)
            self.assertIs(data["executed"], execute)
            self.assertIs(data["bridge"], source)
            self.assertEqual(data["migration"], "not_started")
        return out.getvalue() + err.getvalue()

    def assert_no_start(self):
        self.wait.assert_not_called()
        for command in self.commands:
            self.assertFalse({"up", "build", "run", "start", "pull"}.intersection(command), command)

    def test_preflight_does_not_create_files_or_start_services(self):
        before = self.snapshot()
        self.invoke(source=False)
        self.invoke()
        self.assertEqual(self.snapshot(), before)
        self.assert_no_start()

    def test_library_inside_source_is_rejected_before_writing(self):
        before = self.snapshot()
        self.invoke(execute=True, library=self.source / "romm" / "library", rc=2)
        self.assertEqual(self.snapshot(), before)
        self.assert_no_start()

    def test_explicit_missing_source_is_not_created(self):
        self.source = self.base / "unmounted share"
        before = self.snapshot()
        self.invoke(execute=True, rc=2)
        self.assertEqual(self.snapshot(), before)
        self.assert_no_start()

    def test_public_address_is_rejected_before_launch(self):
        before = self.snapshot()
        self.invoke(execute=True, host="8.8.8.8", rc=2)
        self.assertEqual(self.snapshot(), before)
        self.assert_no_start()

    def test_remote_docker_endpoint_cannot_use_local_paths(self):
        self.context = "ssh://other-host"
        before = self.snapshot()
        self.invoke(execute=True, rc=2)
        self.assertEqual(self.snapshot(), before)
        self.assert_no_start()

    def test_fresh_install_rejects_existing_game_files_and_orphaned_volume(self):
        before = self.snapshot()
        self.project_volumes = "pegasus-romm_db"
        self.invoke(execute=True, rc=2)
        self.assertEqual(self.snapshot(), before)
        self.project_volumes = ""
        self.seed_library()
        before = self.snapshot()
        self.invoke(execute=True, rc=2)
        self.assertEqual(self.snapshot(), before)
        self.assert_no_start()

    def seed_library(self):
        folder = self.library / "roms" / "gba"
        folder.mkdir(parents=True)
        (folder / "Pilot.gba").write_bytes(b"existing content must survive")
        (folder / "gamelist.xml").write_text("<gameList/>", encoding="utf8")

    def test_existing_instance_checks_real_bind_and_only_prepares_bridge(self):
        self.seed_library()
        before = self.snapshot()
        self.invoke(mode="existing", source=False, execute=True)
        self.invoke(mode="existing")
        self.assertEqual(self.snapshot(), before)
        self.assert_no_start()
        self.invoke(mode="existing", execute=True)
        self.assertFalse(self.stack_env.exists())
        self.assertTrue((self.root / ".env").is_file())
        self.assertTrue((self.root / "data").is_dir())
        self.wait.assert_not_called()
        self.check_port.assert_not_called()
        self.assertTrue(any(c[0] == "inspect" and c[-1] == "home-romm" for c in self.commands))
        self.assertTrue(any("build" in c and "bridge" in c for c in self.commands))
        for command in self.commands:
            self.assertFalse({"up", "down", "apply", "restart", "stop"}.intersection(command))
        after = self.snapshot()
        for p in (Path("bridge/.env"), Path("bridge/data")):
            after.pop(p)
        self.assertEqual(after, before)

    def test_existing_instance_rejects_stopped_or_misbound_containers(self):
        self.seed_library()
        before = self.snapshot()
        bind = self.mounts[0]
        for label, mounts in [
            ("stopped", [bind]),
            ("absent", []),
            ("wrong directory", [dict(bind, Source=str(self.source))]),
            ("named volume", [dict(bind, Type="volume")]),
            ("nested", [bind, dict(bind, Destination="/romm/library/roms/gba")]),
        ]:
            with self.subTest(label=label):
                self.running = label != "stopped"
                self.mounts = mounts
                self.invoke(mode="existing", execute=True, rc=2)
                self.assertEqual(self.snapshot(), before)
                self.assert_no_start()

    def test_repeated_install_preserves_secrets_and_checks_project_owner(self):
        self.invoke(execute=True)
        before = self.snapshot()
        self.project_ids = "app-id\ndb-id"
        self.project_volumes = "pegasus-romm_db"
        self.check_port.reset_mock()
        with patch.object(deploy.secrets, "token_hex", side_effect=AssertionError("key rotation")):
            self.invoke(execute=True)
        self.assertEqual(self.snapshot(), before)
        self.check_port.assert_not_called()
        self.commands.clear()
        self.wait.reset_mock()
        self.project_dir = self.base / "another-project"
        self.invoke(execute=True, rc=2)
        self.assertEqual(self.snapshot(), before)
        self.assert_no_start()

    def test_existing_stack_secrets_are_never_overwritten_or_printed(self):
        sentinel = "sample-password-for-existing-project"
        self.stack_env.write_text(
            f"ROMM_LIBRARY=/other/library\nDB_PASSWORD={sentinel}\n", encoding="utf8"
        )
        before = self.snapshot()
        output = self.invoke(execute=True, rc=2)
        self.assertNotIn(sentinel, output)
        self.assertEqual(self.snapshot(), before)
        self.assert_no_start()

    def test_first_launch_creates_separate_configs_and_secret_values_stay_private(self):
        output = self.invoke(execute=True)
        self.assertTrue(self.library.is_dir())
        self.assertTrue((self.root / "data").is_dir())
        bridge = (self.root / ".env").read_text(encoding="utf8")
        values = dict(
            line.split("=", 1)
            for line in self.stack_env.read_text(encoding="utf8").splitlines()
            if line.strip() and not line.startswith("#")
        )
        secrets = {values[key].strip("'\"") for key in ("DB_PASSWORD", "DB_ROOT_PASSWORD", "AUTH_SECRET")}
        self.assertEqual(len(secrets), 3)
        for value in secrets:
            self.assertGreaterEqual(len(value), 32)
            self.assertNotIn(value, output)
            self.assertNotIn(value, bridge)
            self.assertNotIn(value, repr(self.commands))
        if os.name == "posix":
            self.assertEqual(self.stack_env.stat().st_mode & 0o077, 0)
        self.assertTrue(any("up" in cmd for cmd in self.commands))
        self.wait.assert_called_once()


if __name__ == "__main__":
    unittest.main()
