import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools import specialists


ROLES = ("unloop_mapper", "unloop_challenger", "unloop_verifier")
EXAMPLE = Path(__file__).resolve().parents[1] / "examples/upload-limits/SKILL.md"


class SpecialistTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def write(self, text, slug="sample"):
        path = self.root / slug / "SKILL.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text if isinstance(text, bytes) else text.encode())
        return path

    def load(self, *paths):
        return specialists.load_specialists([f"unloop_verifier={path}" for path in paths], ROLES)

    def test_explicit_and_scoped(self):
        with patch.object(specialists, "_read", side_effect=AssertionError):
            self.assertEqual(self.load(), {role: [] for role in ROLES})
        bindings = self.load(EXAMPLE)
        self.assertEqual(bindings["unloop_mapper"], [])
        self.assertEqual(bindings["unloop_challenger"], [])
        (skill,) = bindings["unloop_verifier"]
        self.assertEqual(skill["name"], "upload-limits")
        self.assertIn("one byte above", skill["guidance"])
        self.assertIn("p95", skill["guidance"])
        self.assertNotIn("Lead review", skill["guidance"])

    def test_export_only_the_selected_section(self):
        text = "Check counts.\n\n### Boundary\nCheck size."
        source = "---\nname: sample\ndescription: hidden\n---\n# Main\nprivate\n## Worker rules\n"
        for heading in ("# Lead", "## Notes", "  ##\tOther"):
            path = self.write((source + text + "\n" + heading + "\nprivate").replace("\n", "\r\n"))
            self.assertEqual(self.load(path)["unloop_verifier"], [{
                "name": "sample", "revision": hashlib.sha256(text.encode()).hexdigest()[:12],
                "guidance": text,
            }])

    def test_shared_source_only_read_once_and_never_aliased(self):
        path = self.write("## Worker rules\nCheck counts.")
        specs = [f"{role}={path}" for role in (*ROLES, *ROLES)]
        with patch.object(specialists, "_read", wraps=specialists._read) as read:
            result = specialists.load_specialists(specs, ROLES)
            read.assert_called_once()
        self.assertEqual([len(items) for items in result.values()], [1, 1, 1])
        result[ROLES[0]][0]["guidance"] = "changed"
        self.assertEqual(result[ROLES[1]][0]["guidance"], "Check counts.")

    def test_identical_exports_merge_and_conflicts_fail(self):
        a = self.write("## Worker rules\nCheck counts.", "one/a")
        b = self.write("# More\n## Worker rules\nCheck counts.", "two/a")
        self.assertEqual(len(self.load(a, b)["unloop_verifier"]), 1)
        self.write("## Worker rules\nCheck bytes.", "two/a")
        with self.assertRaisesRegex(ValueError, "conflicting"):
            self.load(a, b)

    def test_invalid_or_ambiguous_source(self):
        for text in ("", "## Worker rules\n \n## Notes\nNo", "### Worker rules\nNo",
                     "## Worker rules\nYes\n## Worker rules\nNo",
                     "## Worker rules\nYes\n  ## Worker rules\nNo",
                     "## Worker rules\nYes\n## Worker rules ##\nNo",
                     "```md\n## Worker rules\nNo\n```", "~~~~\n## Worker rules\nNo\n~~~~",
                     "<!--\n## Worker rules\nNo\n-->", "## Worker rules\nYes\nLead\n===\nHidden",
                     "---\nname: other\n---\n## Worker rules\nNo",
                     "---\nname: sample\nname: sample\n---\n## Worker rules\nNo",
                     "---\nname: sample\n## Worker rules\nNo",
                     b"## Worker rules\n\xff", b"## Worker rules\nNo\x00",
                     "x" * specialists.MAX_SOURCE_BYTES + "\n## Worker rules\nNo"):
            with self.subTest(prefix=text[:50]), self.assertRaises(ValueError):
                self.load(self.write(text))

    def test_invalid_role_path_or_slug(self):
        for spec in (None, "", "unloop_mapper", "unloop_verifier=", f"other={EXAMPLE}"):
            with self.subTest(spec=spec), self.assertRaises(ValueError):
                specialists.load_specialists([spec], ROLES)
        for slug in ("unloop", "Mixed", "bad--name", "a" * 65):
            with self.subTest(slug=slug), self.assertRaises(ValueError):
                self.load(self.write("## Worker rules\nNo", slug))
        for bad in (self.root / "missing/SKILL.md", EXAMPLE.parent, EXAMPLE.with_name("notes.md")):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.load(bad)

    def test_symlinks_refused(self):
        real = self.write("## Worker rules\nNo")
        folder = self.root / "linked"
        folder.symlink_to(real.parent, target_is_directory=True)
        alias = self.root / "copy/SKILL.md"
        alias.parent.mkdir()
        alias.symlink_to(real)
        for path in (folder / "SKILL.md", alias):
            with self.subTest(path=path), self.assertRaises(ValueError):
                self.load(path)

    def test_limits_count_unique_skills_and_utf8_bytes_per_role(self):
        header = "## Worker rules\n"
        paths = [self.write(header + "Check.", f"s-{i}") for i in range(5)]
        self.assertEqual(len(self.load(*paths[:4], paths[1])[ROLES[2]]), 4)
        with self.assertRaises(ValueError):
            self.load(*paths)
        full = self.write(header + "é" * 2048)
        self.assertEqual(len(self.load(full, full)[ROLES[2]]), 1)
        with self.assertRaises(ValueError):
            self.load(full, paths[0])
