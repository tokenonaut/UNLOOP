import unittest
from tempfile import TemporaryDirectory
from pathlib import Path

from tools.install import install, SKILL, ROLES


class InstallTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dest = Path(temp.name)

    def test_existing_guidance_idempotent(self):
        existing = self.dest / "AGENTS.md"
        existing.write_text("custom")
        self.assertEqual(len(install(self.dest)), 4)
        self.assertEqual(list(self.dest.iterdir()), [existing])
        self.assertEqual(len(install(self.dest, apply=True)), 4)
        self.assertEqual(existing.read_text(), "custom")
        self.assertEqual(install(self.dest, apply=True), [])

    def test_core_and_conflicts(self):
        self.assertEqual(len(install(self.dest, core=True, apply=True)), 5)
        (self.dest / ROLES[2]).write_text("another role")
        (self.dest / SKILL).unlink()
        with self.assertRaises(ValueError):
            install(self.dest, apply=True)
        self.assertFalse((self.dest / SKILL).exists())

    def test_symlink(self):
        (self.dest / ".codex").symlink_to(self.dest)
        with self.assertRaises(ValueError):
            install(self.dest, apply=True)
        self.assertFalse((self.dest / SKILL).exists())

    def test_prefix_rejected(self):
        import contextlib
        import io
        from tools.install import main
        for prefix in ("--a", "--appl", "--incl"):
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as exc:
                main([str(self.dest), prefix])
            self.assertEqual(exc.exception.code, 2)
        self.assertEqual(list(self.dest.iterdir()), [])

    def test_partial_writes_and_failures_at_every_entry(self):
        from tools import install as installer
        from unittest.mock import patch
        original_write = installer._write
        original_link = installer.os.link
        for kind in ("stage", "publish"):
            for fail_at in range(5):
                calls = 0

                def fail(a, b):
                    nonlocal calls
                    calls += 1
                    if calls == fail_at + 1:
                        if kind == "stage":
                            a.write(b[:10])
                        raise OSError("simulated failure")
                    return (original_write if kind == "stage" else original_link)(a, b)

                spec = "tools.install._write" if kind == "stage" else "tools.install.os.link"
                with self.subTest(kind=kind, fail_at=fail_at), patch(spec, side_effect=fail):
                    with self.assertRaisesRegex(OSError, "simulated failure"):
                        install(self.dest, core=True, apply=True)
                    self.assertEqual(list(self.dest.iterdir()), [])
        self.assertEqual(len(install(self.dest, core=True, apply=True)), 5)

    def test_rollback_preserves_prior_and_concurrent_content(self):
        import os
        from unittest.mock import patch
        guidance = self.dest / "AGENTS.md"
        guidance.write_text("original")
        prior = self.dest / ROLES[0]
        prior.parent.mkdir(parents=True)
        from tools.install import ROOT
        prior.write_bytes((ROOT / ROLES[0]).read_bytes())
        real_link = os.link

        def change_during_failure(source, target):
            if target == self.dest / SKILL:
                (self.dest / ROLES[1]).write_text("local edits")
                raise OSError("no space")
            real_link(source, target)

        with patch("tools.install.os.link", side_effect=change_during_failure):
            with self.assertRaisesRegex(OSError, ROLES[1].name):
                install(self.dest, apply=True)
        self.assertEqual(guidance.read_text(), "original")
        self.assertEqual(prior.read_bytes(), (ROOT / ROLES[0]).read_bytes())
        self.assertEqual((self.dest / ROLES[1]).read_text(), "local edits")
        self.assertFalse((self.dest / ROLES[2]).exists())
        self.assertFalse(list(self.dest.rglob(".unloop-*")))
