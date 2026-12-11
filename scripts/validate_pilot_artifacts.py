"""Independent artifact integrity/accounting check; makes no API requests."""
import hashlib
import json
from pathlib import Path
from decimal import Decimal

ROOT = Path(__file__).resolve().parents[1]


def main():
    run_id = 'escape_pilot_20261130_v1'
    run, logs = ROOT/'results/live'/run_id, ROOT/'logs/live'/run_id
    manifest = json.loads((run/'manifest.json').read_text(encoding='utf-8'))
    cfg = manifest['config']
    ledger = json.loads((logs/'ledger.json').read_text(encoding='utf-8'))
    costs = json.loads((run/'cost_summary.json').read_text(encoding='utf-8'))
    errors = []
    def check(ok, code):
        if not ok:
            errors.append(code)
    check(sum(e['reservation_cny'] for e in ledger) <= cfg['budget_cny'], 'budget_exceeded')
    check(manifest['python'].startswith('3.10.'), 'wrong_python')
    check(not any(e['status'] == 'inflight' for e in ledger), 'unfinished_request')
    check(costs['api_calls'] == len(ledger), 'total_calls')
    for field in ('prompt_tokens', 'completion_tokens'):
        check(costs[field] == sum(e.get('usage', {}).get(field, 0) for e in ledger), 'total_'+field)
    check(abs(costs['estimated_cost_cny'] - sum(e.get('estimated_cost_cny', 0) for e in ledger)) < 1e-8, 'total_estimated_cost')
    for i, entry in enumerate(ledger):
        request = json.loads((logs/entry['request_file']).read_text(encoding='utf-8'))
        payload = json.dumps(request, ensure_ascii=False).encode('utf-8')
        check(hashlib.sha256(payload).hexdigest() == entry['request_hash'], f'request_hash_{i}')
        check(request['model'] == cfg['model'], f'model_{i}')
        check(request['temperature'] == cfg['temperature'], f'temperature_{i}')
        check('Authorization' not in request and 'api_key' not in request, f'credential_field_{i}')
        if entry['status'] == 'success':
            response = json.loads((logs/entry['response_file']).read_text(encoding='utf-8'))
            check(response['usage'] == entry['usage'], f'usage_{i}')
    total_trials = 0
    for method in cfg['methods']:
        for seed in cfg['seeds']:
            identifier = f'{method.replace("+", "_")}_{seed}'
            path = run/(identifier + '.json')
            check(path.exists(), 'missing_'+identifier)
            if not path.exists():
                continue
            total_trials += 1
            trial = json.loads(path.read_text(encoding='utf-8'))
            entries = [e for e in ledger if e['call_id'].startswith(identifier+'/')]
            check(trial['api_calls'] == len(entries), 'calls_'+identifier)
            check(trial['prompt_tokens'] == sum(e.get('usage',{}).get('prompt_tokens',0) for e in entries), 'input_tokens_'+identifier)
            check(trial['completion_tokens'] == sum(e.get('usage',{}).get('completion_tokens',0) for e in entries), 'output_tokens_'+identifier)
            if 'final_rewards' not in trial:
                continue  # Retained runtime failures are legitimate outcomes.
            original = {k:Decimal(str(v)) for k,v in trial['original_rewards'].items()}
            final = {k:Decimal(str(v)) for k,v in trial['final_rewards'].items()}
            expected = dict(original)
            for transfer in trial['transfers']:
                amount = Decimal(str(transfer['amount']))
                check(amount >= 0, 'negative_transfer_'+identifier)
                expected[transfer['sender']] -= amount
                expected[transfer['receiver']] += amount
            check(all(abs(expected[k]-final[k]) < Decimal('1e-8') for k in final), 'transfer_ledger_'+identifier)
            check(abs(sum(original.values())-sum(final.values())) < Decimal('1e-8'), 'conservation_'+identifier)
            if trial['success']:
                check(sum(original.values()) == Decimal(9), 'success_total_'+identifier)
            else:
                check(sum(original.values()) == Decimal(-2), 'failure_total_'+identifier)
    output = dict(run_id=run_id, trials=total_trials, requests=len(ledger), checks_passed=not errors, errors=errors)
    (run/'validation.json').write_text(json.dumps(output,indent=2),encoding='utf-8')
    print(json.dumps(output,indent=2))
    if errors:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
