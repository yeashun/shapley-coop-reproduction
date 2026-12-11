"""Arithmetic audit of published reference tables, not new model experiments."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAPER = 'https://papers.nips.cc/paper_files/paper/2025/file/80164880902980257ef58412322fc374-Paper-Conference.pdf'


def main():
    levels = {
        1: [[[474,511,667],[183,0,0],[900,600,300]], [[652,630,392],[0,0,0],[600,300,600]],
            [[560,472,493],[0,0,0],[600,300,300]], [[368,491,500],[764,0,0],[0,300,300]]],
        2: [[[595,374,449],[0,500,349],[900,600,600]], [[569,770,774],[0,0,0],[600,600,600]],
            [[846,605,624],[324,0,157],[300,600,600]], [[515,781,756],[0,0,199],[300,300,300]]],
        3: [[[996,773,738],[0,0,0],[600,900,900]], [[648,715,865],[346,0,0],[600,600,600]],
            [[714,648,811],[0,161,0],[600,600,600]], [[800,788,683],[0,339,356],[600,300,300]]],
    }
    refs = {1:[29.52,26.09,22.16,22.22], 2:[28.26,25.24,24.06,22.43], 3:[27.89,24.87,23.52,23.70]}
    rows = []
    for level, agents in levels.items():
        scores = [[sum(a[k][e] for k in range(3)) for e in range(3)] for a in agents]
        totals = [sum(a[e] for a in scores) for e in range(3)]
        predicted = [sum(a[e]/totals[e]*100 for e in range(3))/3 for a in scores]
        rows.append(dict(level=level, source=PAPER, table=f'Table {level+3}',
            transcribed_damage_heal_taunt=agents,
            candidate_formula='mean_over_episodes((damage+healing+taunt)/team_total_contribution)*100',
            reconstructed_percent=predicted, published_expected_percent=refs[level],
            difference_percentage_points=[p-r for p,r in zip(predicted,refs[level])],
            exact_shapley_claim=False))
    out = ROOT/'results/audit'
    out.mkdir(parents=True, exist_ok=True)
    (out/'raid_expected_reward_check.json').write_text(json.dumps(rows,indent=2),encoding='utf-8')
    print('Published table arithmetic audit saved; candidate formula is NOT verified for all rows.')


if __name__ == '__main__':
    main()
