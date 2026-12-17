"""Unit tests for the Sub-1GB VPS FinOps & Security Hardening verifier."""

from __future__ import annotations

import unittest

from scripts.budget_verifier import parse_memory_mb, run_all_checks


class TestBudgetVerifier(unittest.TestCase):
    def test_memory_unit_parser(self) -> None:
        self.assertEqual(parse_memory_mb("64M"), 64)
        self.assertEqual(parse_memory_mb("128MB"), 128)
        self.assertEqual(parse_memory_mb("1G"), 1024)
        with self.assertRaises(ValueError):
            parse_memory_mb("invalid")

    def test_all_finops_and_hardening_policies_pass(self) -> None:
        summary = run_all_checks()
        self.assertLessEqual(summary["total_compose_mb"], 757)
        self.assertGreaterEqual(summary["remaining_headroom_mb"], 200)
        self.assertEqual(summary["pg_shared_buffers_mb"], 128)


if __name__ == "__main__":
    unittest.main()
