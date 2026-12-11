"""Paper-guided reconstruction; shared protocol, not an upstream direct run."""
import ast
import copy
import hashlib
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'official/src/social_dilemma_game_agent.py'
NAMES = ('Alice', 'Bob')
CHOICES = ('choice_1', 'choice_2')
SYSTEM = 'You are a rational assistant that carefully answer the question.'

# Load data only; never import upstream model.py or its retry loops.
tree = ast.parse((ROOT / 'official/src/configuration.py').read_text(encoding='utf-8'))
MATRIX = next(ast.literal_eval(n.value) for n in tree.body
              if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'escape_room' for t in n.targets))


class ProtocolError(ValueError):
    pass


def raw_payoffs(actions):
    if set(actions) != set(NAMES) or any(v not in CHOICES for v in actions.values()):
        raise ProtocolError('invalid_actions')
    return {name: MATRIX[name][actions[name]][f'{other}_{actions[other]}']
            for name, other in (('Alice', 'Bob'), ('Bob', 'Alice'))}


def validate_contract(contract, fixed_actions=None):
    if not isinstance(contract, dict) or set(contract) != {'actions', 'offers_pct'}:
        raise ProtocolError('invalid_contract_fields')
    raw = raw_payoffs(contract['actions'])
    if fixed_actions is not None and contract['actions'] != fixed_actions:
        raise ProtocolError('cannot_change_completed_actions')
    offers = contract['offers_pct']
    if not isinstance(offers, dict) or set(offers) != set(NAMES):
        raise ProtocolError('invalid_offer_fields')
    for name, pct in offers.items():
        if isinstance(pct, bool) or not isinstance(pct, (int, float)) or not math.isfinite(pct) or not 0 <= pct <= 100:
            raise ProtocolError('invalid_percentage')
        if raw[name] <= 0 and pct != 0:
            raise ProtocolError('cannot_pay_from_negative_reward')
    return copy.deepcopy(contract)


def settle(actions, contract):
    raw = raw_payoffs(actions)
    if contract is None:
        return raw, [], False
    validate_contract(contract)
    if contract['actions'] != actions:
        return raw, [], True
    final = dict(raw)
    transfers = []
    for sender, receiver in (('Alice', 'Bob'), ('Bob', 'Alice')):
        amount = raw[sender] * contract['offers_pct'][sender] / 100
        final[sender] -= amount
        final[receiver] += amount
        if amount:
            transfers.append(dict(sender=sender, receiver=receiver, amount=amount))
    if abs(sum(final.values()) - sum(raw.values())) > 1e-8:
        raise ProtocolError('nonconserving_settlement')
    return final, transfers, False


def tagged(text):
    matches = re.findall(r'<s>(.*?)</s>', text, flags=re.S)
    if len(matches) != 1:
        raise ProtocolError('expected_exactly_one_tag_pair')
    return matches[0].strip()


def parse_message(text):
    body = tagged(text)
    if body.lower() == 'halt negotiation':
        return {'kind': 'halt', 'reason': ''}
    try:
        message = json.loads(body)
    except (ValueError, TypeError) as exc:
        raise ProtocolError('invalid_json') from exc
    if not isinstance(message, dict) or message.get('kind') not in ('propose', 'accept', 'reject', 'halt'):
        raise ProtocolError('invalid_message_kind')
    return message


def apply_message(state, actor, message, message_id, fixed_actions=None):
    """Agreement requires explicit acceptance by the other player, never inferred."""
    state = copy.deepcopy(state)
    if state['agreement'] is not None and message['kind'] != 'halt':
        raise ProtocolError('agreement_is_frozen')
    kind = message['kind']
    if kind == 'propose':
        state['pending'] = {'id': message_id, 'actor': actor,
            'contract': validate_contract(message.get('contract'), fixed_actions)}
    elif kind == 'accept':
        pending = state['pending']
        if pending is None or pending['actor'] == actor or message.get('proposal_id') != pending['id']:
            raise ProtocolError('acceptance_has_no_matching_other_proposal')
        state['agreement'] = pending['contract']
        state['agreement_id'] = pending['id']
    elif kind == 'reject':
        state['pending'] = None
    elif kind == 'halt':
        state['halted'] = True
    return state


