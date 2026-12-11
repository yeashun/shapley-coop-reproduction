# Escape Room 离线诊断

更新：2026-11-29。**这里记录的是合成测试，不是四组真实模型实验。**

## 旧记录处理

上次脚本为四个论文方法贴了标签，但 STS/SC 都使用 Banzhaf 实现，动作也由 mock 决定。因此那些“成功次数”只反映预设测试数据，不能推断模型合作能力。旧日志、汇总、脚本和报告已原样保存到 [历史归档](../archive/README.md)，不删除失败记录，也不纳入论文统计。

## 当前诊断

[脚本](../scripts/escape_room_smoke.py) 明确导入官方 `social_dilemma_game_agent.py`，在导入前用禁止联网的替身覆盖模型适配器，不会实例化 API 客户端。

三个用例：无协商、普通协商、官方 Shapley 提示词。用例名称不再借用论文四组标签。互补动作由固定 fixture 产生，仅用于检查矩阵。

验证内容：

- 原始互补动作收益总和为 9。
- 对任意测试转移（20%，不是公平目标）调用官方 calculate_payoffs，检验总收益守恒。
- CoT 开关确实控制 Shapley 提示词；提示词不含 Banzhaf。
- 返回 halt negotiation 后仍继续协商，复现了官方终止判断缺陷。

这只验证转移公式，不能证明 Game.play 实际执行了协商转移。官方 play 中的结算调用仍被注释。

## 数据口径

每次写入 `logs/diagnostics/<run_id>/calls.jsonl` 和 `results/diagnostics/<run_id>/summary.json`。记录 `record_type=synthetic_diagnostic`、`paper_method=null`、真实 `api_calls=0`，mock_calls 单独计数。

没有真实模型版本、Token 消耗、分配误差、四组成功率或 Figure 3 结果。真实四组各 3 次仍为待办。
