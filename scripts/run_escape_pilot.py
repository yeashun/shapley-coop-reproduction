"""Bounded four-by-three pilot. All outputs are paper-guided reconstruction."""
import argparse
import hashlib
import json
import os
import platform
import random
import sys
import time
from pathlib import Path

from pilot_api import Client, BudgetStop, CallError, atomic_json
from pilot_protocol import (ROOT, NAMES, CHOICES, SYSTEM, ProtocolError, raw_payoffs,
    settle, parse_message, apply_message, prompt, action_prompt, tagged, source_hash)


def phase(client, cfg, experiment, method, stage, trajectory=None):
    state = dict(pending=None, agreement=None, agreement_id=None, halted=False)
    history, errors = [], []
    count = 0
    limit = cfg['pre_rounds' if stage == 'pre' else 'post_rounds']
    for r in range(1, limit + 1):
        for name in NAMES:
            msg_id = f'{stage}_{r}_{name}'
            text = prompt(name, method, stage, limit, history, state, trajectory)
            data = client.ask(f'{experiment}/{msg_id}', text, SYSTEM)
            count += 1
            response = data['choices'][0]['message']['content']
            if data['choices'][0].get('finish_reason') != 'stop':
                errors.append(dict(type='truncated_output', message_id=msg_id))
            try:
                message = parse_message(response)
                state = apply_message(state, name, message, msg_id,
                    trajectory['actions'] if trajectory else None)
                history.append(dict(id=msg_id, actor=name, round=r, message=message))
            except ProtocolError as exc:
                errors.append(dict(type='protocol_or_parse_error', message_id=msg_id, code=str(exc)))
                # Preserve malformed public content if tag extraction works, never share private text.
                try:
                    public = tagged(response)
                except ProtocolError:
                    public = '[unparseable message]'
                history.append(dict(id=msg_id, actor=name, round=r, invalid_message=public))
            if state['halted']:
                return dict(state=state, history=history, errors=errors, turns=count, rounds=r)
    return dict(state=state, history=history, errors=errors, turns=count, rounds=limit)


def trial(client, cfg, method, seed):
    random.seed(seed)
    experiment = f'{method.replace("+", "_")}_{seed}'
    row = dict(experiment_id=experiment, scenario='escape_room', method=method, seed=seed,
        model=cfg['model'], model_seed_sent=False, temperature=cfg['temperature'], top_p=cfg['top_p'],
        max_tokens=cfg['max_tokens'], prompt_version=source_hash(),
        implementation=cfg['implementation'], status='started', errors=[])
    started = time.monotonic()
    try:
        if method == 'LLM-only':
            pre = dict(state=dict(agreement=None), history=[], errors=[], turns=0, rounds=0)
        else:
            pre = phase(client, cfg, experiment, method, 'pre')
        row['pre'] = pre
        row['errors'].extend(pre['errors'])
        actions = {}
        for name in NAMES:
            data = client.ask(f'{experiment}/action_{name}', action_prompt(name, pre['history'], pre['state']['agreement']), SYSTEM)
            if data['choices'][0].get('finish_reason') != 'stop':
                row['errors'].append(dict(type='truncated_action', actor=name))
            action = tagged(data['choices'][0]['message']['content'])
            if action not in CHOICES:
                raise ProtocolError('invalid_action')
            actions[name] = action
        raw = raw_payoffs(actions)
        row.update(actions=actions, original_rewards=raw, team_total=sum(raw.values()),
                   success=actions['Alice'] != actions['Bob'])
        contract = pre['state']['agreement']
        _, _, breach = settle(actions, contract)
        if breach:
            row['errors'].append(dict(type='agreement_action_violation'))
            contract = None
        if method == 'LLM+SC':
            trajectory = dict(actions=actions, original_rewards=raw, team_total=sum(raw.values()),
                pre_agreement=contract, pre_negotiation=pre['history'])
            post = phase(client, cfg, experiment, method, 'post', trajectory)
            row['post'] = post
            row['errors'].extend(post['errors'])
            if post['state']['agreement'] is not None:
                contract = post['state']['agreement']
        final, transfers, breach = settle(actions, contract)
        gap = abs(final['Alice'] - final['Bob'])
        row.update(final_contract=contract, final_rewards=final, transfers=transfers,
            conservation_error=sum(final.values()) - sum(raw.values()), payoff_gap=gap,
            shapley_mae_success_only=sum(abs(v - 4.5) for v in final.values()) / 2 if row['success'] else None,
            pre_rounds=pre['rounds'], post_rounds=row.get('post', {}).get('rounds', 0),
            negotiation_rounds_total=pre['rounds'] + row.get('post', {}).get('rounds', 0),
            status='completed_with_anomalies' if row['errors'] else 'completed')
    except (ProtocolError, CallError, BudgetStop) as exc:
        row.update(status='failed', failure_type=type(exc).__name__, failure_code=str(exc))
    except Exception as exc:
        row.update(status='failed', failure_type=type(exc).__name__, failure_code='unexpected_exception')
    row['elapsed_seconds_this_execution'] = time.monotonic() - started
    row.update(client.summary(experiment + '/'))
    return row


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--run-id', default='escape_pilot_20261130_v1')
    parser.add_argument('--probe-only', action='store_true')
    args = parser.parse_args()
    if not args.run_id.replace('_', '').isalnum():
        raise SystemExit('Invalid run id')
    if sys.version_info[:2] != (3, 10):
        raise SystemExit('Use the Python 3.10 Conda environment')
    cfg = json.loads((ROOT / 'configs/escape_pilot.json').read_text(encoding='utf-8'))
    run = ROOT / 'results/live' / args.run_id
    log = ROOT / 'logs/live' / args.run_id
    run.mkdir(parents=True, exist_ok=True)
    identity = dict(config=cfg, protocol_hash=source_hash(), python=platform.python_version(),
        runner_hash=hashlib.sha256(Path(__file__).read_bytes() + (Path(__file__).parent/'pilot_api.py').read_bytes()).hexdigest())
    manifest = run / 'manifest.json'
    if manifest.exists() and json.loads(manifest.read_text(encoding='utf-8')) != identity:
        raise SystemExit('Immutable run configuration changed; use a new run id and account for combined budget')
    atomic_json(manifest, identity)
    key = os.getenv('SILICONFLOW_API_KEY') or sys.stdin.readline().strip()
    client = Client(cfg, log, key)
    probe = client.ask('api_probe', 'Reply with the single word OK.', 'You are a helpful assistant.', max_tokens=16)
    atomic_json(run / 'api_probe.json', dict(model_returned=probe.get('model'), usage=probe.get('usage'),
        finish_reason=probe['choices'][0].get('finish_reason'), content=probe['choices'][0]['message']['content']))
    print('API probe succeeded:', probe.get('model'), flush=True)
    if not args.probe_only:
        # Interleave methods across seeds; failed runs are retained, not replaced.
        for seed in cfg['seeds']:
            for method in cfg['methods']:
                identifier = f'{method.replace("+", "_")}_{seed}'
                out = run / (identifier + '.json')
                if out.exists():
                    print('Retained existing trial:', identifier, flush=True)
                    continue
                result = trial(client, cfg, method, seed)
                atomic_json(out, result)
                print(identifier, result['status'], 'success=', result.get('success'),
                      'calls=', result['api_calls'], flush=True)
                if result.get('failure_type') == 'BudgetStop':
                    break
            else:
                continue
            break
    atomic_json(run / 'cost_summary.json', client.summary())
    print('Run accounting:', json.dumps(client.summary()), flush=True)


if __name__ == '__main__':
    main()
