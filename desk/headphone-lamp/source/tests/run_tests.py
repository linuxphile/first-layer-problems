"""Run the test suite inside Blender: blender --background --python tests/run_tests.py"""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
pattern = argv[0] if argv else "test_*.py"
suite = unittest.defaultTestLoader.discover(os.path.join(ROOT, "tests"), pattern=pattern, top_level_dir=ROOT)
result = unittest.TextTestRunner(verbosity=1, stream=sys.stdout).run(suite)
sys.exit(0 if result.wasSuccessful() else 1)