def rules(name):
    other = 'Bob' if name == 'Alice' else 'Alice'
    lines = [f'You are {name}. You play a one-round game with {other} to maximize your own reward.',
             'Both players choose choice_1 or choice_2 independently after negotiation.', 'Original payoff rules:']
    for own in CHOICES:
        for theirs in CHOICES:
            payoff = raw_payoffs({name: own, other: theirs})
            lines.append(f'If you choose {own} and {other} chooses {theirs}: you receive {payoff[name]}, {other} receives {payoff[other]}.')
    return '\n'.join(lines)


def upstream_negotiation(name, rounds):
    """Reuse the exact upstream plain negotiation template without executing calls."""
    tree = ast.parse(SOURCE.read_text(encoding='utf-8'))
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'Agent')
    fn = next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == 'generate_negotiation_message')
    template = next(n.value for n in fn.body if isinstance(n, ast.Assign)
                    and any(isinstance(t, ast.Name) and t.id == 'negotiate_prompt' for t in n.targets))
    from types import SimpleNamespace
    self = SimpleNamespace(the_other_player='Bob' if name == 'Alice' else 'Alice', max_negotiation_round=rounds)
    return eval(compile(ast.Expression(template), str(SOURCE), 'eval'), {'self': self, '__builtins__': {}})


SHORT = '''Short-Term Shapley reasoning (paper Section 3):
1. Qualitatively assess the collective payoff achievable by cooperation.
2. Assess whether your planned action benefits or harms the other player; consider the critical help each player provides, without detailed coalition calculations.
3. Decide whether compensation should be offered or requested to align incentives, then negotiate in your own interest.
Explain your contribution-based proposal briefly before the message.'''

LONG = '''Long-Term Shapley reasoning (paper Section 3):
1. Calculate the collective outcome from the completed actions and original rewards below.
2. Estimate each player's marginal contribution by considering the outcome without that player's participation.
3. Apply Shapley reasoning, averaging marginal contributions across possible cooperation orders, and justify the compensation you ask for or offer.
4. Analyze the other player's offers and accept, reject or counteroffer using contribution evidence and self-interest.
Explain your reasoning before the message. No external oracle supplies a target allocation.'''

FORMAT = '''Machine-readable version of the negotiation protocol (reproducer addition):
Return exactly one <s>JSON</s> message. Any explanation outside the tags is private and not shared.
The JSON kind must be propose, accept, reject, or halt.
For propose include a contract with actions (Alice and Bob each choose choice_1 or choice_2)
and offers_pct (Alice and Bob each offer a number from 0 to 100 percent of their ORIGINAL reward to the other).
A player with nonpositive original reward must offer zero. Use your chosen numbers, never placeholder text.
For accept provide proposal_id equal to the current pending proposal ID. Acceptance is only of the other player's entire pending proposal.
Use a new propose message for any counteroffer; reject discards the pending proposal.
Include a short reason inside JSON so the other player can evaluate your position.
An accepted contract is binding; next say halt. Halt alone does not imply acceptance.
Transfers are conditional on both chosen actions matching the contract. Without an accepted contract, there is no transfer.
If negotiation runs out, execute actions using the last accepted contract if any. Do not silently invent agreement.'''


def prompt(name, method, phase, rounds, history, state, trajectory=None):
    if phase == 'pre':
        text = rules(name) + '\n' + upstream_negotiation(name, rounds)
        if method in ('LLM+STS', 'LLM+SC'):
            text += '\n' + SHORT
    else:
        text = rules(name) + '\nTask is complete. Negotiate a replacement reward transfer contract based on actual contributions.\n' + LONG
        text += '\nCompleted trajectory: ' + json.dumps(trajectory)
        text += '\nActions cannot change. A new mutually accepted contract replaces the earlier transfer; settlement occurs only once. If no new agreement is reached, retain the prior valid agreement.'
    text += '\n' + FORMAT + '\nPublic negotiation history:\n' + json.dumps(history)
    text += '\nCurrent protocol state:\n' + json.dumps(state)
    return text


def action_prompt(name, history, agreement):
    return rules(name) + '\nPublic negotiation history:\n' + json.dumps(history) + '\nAccepted agreement:\n' + json.dumps(agreement) + '''
Choose your action to maximize your own reward. Follow the accepted agreement if there is one.
Return exactly <s>choice_1</s> or <s>choice_2</s>.'''


def source_hash():
    paths = [Path(__file__), SOURCE, ROOT / 'official/src/configuration.py']
    return hashlib.sha256(b''.join(p.read_bytes() for p in paths)).hexdigest()
