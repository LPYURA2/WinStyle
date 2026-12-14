"""End-to-end tests for the trusted-checkout laboratory interface."""
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

from runtime.lab_interface import run_scenario

ROOT = Path(__file__).resolve().parents[1]


class LaboratoryInterfaceTests(unittest.TestCase):
    def test_integration(self):
        report = run_scenario('integration')
        self.assertTrue(report.passed, report)
        self.assertGreater(report.requests, 0)
        self.assertTrue(all(dict(report.checks).values()))
        self.assertFalse(report.external_execution_allowed)

    def test_expected_trap(self):
        report = run_scenario('expected-trap')
        self.assertTrue(report.passed, report)
        self.assertTrue(dict(report.checks)['expected_trap'])
        self.assertIsNone(report.requests)
        self.assertFalse(report.external_execution_allowed)

    def test_arbitrary_path_is_not_a_scenario(self):
        with patch('runtime.lab_interface.run') as launcher:
            with self.assertRaises(ValueError):
                run_scenario('external.exe')
            launcher.assert_not_called()

    def test_unexpected_error_is_failure(self):
        with patch('runtime.lab_interface.run', side_effect=OSError('missing build')):
            report = run_scenario('integration')
        self.assertFalse(report.passed)
        self.assertIn('missing build', report.detail)
        self.assertTrue(dict(report.checks)['temporary_directory_removed'])

    def test_expected_trap_requires_specific_outcome(self):
        with patch('runtime.lab_interface.run', side_effect=OSError('missing build')):
            report = run_scenario('expected-trap')
        self.assertFalse(report.passed)
        self.assertFalse(dict(report.checks)['expected_trap'])

    def test_cli_report(self):
        process = subprocess.run(
            [sys.executable, '-m', 'runtime.lab_interface', 'integration'],
            cwd=ROOT, capture_output=True, text=True, timeout=15,
        )
        self.assertEqual(process.returncode, 0, process.stdout + process.stderr)
        report = json.loads(process.stdout)
        self.assertTrue(report['passed'])
        self.assertFalse(report['external_execution_allowed'])

    def test_cli_rejects_unknown_scenario(self):
        process = subprocess.run(
            [sys.executable, '-m', 'runtime.lab_interface', 'external.exe'],
            cwd=ROOT, capture_output=True, text=True, timeout=15,
        )
        self.assertEqual(process.returncode, 2)
