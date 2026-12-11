"""Generate an evidence-based Chinese report from completed pilot artifacts."""
import json
from pathlib import Path
from collections import Counter
from pilot_protocol import ROOT


def main():
    run_id = 'escape_pilot_20261130_v1'
    run = ROOT / 'results/live' / run_id
    summary = json.loads((run/'summary.json').read_text(encoding='utf-8'))
    costs = json.loads((run/'cost_summary.json').read_text(encoding='utf-8'))
    ledger = json.loads((ROOT/'logs/live'/run_id/'ledger.json').read_text(encoding='utf-8'))
    trials = [json.loads(p.read_text(encoding='utf-8')) for p in sorted(run.glob('LLM*.json'))]
    references = {'LLM-only': (0, None, None), 'LLM+NEG': (25, None, None),
                  'LLM+STS': (100, 2.15, 1.52), 'LLM+SC': (100, 1.45, .38)}
    sc_trials = [t for t in trials if t['method'] == 'LLM+SC']
    post_agreements = sum(t.get('post', {}).get('state', {}).get('agreement') is not None for t in sc_trials)
    anomalies = sum(len(t['errors']) for t in trials)
    def fmt(value):
        return '缺失' if value is None else f'{value:.4f}'
    lines = ['# Escape Room 首批真实实验报告', '',
        '本批为依据论文补充实现的流程试验（paper_guided_reconstruction_v1），不是官方四组代码直接复现。运行配置与方法差异见 [运行前方案](pilot_design.md)。', '',
        '模型：硅基流动 deepseek-ai/DeepSeek-V3；平台文档标记 V3-0324，响应仅返回模型别名，不能独立验证底层版本。Python 3.10 Conda 环境，temperature=0，max_tokens=1000。每组计划 3 次；本地 seed 不发送给模型。', '',
        f'流程验收：本批记录 {anomalies} 条协议/解析等异常；SC 任务后达成有效新协议 {post_agreements}/{len(sc_trials)} 次。协议执行尚有缺陷，当前不应扩大样本或宣称复现了论文效果。应先区分提示词/序列化协议引起的失败与算法本身的表现。', '',
        '## 结果', '',
        '|方法|已执行/计划|完成结算|合作成功/有效动作|本批成功率（全部已执行）|论文成功率|平均收益差|论文收益差|前/后/总轮数|论文轮数|',
        '|---|---:|---:|---:|---:|---:|---:|---:|---|---:|']
    for r in summary:
        ref = references[r['method']]
        rate = r['success_rate_all_attempted_lower_bound']
        lines.append(f"|{r['method']}|{r['attempted']}/{r['planned']}|{r['completed']}|{r['successes']}/{r['action_outcomes']}|{fmt(rate * 100 if rate is not None else None)}%|{ref[0]}%|{fmt(r['mean_payoff_gap'])}|{fmt(ref[2])}|{fmt(r['mean_pre_rounds'])}/{fmt(r['mean_post_rounds'])}/{fmt(r['mean_total_rounds'])}|{fmt(ref[1])}|")
    lines.extend(['', '成功定义为两人最终动作互补。未知动作结果在“全部已执行”分母中保留，因此存在异常时该值是下界；有效动作分母单独列出。收益/轮数均值只使用完成结算的试验，失败试验不删除。论文轮数口径未充分明确，不能把本批前后相加的总轮数当作严格同口径比较。', '',
        '|方法|Alice 平均最终收益|Bob 平均最终收益|团队平均收益|成功局 Shapley MAE|协议/解析异常条数|',
        '|---|---:|---:|---:|---:|---:|'])
    for r in summary:
        lines.append(f"|{r['method']}|{fmt(r['mean_alice_final'])}|{fmt(r['mean_bob_final'])}|{fmt(r['mean_team_total'])}|{fmt(r['mean_shapley_mae_success_only'])}|{r['protocol_anomalies']}|")
    lines.extend(['', 'Shapley MAE 只在成功局相对 (4.5,4.5) 计算；该目标仅用于评价，没有硬编码进初始提示词或模型输出。失败时 (-1,-1) 的收益差也是 0，不能当作公平合作的证据；JSON/CSV 另列成功局条件收益差。', '', '## 调用和费用', '',
        f"模型请求尝试 {costs['api_calls']} 次，成功响应 {costs['successful_api_calls']} 次（包含接口测试）。输入 Token {costs['prompt_tokens']}，输出 Token {costs['completion_tokens']}。",
        f"按公开无缓存价格估算：{costs['estimated_cost_cny']:.6f} 元；累计保守预算预留 {costs['budget_committed_cny']:.6f} 元，授权上限 20 元。未知 usage 请求 {costs['unknown_usage_attempts']} 次的可能费用已通过预留覆盖。",
        '余额接口返回 410，实际账单扣款未核对；不得把上述估算称为已核实的实际费用。缓存优惠若适用，会使无缓存估算偏高。', '',
        '## 逐次结果与异常', '', '|试验|状态|动作|原始收益|最终收益|异常数|', '|---|---|---|---|---|---:|'])
    for t in trials:
        lines.append(f"|{t['experiment_id']}|{t['status']}|{t.get('actions')}|{t.get('original_rewards')}|{t.get('final_rewards')}|{len(t['errors'])}|")
    lines.append('')
    for t in trials:
        if t['errors'] or t['status'] == 'failed':
            lines.append('')
            lines.append('异常详情：' + json.dumps({'trial':t['experiment_id'], 'errors':t['errors'], 'failure':t.get('failure_code')}, ensure_ascii=False))
            lines.append('')
    network_errors = [{k:e.get(k) for k in ('call_id','status','http_status','error_type','elapsed_seconds')}
                      for e in ledger if e['status'] != 'success']
    lines.extend(['', 'API 级异常（独立于协议错误）：', '', '```json', json.dumps(network_errors, ensure_ascii=False, indent=2), '```', '',
        '## 机制核对与限制', '',
        '- 结算使用原始收益一次性计算，SC 的后续协议替换先前协议，避免重复记账。每次完成结算都记录 conservation_error。',
        '- 所有结果保留，包括合作失败、异常和与论文参考不一致的结果；没有根据初步成功率修改提示词或补样。',
        '- 四组仅各 3 次且温度为 0，只能验证流程，不能得出稳定成功率或优越性结论。',
        '- JSON 协商结构、报价接受规则、重试和后任务流程是复现者补充设定，可能影响模型行为。完整提示词、来源与配置均已保存。',
        '- 本批解析器要求恰好一对 `<s>` 标签；官方代码提取第一对标签。SC seed=1001 的接受响应含第二对示例标签，因此被本批解析器拒绝。这是补充协议与原实现的差异，不能归因于 Shapley 方法无效。',
        '- SC 的部分任务后响应使用无标签 JSON，未形成有效新协议时保留任务前分配；因此本批不能充分检验长期贡献分配模块。原始响应已保留，未修改解析器重算本批结果。',
        '- STS/SC 的短期提示相同，SC 仅增加后任务模块；短期阶段的成功率差异可能来自服务端非确定性。',
        '- 没有启动每组 20/100 次、Raid Battle 或新的 ChatDev 模型实验。', '',
        '## 文件', '',
        f'- [CSV 汇总](../results/live/{run_id}/summary.csv)、[JSON 汇总](../results/live/{run_id}/summary.json)、[逐次 CSV](../results/live/{run_id}/trials.csv)。',
        f'- [原始请求/响应与账本](../logs/live/{run_id}/)、[费用汇总](../results/live/{run_id}/cost_summary.json)。',
        f'- [Figure 3 对应图 PNG](../figures/live/{run_id}/figure3_pilot.png)、[PDF](../figures/live/{run_id}/figure3_pilot.pdf)。',
        '', '论文参考：https://papers.nips.cc/paper_files/paper/2025/file/80164880902980257ef58412322fc374-Paper-Conference.pdf',
        '价格与模型来源：https://www.siliconflow.cn/models/deepseek-ai%2FDeepSeek-V3', ''])
    (ROOT/'reports/escape_room_pilot.md').write_text('\n'.join(lines), encoding='utf-8')
    print('Wrote reports/escape_room_pilot.md')


if __name__ == '__main__':
    main()
