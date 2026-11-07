"""O portion of AC-40; I/L completion is deliberately not inferred here."""
import unittest
from m5_review import validate_inventory, validate_links


class Handoff(unittest.TestCase):
    def test_m5_ac_40_preserved_decisions_staged_gates_owners_and_links(self):
        self.assertEqual({'decisions':12,'acceptance_families':40,'O_portions':29,'delivery_owners':19},validate_inventory())
        self.assertGreater(validate_links()['local_links'],0)
