"""Smoke test: hermes_dashboard package imports cleanly."""

import unittest

import hermes_dashboard


class TestPackageImport(unittest.TestCase):
    def test_package_imports(self):
        """The package object is importable."""
        self.assertIsNotNone(hermes_dashboard)

    def test_version_string(self):
        """The package exposes a __version__ string."""
        self.assertEqual(hermes_dashboard.__version__, "0.1.0")


if __name__ == "__main__":
    unittest.main()
