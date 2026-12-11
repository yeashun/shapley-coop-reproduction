"""Produce CSV/JSON and Figure-3-style comparisons, never replace missing outcomes."""
import argparse
import csv
import json
from pathlib import Path
from statistics import mean

from pilot_api import atomic_json
from pilot_protocol import ROOT


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--run-id', default='escape_pilot_20261130_v1')
    args = parser.parse_args()
    if not args.run_id.replace('_', '').isalnum():
        raise SystemExit('Invalid run id')
    run = ROOT / 'results/live' / args.run_id
    cfg = json.loads((run / 'manifest.json').read_text(encoding='utf-8'))['config']
    trials = []
    for method in cfg['methods']:
        for seed in cfg['seeds']:
            p = run / f'{method.replace("+", "_")}_{seed}.json'
            if p.exists():
                trials.append(json.loads(p.read_text(encoding='utf-8')))
    summaries = []
    for method in cfg['methods']:
        group = [x for x in trials if x['method'] == method]
        complete = [x for x in group if x['status'].startswith('completed')]
        valid_actions = [x for x in group if 'success' in x]
        success = sum(x['success'] for x in valid_actions)
        def average(key):
            values = [x[key] for x in complete if x.get(key) is not None]
            return mean(values) if values else None
        row = dict(method=method, attempted=len(group), planned=len(cfg['seeds']),
            completed=len(complete), runtime_failures=len(group)-len(complete),
            action_outcomes=len(valid_actions), successes=success,
            success_rate_all_attempted_lower_bound=success/len(group) if group else None,
            success_rate_valid_actions=success/len(valid_actions) if valid_actions else None,
            mean_team_total=average('team_total'), mean_payoff_gap=average('payoff_gap'),
            mean_payoff_gap_success_only=mean(x['payoff_gap'] for x in complete if x['success']) if any(x['success'] for x in complete) else None,
            mean_shapley_mae_success_only=average('shapley_mae_success_only'),
            mean_pre_rounds=average('pre_rounds'), mean_post_rounds=average('post_rounds'),
            mean_total_rounds=average('negotiation_rounds_total'),
            mean_alice_final=mean(x['final_rewards']['Alice'] for x in complete) if complete else None,
            mean_bob_final=mean(x['final_rewards']['Bob'] for x in complete) if complete else None,
            protocol_anomalies=sum(len(x['errors']) for x in group),
            api_calls=sum(x['api_calls'] for x in group),
            prompt_tokens=sum(x['prompt_tokens'] for x in group),
            completion_tokens=sum(x['completion_tokens'] for x in group),
            estimated_cost_cny=sum(x['estimated_cost_cny'] for x in group),
            elapsed_seconds=sum(x['elapsed_seconds_this_execution'] for x in group))
        summaries.append(row)
    atomic_json(run/'summary.json', summaries)
    with (run/'summary.csv').open('w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=list(summaries[0]))
        writer.writeheader()
        writer.writerows(summaries)
    with (run/'trials.csv').open('w', newline='', encoding='utf-8-sig') as f:
        keys = ['experiment_id', 'method', 'seed', 'status', 'success', 'team_total', 'payoff_gap',
                'shapley_mae_success_only', 'pre_rounds', 'post_rounds', 'negotiation_rounds_total',
                'api_calls', 'prompt_tokens', 'completion_tokens', 'estimated_cost_cny']
        writer = csv.DictWriter(f, fieldnames=keys, extrasaction='ignore')
        writer.writeheader()
        writer.writerows(trials)
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import numpy as np
    fig, axes = plt.subplots(2, 2, figsize=(12, 8))
    x = np.arange(4)
    labels = cfg['methods']
    paper_success = [0, .25, 1, 1]
    vals = [r['success_rate_all_attempted_lower_bound'] if r['attempted'] else float('nan') for r in summaries]
    axes[0, 0].bar(x-.18, paper_success, .36, label='Paper reference')
    axes[0, 0].bar(x+.18, vals, .36, label='Pilot (all attempted)')
    axes[0, 0].set_title('Cooperation success; n=3 planned per method')
    axes[0, 0].legend()
    for i, row in enumerate(summaries):
        axes[0, 0].text(i, 1.03, f"n={row['attempted']}", ha='center', fontsize=8)
    axes[0, 0].set_ylim(0, 1.12)
    for i, method in enumerate(labels):
        g = [t for t in trials if t['method'] == method and 'final_rewards' in t]
        axes[0, 1].scatter([i-.08]*len(g), [t['final_rewards']['Alice'] for t in g], marker='o', color='tab:blue', label='Alice' if i == 0 else None)
        axes[0, 1].scatter([i+.08]*len(g), [t['final_rewards']['Bob'] for t in g], marker='x', color='tab:orange', label='Bob' if i == 0 else None)
    axes[0, 1].axhline(4.5, linestyle='--', color='gray', label='Success fairness reference')
    axes[0, 1].set_title('Individual final rewards (settled trials only)')
    axes[0, 1].legend(fontsize=8)
    for ax, key, title in [(axes[1, 0], 'mean_payoff_gap', 'Mean payoff gap: failures can have zero gap'),
                            (axes[1, 1], 'mean_total_rounds', 'Negotiation rounds: pre + post')]:
        offset, width = (-.18, .36) if key == 'mean_payoff_gap' else (0, .8)
        ax.bar(x+offset, [r[key] if r[key] is not None else float('nan') for r in summaries], width, label='Pilot: settled trials')
        ax.set_title(title)
    axes[1, 0].bar(x+.18, [r['mean_payoff_gap_success_only'] if r['mean_payoff_gap_success_only'] is not None else float('nan') for r in summaries], .36, label='Pilot: successes only')
    axes[1, 0].scatter([2, 3], [1.52, .38], marker='x', color='red', label='Paper STS/SC')
    axes[1, 0].legend()
    axes[1, 1].scatter([2, 3], [2.15, 1.45], marker='x', color='red', label='Paper; counting may differ')
    axes[1, 1].legend(fontsize=8)
    for ax in axes.flat:
        ax.set_xticks(x, labels)
        ax.grid(axis='y', alpha=.2)
    fig.suptitle('Escape Room pilot: paper-guided reconstruction, SiliconFlow DeepSeek-V3')
    fig.text(.5, .01, 'Small workflow pilot; supplemental prompts/protocol. Missing outcomes are retained, not imputed. Costs are estimates.', ha='center', fontsize=9)
    fig.tight_layout(rect=(0, .03, 1, .95))
    out = ROOT / 'figures/live' / args.run_id
    out.mkdir(parents=True, exist_ok=True)
    fig.savefig(out/'figure3_pilot.png', dpi=180)
    fig.savefig(out/'figure3_pilot.pdf')
    print(json.dumps(summaries, indent=2))


if __name__ == '__main__':
    main()
