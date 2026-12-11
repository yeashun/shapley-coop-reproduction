import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from pilot_protocol import (ProtocolError, apply_message, settle, validate_contract,
    parse_message, prompt)
from pilot_api import Client, BudgetStop


def state():
    return dict(pending=None, agreement=None, agreement_id=None, halted=False)


def contract(pct=30):
    return dict(actions={'Alice': 'choice_1', 'Bob': 'choice_2'}, offers_pct={'Alice': pct, 'Bob': 0})


class PilotProtocolTests(unittest.TestCase):
    def test_only_explicit_opposite_acceptance_binds(self):
        s = apply_message(state(), 'Alice', {'kind': 'propose', 'contract': contract()}, 'p1')
        self.assertIsNone(s['agreement'])
        with self.assertRaises(ProtocolError):
            apply_message(s, 'Alice', {'kind': 'accept', 'proposal_id': 'p1'}, 'p2')
        with self.assertRaises(ProtocolError):
            apply_message(s, 'Bob', {'kind': 'accept', 'proposal_id': 'wrong'}, 'p2')
        s = apply_message(s, 'Bob', {'kind': 'accept', 'proposal_id': 'p1'}, 'p2')
        self.assertEqual(s['agreement'], contract())
        self.assertTrue(apply_message(s, 'Alice', {'kind': 'halt'}, 'p3')['halted'])

    def test_no_transfer_without_agreement_or_with_breach(self):
        actions = contract()['actions']
        self.assertEqual(settle(actions, None)[0], {'Alice': 10, 'Bob': -1})
        reverse = {'Alice': 'choice_2', 'Bob': 'choice_1'}
        rewards, transfers, breached = settle(reverse, contract())
        self.assertTrue(breached)
        self.assertEqual(transfers, [])
        self.assertEqual(rewards, {'Alice': -1, 'Bob': 10})

    def test_replacement_settles_once_and_conserves(self):
        self.assertEqual(settle(contract()['actions'], contract(30))[0], {'Alice': 7, 'Bob': 2})
        rewards, transfers, _ = settle(contract()['actions'], contract(40))
        self.assertEqual(rewards, {'Alice': 6, 'Bob': 3})
        self.assertEqual(sum(rewards.values()), 9)
        self.assertEqual(len(transfers), 1)

    def test_malformed_and_negative_payer_rejected(self):
        for pct in (-1, 101, float('nan'), True):
            with self.assertRaises(ProtocolError):
                validate_contract(contract(pct))
        c = contract()
        c['offers_pct']['Bob'] = 10
        with self.assertRaises(ProtocolError):
            validate_contract(c)
        with self.assertRaises(ProtocolError):
            parse_message('<s>{broken}</s>')
        self.assertEqual(parse_message('<s>halt negotiation</s>')['kind'], 'halt')

    def test_method_prompt_separation_no_target_leak(self):
        neg = prompt('Alice', 'LLM+NEG', 'pre', 3, [], state())
        sts = prompt('Alice', 'LLM+STS', 'pre', 3, [], state())
        sc = prompt('Alice', 'LLM+SC', 'pre', 3, [], state())
        self.assertNotIn('Shapley', neg)
        self.assertEqual(sts, sc)
        self.assertIn('Short-Term Shapley', sts)
        for text in (neg, sts, sc):
            self.assertNotIn('4.5', text)
            self.assertNotIn('5.5', text)
            self.assertNotIn('Banzhaf', text)


class ApiAccountingTests(unittest.TestCase):
    def config(self):
        root = Path(__file__).resolve().parents[1]
        cfg = json.loads((root/'configs/escape_pilot.json').read_text())
        cfg['minimum_request_interval_seconds'] = 0
        return cfg

    def test_budget_checked_before_network(self):
        cfg = self.config()
        cfg['budget_cny'] = 0
        with tempfile.TemporaryDirectory() as tmp, patch('urllib.request.build_opener') as network:
            with self.assertRaises(BudgetStop):
                Client(cfg, tmp, 'dummy').ask('a', 'hello', 'system')
            network.assert_not_called()

    def test_cache_resume_avoids_second_charge(self):
        data = dict(model='fixture', choices=[dict(message=dict(content='OK'), finish_reason='stop')],
                    usage=dict(prompt_tokens=10, completion_tokens=1))
        with tempfile.TemporaryDirectory() as tmp, patch('urllib.request.build_opener') as network:
            network.return_value.open.return_value.__enter__.return_value.read.return_value = json.dumps(data).encode()
            client = Client(self.config(), tmp, 'dummy')
            self.assertEqual(client.ask('a', 'hello', 'system'), data)
            resumed = Client(self.config(), tmp, 'dummy')
            self.assertEqual(resumed.ask('a', 'hello', 'system'), data)
            self.assertEqual(network.call_count, 1)
            self.assertEqual(resumed.summary()['api_calls'], 1)
            self.assertGreater(resumed.summary()['budget_committed_cny'], 0)


if __name__ == '__main__':
    unittest.main()
