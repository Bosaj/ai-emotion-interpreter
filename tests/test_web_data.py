"""web/data.js and tests/fixtures/web_cases.json are generated from core.py.
These fail if either is stale; regenerate with the scripts in scripts/."""

import importlib.util
import os
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "scripts", f"{name}.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestGeneratedWebFiles(unittest.TestCase):
    def test_web_data_is_current(self):
        mod = load("export_web_data")
        with open(mod.OUT, encoding="utf-8") as fh:
            self.assertEqual(fh.read(), mod.render(), "Run scripts/export_web_data.py and commit the result.")

    def test_fixtures_are_current(self):
        mod = load("make_fixtures")
        with open(mod.FIXTURE, encoding="utf-8") as fh:
            self.assertEqual(fh.read(), mod.render(), "Run scripts/make_fixtures.py and commit the result.")


if __name__ == "__main__":
    unittest.main()
