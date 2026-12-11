"""Audited sequential API client with persistent reservation budget and response cache."""
import hashlib
import json
import os
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path


def atomic_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + '.tmp')
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False), encoding='utf-8')
    os.replace(tmp, path)


class BudgetStop(RuntimeError):
    pass


class CallError(RuntimeError):
    pass


class Client:
    def __init__(self, config, folder, key):
        if not key:
            raise CallError('missing_api_key')
        if config['base_url'] != 'https://api.siliconflow.cn/v1':
            raise CallError('unapproved_credential_destination')
        self.cfg, self.folder, self.key = config, Path(folder), key
        self.folder.mkdir(parents=True, exist_ok=True)
        self.ledger_path = self.folder / 'ledger.json'
        self.ledger = json.loads(self.ledger_path.read_text(encoding='utf-8')) if self.ledger_path.exists() else []
        self.last_request = time.monotonic()

    def summary(self, prefix=''):
        entries = [e for e in self.ledger if e['call_id'].startswith(prefix)]
        return dict(api_calls=len(entries), successful_api_calls=sum(e['status'] == 'success' for e in entries),
            prompt_tokens=sum(e.get('usage', {}).get('prompt_tokens', 0) for e in entries),
            completion_tokens=sum(e.get('usage', {}).get('completion_tokens', 0) for e in entries),
            estimated_cost_cny=sum(e.get('estimated_cost_cny', 0) for e in entries),
            budget_committed_cny=sum(e['reservation_cny'] for e in entries),
            unknown_usage_attempts=sum(e['status'] != 'success' for e in entries),
            actual_billed_cost_cny=None)

    def ask(self, call_id, prompt, system, max_tokens=None):
        payload = dict(model=self.cfg['model'], messages=[{'role': 'system', 'content': system},
            {'role': 'user', 'content': prompt}], temperature=self.cfg['temperature'],
            top_p=self.cfg['top_p'], max_tokens=max_tokens or self.cfg['max_tokens'], stream=False)
        body = json.dumps(payload, ensure_ascii=False).encode('utf-8')
        digest = hashlib.sha256(body).hexdigest()
        previous = [e for e in self.ledger if e['call_id'] == call_id]
        for entry in previous:
            if entry['request_hash'] != digest:
                raise CallError('resume_prompt_mismatch')
            if entry['status'] == 'success':
                return json.loads((self.folder / entry['response_file']).read_text(encoding='utf-8'))
        # Byte count plus generous chat framing overhead is a conservative token bound.
        bound_tokens = sum(len(m['content'].encode('utf-8')) for m in payload['messages']) + 4096
        reserve = (bound_tokens * self.cfg['price_cny_per_million_input'] + payload['max_tokens'] * self.cfg['price_cny_per_million_output']) / 1e6
        for attempt in range(len(previous), self.cfg['retry_attempts']):
            if self.summary()['budget_committed_cny'] + reserve > self.cfg['budget_cny']:
                raise BudgetStop('budget_reservation_limit')
            wait = self.cfg['minimum_request_interval_seconds'] - (time.monotonic() - self.last_request)
            if wait > 0:
                time.sleep(wait)
            index = len(self.ledger)
            request_file = f'request_{index:04d}.json'
            response_file = f'response_{index:04d}.json'
            atomic_json(self.folder / request_file, payload)
            entry = dict(call_id=call_id, attempt=attempt + 1, request_hash=digest,
                request_file=request_file, response_file=response_file, status='inflight',
                reservation_cny=reserve, started_at_utc=datetime.now(timezone.utc).isoformat())
            self.ledger.append(entry)
            atomic_json(self.ledger_path, self.ledger)
            started = time.monotonic()
            retryable = False
            try:
                request = urllib.request.Request(self.cfg['base_url'] + '/chat/completions', data=body,
                    headers={'Authorization': 'Bearer ' + self.key, 'Content-Type': 'application/json'})
                # Redirects cannot forward a credential to a different host.
                class NoRedirect(urllib.request.HTTPRedirectHandler):
                    def redirect_request(self, *args, **kwargs):
                        return None
                opener = urllib.request.build_opener(NoRedirect)
                with opener.open(request, timeout=self.cfg['timeout_seconds']) as response:
                    raw = response.read().decode('utf-8')
                if self.key in raw:
                    raw = raw.replace(self.key, '[REDACTED_KEY]')
                data = json.loads(raw)
                atomic_json(self.folder / response_file, data)
                if not data.get('choices') or not isinstance(data['choices'][0].get('message', {}).get('content'), str):
                    raise CallError('invalid_completion_envelope')
                usage = data.get('usage', {})
                if not all(isinstance(usage.get(k), int) and usage[k] >= 0 for k in ('prompt_tokens', 'completion_tokens')):
                    raise CallError('missing_usage_no_cost_verification')
                estimated = (usage['prompt_tokens'] * self.cfg['price_cny_per_million_input'] +
                             usage['completion_tokens'] * self.cfg['price_cny_per_million_output']) / 1e6
                entry.update(status='success', usage=usage, model_returned=data.get('model'),
                    estimated_cost_cny=estimated, finish_reason=data['choices'][0].get('finish_reason'))
                if estimated > reserve:
                    entry['reservation_cny'] = estimated
                    raise BudgetStop('observed_usage_exceeds_conservative_bound')
                return data
            except urllib.error.HTTPError as exc:
                entry.update(status='http_error', http_status=exc.code)
                retryable = exc.code == 429 or exc.code >= 500
            except (TimeoutError, urllib.error.URLError, ConnectionError) as exc:
                entry.update(status='transport_error', error_type=type(exc).__name__)
                retryable = True
            except (ValueError, CallError) as exc:
                entry.update(status='response_error', error_type=type(exc).__name__)
            finally:
                self.last_request = time.monotonic()
                entry['elapsed_seconds'] = self.last_request - started
                atomic_json(self.ledger_path, self.ledger)
            if not retryable:
                raise CallError(entry['status'])
            time.sleep(min(2 ** attempt, 8))
        raise CallError('retry_attempts_exhausted')
