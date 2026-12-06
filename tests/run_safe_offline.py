"""Run the offline synthetic checks without downloading real model weights.

The two PublicJudgeTests that invoke the pretrained DINOv2 encoder are
intentionally excluded. This runner never loads model weights or clinical data.
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TESTS = ROOT / "tests"
sys.path.insert(0, str(TESTS))

import test_public_judge
import test_validation_runtime_loader

MODEL_REQUIRED = {
    "test_real_rankings",
    "test_no_research_reads_during_real_search",
}


def main() -> int:
    suite = unittest.TestSuite()
    loader = unittest.defaultTestLoader

    for test_case in (
        test_public_judge.PublicJudgeTests,
        test_validation_runtime_loader.ValidationBundleTests,
    ):
        for test in loader.loadTestsFromTestCase(test_case):
            if test.id().rsplit(".", 1)[-1] in MODEL_REQUIRED:
                continue
            suite.addTest(test)

    result = unittest.TextTestRunner(verbosity=2).run(suite)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
