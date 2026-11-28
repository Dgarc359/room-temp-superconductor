"""Tests for the author matching behind --online's independence check (no network)."""
import importlib.util
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location("ledger_check", os.path.join(ROOT, "tools", "ledger_check.py"))
lc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lc)


def same(g1, f1, g2, f2):
    return lc.same_author(lc.author_key(g1, f1), lc.author_key(g2, f2))


class Authors(unittest.TestCase):
    def test_different_full_first_names_are_different_people(self):
        # CaH6: Hanyu Liu (Ma et al., PRL 2022) and Haozhe Liu (Li et al., Nat Commun 2022).
        self.assertFalse(same("Hanyu", "Liu", "Haozhe", "Liu"))

    def test_initials_and_spellings_still_match(self):
        self.assertTrue(same("H.", "Liu", "Hanyu", "Liu"))
        self.assertTrue(same("Paul A.", "Ginsberg", "Paul", "Ginsberg"))
        self.assertTrue(same("J.-F.", "Dupont", "Jean-Francois", "Dupont"))
        self.assertTrue(same("Han-Yu", "Liu", "Hanyu", "Liu"))
        self.assertTrue(same("Zoë", "Müller", "Zoe", "Muller"))

    def test_a_missing_first_name_errs_toward_overlap(self):
        self.assertTrue(same("", "Liu", "Hanyu", "Liu"))

    def test_different_family_names_never_match(self):
        self.assertFalse(same("Hanyu", "Liu", "Hanyu", "Li"))
        self.assertFalse(same("H.", "Liu", "H.", "Lu"))

    def test_names_in_messages(self):
        self.assertEqual(lc.author_name(lc.author_key("Hanyu", "Liu")), "Hanyu Liu")
        self.assertEqual(lc.author_name(lc.author_key("H.", "Liu")), "H. Liu")


if __name__ == "__main__":
    unittest.main()
