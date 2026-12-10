import subprocess
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from tools import build_release


class ReleaseTests(unittest.TestCase):
    def test_build_uses_committed_bytes_with_checkout_conversion_enabled(self):
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch)
            def git(*args):
                return subprocess.check_output(["git", *args], cwd=root, stderr=subprocess.PIPE)
            git("init", "--quiet")
            git("config", "core.autocrlf", "true")
            package = root / build_release.SKILL
            package.mkdir()
            entry = package / "SKILL.md"
            entry.write_bytes(b'---\nname: sample\nmetadata:\n  version: "0.1.1"\n---\nTest\n')
            (root / "LICENSE").write_bytes(b"Example license\n")
            git("add", "--", "LICENSE", build_release.SKILL)
            git("-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                "-c", "commit.gpgsign=false", "commit", "--quiet", "-m", "Fixture")
            entry.write_bytes(b"Uncommitted content\n")
            with patch.object(build_release, "ROOT", root):
                first = build_release.build("HEAD", root / "first")
                second = build_release.build("HEAD", root / "second")
                with self.assertRaises(FileExistsError):
                    build_release.build("HEAD", root / "first")
            self.assertEqual(first.read_bytes(), second.read_bytes())
            with ZipFile(first) as archive:
                self.assertEqual(archive.read("character-sheet-skill/SKILL.md"),
                                 git("cat-file", "blob", "HEAD:character-sheet-skill/SKILL.md"))
                self.assertEqual(archive.read("character-sheet-skill/LICENSE"), b"Example license\n")
