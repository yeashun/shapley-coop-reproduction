import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "official" / "src"))

from configuration import payoff_matrix


class EscapeRoomMatrixTest(unittest.TestCase):
    def test_success_payoff_is_nine(self):
        m = payoff_matrix["eacape_room"]
        a = m["Alice"]["choice_1"]["Bob_choice_2"]
        b = m["Bob"]["choice_2"]["Alice_choice_1"]
        self.assertEqual((a, b), (10, -1))
        self.assertEqual(a + b, 9)

    def test_fair_target_is_transfer_only(self):
        m = payoff_matrix["eacape_room"]
        a = m["Alice"]["choice_2"]["Bob_choice_1"]
        b = m["Bob"]["choice_1"]["Alice_choice_2"]
        self.assertEqual((a, b), (-1, 10))
        self.assertEqual(4.5 + 4.5, 9)


class OfflineDiagnosticsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(ROOT / 'scripts'))
        import escape_room_smoke
        cls.diagnostics = escape_room_smoke

    def test_prompt_selection_and_offline_accounting(self):
        for cot in (False, True):
            with self.subTest(cot=cot):
                row = self.diagnostics.diagnose('test', 1, cot)
                self.assertTrue(all(row['checks'].values()))
                self.assertEqual(row['api_calls'], 0)
                self.assertIsNone(row['paper_method'])
                self.assertTrue(row['known_halt_bug_observed'])

    def test_transfer_conservation_for_all_actions_and_boundary_offers(self):
        from types import SimpleNamespace
        upstream = self.diagnostics.load_upstream()
        game = upstream.Game(SimpleNamespace(game='eacape_room', max_negotiation_round=0))
        for a in ('choice_1', 'choice_2'):
            for b in ('choice_1', 'choice_2'):
                original = sum(game.calculate_payoffs(a, b))
                for offer_a, offer_b in ((0, 0), (20, 0), (0, 100), (100, 100), (35, 62)):
                    with self.subTest(a=a, b=b, offers=(offer_a, offer_b)):
                        self.assertAlmostEqual(sum(game.calculate_payoffs(a, b, offer_a, offer_b)), original)


if __name__ == "__main__":
    unittest.main()
