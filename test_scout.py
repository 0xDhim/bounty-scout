#!/usr/bin/env python3
"""Tests for scout.py scoring and deadline parsing.

Run: python3 -m unittest test_scout -v
"""
import unittest
from datetime import datetime, timezone

import scout

NOW = datetime(2027, 1, 1, 12, 0, tzinfo=timezone.utc)


def item(**overrides):
    base = {"name": "Example", "url": "https://example.com/bounty",
            "prize_usd": 1000, "deadline_iso": "2027-01-05T00:00:00+00:00",
            "entry_fee_usd": 0}
    base.update(overrides)
    return base


class EvaluateTest(unittest.TestCase):
    def test_free_entry_scores(self):
        # $1000 -> 40 prize points, 3.5 days left -> 30 urgency points.
        self.assertEqual(scout.evaluate(item(), NOW), (70, None))

    def test_paid_entry_is_skipped_with_reason(self):
        self.assertEqual(scout.evaluate(item(entry_fee_usd=5), NOW),
                         (None, "paid entry"))

    def test_expired_is_not_mislabeled_as_paid(self):
        old = item(deadline_iso="2026-12-31T00:00:00+00:00")
        self.assertEqual(scout.evaluate(old, NOW), (None, "expired"))

    def test_z_suffix_and_naive_deadlines_parse_as_utc(self):
        self.assertEqual(
            scout.evaluate(item(deadline_iso="2027-01-05T00:00:00Z"), NOW),
            (70, None))
        self.assertEqual(
            scout.evaluate(item(deadline_iso="2027-01-05T00:00:00"), NOW),
            (70, None))

    def test_malformed_deadline_skips_instead_of_crashing(self):
        bad = item(deadline_iso="next Friday")
        self.assertEqual(scout.evaluate(bad, NOW), (None, "invalid deadline"))

    def test_shortlist_reports_skip_reasons(self):
        body = scout.shortlist(now=NOW, watchlist=[
            item(name="Open one"),
            item(name="Paid one", entry_fee_usd=10),
            item(name="Old one", deadline_iso="2026-01-01T00:00:00Z"),
        ])
        self.assertIn("**70/100** [Open one]", body)
        self.assertIn("Paid one", body)
        self.assertIn("paid entry", body)
        self.assertIn("expired", body)


if __name__ == "__main__":
    unittest.main()
