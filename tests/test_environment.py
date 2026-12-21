"""Check that the installed builds match the committed environment."""
import importlib.metadata
import tomllib
import unittest
from pathlib import Path


class EnvironmentTest(unittest.TestCase):
    def test_locked_versions(self):
        lock = Path(__file__).resolve().parents[1] / "uv.lock"
        for package in tomllib.loads(lock.read_text(encoding="utf-8"))["package"]:
            if "registry" in package["source"]:
                with self.subTest(package=package["name"]):
                    self.assertEqual(importlib.metadata.version(package["name"]), package["version"])

