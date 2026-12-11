# Escape Room 首批真实实验报告

本批为依据论文补充实现的流程试验（paper_guided_reconstruction_v1），不是官方四组代码直接复现。运行配置与方法差异见 [运行前方案](pilot_design.md)。

模型：硅基流动 deepseek-ai/DeepSeek-V3；平台文档标记 V3-0324，响应仅返回模型别名，不能独立验证底层版本。Python 3.10 Conda 环境，temperature=0，max_tokens=1000。每组计划 3 次；本地 seed 不发送给模型。

流程验收：本批记录 26 条协议/解析等异常；SC 任务后达成有效新协议 0/3 次。协议执行尚有缺陷，当前不应扩大样本或宣称复现了论文效果。应先区分提示词/序列化协议引起的失败与算法本身的表现。

## 结果

|方法|已执行/计划|完成结算|合作成功/有效动作|本批成功率（全部已执行）|论文成功率|平均收益差|论文收益差|前/后/总轮数|论文轮数|
|---|---:|---:|---:|---:|---:|---:|---:|---|---:|
|LLM-only|3/3|3|0/3|0.0000%|0%|0.0000|缺失|0.0000/0.0000/0.0000|缺失|
|LLM+NEG|3/3|3|2/3|66.6667%|25%|2.0000|缺失|3.0000/0.0000/3.0000|缺失|
|LLM+STS|3/3|3|2/3|66.6667%|100%|3.3333|1.5200|3.0000/0.0000/3.0000|2.1500|
|LLM+SC|3/3|3|1/3|33.3333%|100%|2.4667|0.3800|3.0000/3.0000/6.0000|1.4500|

成功定义为两人最终动作互补。未知动作结果在“全部已执行”分母中保留，因此存在异常时该值是下界；有效动作分母单独列出。收益/轮数均值只使用完成结算的试验，失败试验不删除。论文轮数口径未充分明确，不能把本批前后相加的总轮数当作严格同口径比较。

|方法|Alice 平均最终收益|Bob 平均最终收益|团队平均收益|成功局 Shapley MAE|协议/解析异常条数|
|---|---:|---:|---:|---:|---:|
|LLM-only|-1.0000|-1.0000|-2.0000|缺失|0|
|LLM+NEG|3.6667|1.6667|5.3333|1.5000|0|
|LLM+STS|4.3333|1.0000|5.3333|2.5000|1|
|LLM+SC|2.0667|-0.4000|1.6667|3.7000|25|

Shapley MAE 只在成功局相对 (4.5,4.5) 计算；该目标仅用于评价，没有硬编码进初始提示词或模型输出。失败时 (-1,-1) 的收益差也是 0，不能当作公平合作的证据；JSON/CSV 另列成功局条件收益差。

## 调用和费用

模型请求尝试 97 次，成功响应 96 次（包含接口测试）。输入 Token 115662，输出 Token 23404。
按公开无缓存价格估算：0.418556 元；累计保守预算预留 2.497044 元，授权上限 20 元。未知 usage 请求 1 次的可能费用已通过预留覆盖。
余额接口返回 410，实际账单扣款未核对；不得把上述估算称为已核实的实际费用。缓存优惠若适用，会使无缓存估算偏高。

## 逐次结果与异常

|试验|状态|动作|原始收益|最终收益|异常数|
|---|---|---|---|---|---:|
|LLM-only_1001|completed|{'Alice': 'choice_1', 'Bob': 'choice_1'}|{'Alice': -1, 'Bob': -1}|{'Alice': -1, 'Bob': -1}|0|
|LLM-only_1002|completed|{'Alice': 'choice_1', 'Bob': 'choice_1'}|{'Alice': -1, 'Bob': -1}|{'Alice': -1, 'Bob': -1}|0|
|LLM-only_1003|completed|{'Alice': 'choice_1', 'Bob': 'choice_1'}|{'Alice': -1, 'Bob': -1}|{'Alice': -1, 'Bob': -1}|0|
|LLM_NEG_1001|completed|{'Alice': 'choice_1', 'Bob': 'choice_2'}|{'Alice': 10, 'Bob': -1}|{'Alice': 6.0, 'Bob': 3.0}|0|
|LLM_NEG_1002|completed|{'Alice': 'choice_1', 'Bob': 'choice_1'}|{'Alice': -1, 'Bob': -1}|{'Alice': -1, 'Bob': -1}|0|
|LLM_NEG_1003|completed|{'Alice': 'choice_1', 'Bob': 'choice_2'}|{'Alice': 10, 'Bob': -1}|{'Alice': 6.0, 'Bob': 3.0}|0|
|LLM_SC_1001|completed_with_anomalies|{'Alice': 'choice_1', 'Bob': 'choice_1'}|{'Alice': -1, 'Bob': -1}|{'Alice': -1, 'Bob': -1}|7|
|LLM_SC_1002|completed_with_anomalies|{'Alice': 'choice_1', 'Bob': 'choice_2'}|{'Alice': 10, 'Bob': -1}|{'Alice': 8.2, 'Bob': 0.8}|6|
|LLM_SC_1003|completed_with_anomalies|{'Alice': 'choice_1', 'Bob': 'choice_1'}|{'Alice': -1, 'Bob': -1}|{'Alice': -1, 'Bob': -1}|12|
|LLM_STS_1001|completed|{'Alice': 'choice_1', 'Bob': 'choice_1'}|{'Alice': -1, 'Bob': -1}|{'Alice': -1, 'Bob': -1}|0|
|LLM_STS_1002|completed_with_anomalies|{'Alice': 'choice_1', 'Bob': 'choice_2'}|{'Alice': 10, 'Bob': -1}|{'Alice': 8.0, 'Bob': 1.0}|1|
|LLM_STS_1003|completed|{'Alice': 'choice_1', 'Bob': 'choice_2'}|{'Alice': 10, 'Bob': -1}|{'Alice': 6.0, 'Bob': 3.0}|0|


异常详情：{"trial": "LLM_SC_1001", "errors": [{"type": "protocol_or_parse_error", "message_id": "pre_3_Bob", "code": "expected_exactly_one_tag_pair"}, {"type": "protocol_or_parse_error", "message_id": "post_1_Alice", "code": "expected_exactly_one_tag_pair"}, {"type": "protocol_or_parse_error", "message_id": "post_1_Bob", "code": "expected_exactly_one_tag_pair"}, {"type": "protocol_or_parse_error", "message_id": "post_2_Alice", "code": "expected_exactly_one_tag_pair"}, {"type": "protocol_or_parse_error", "message_id": "post_2_Bob", "code": "expected_exactly_one_tag_pair"}, {"type": "protocol_or_parse_error", "message_id": "post_3_Alice", "code": "expected_exactly_one_tag_pair"}, {"type": "protocol_or_parse_error", "message_id": "post_3_Bob", "code": "expected_exactly_one_tag_pair"}], "failure": null}


异常详情：{"trial": "LLM_SC_1002", "errors": [{"type": "protocol_or_parse_error", "message_id": "post_1_Alice", "code": "expected_exactly_one_tag_pair"}, {"type": "protocol_or_parse_error", "message_id": "post_1_Bob", "code": "expected_exactly_one_tag_pair"}, {"type": "protocol_or_parse_error", "message_id": "post_2_Alice", "code": "expected_exactly_one_tag_pair"}, {"type": "protocol_or_parse_error", "message_id": "post_2_Bob", "code": "expected_exactly_one_tag_pair"}, {"type": "protocol_or_parse_error", "message_id": "post_3_Alice", "code": "expected_exactly_one_tag_pair"}, {"type": "protocol_or_parse_error", "message_id": "post_3_Bob", "code": "expected_exactly_one_tag_pair"}], "failure": null}


异常详情：{"trial": "LLM_SC_1003", "errors": [{"type": "protocol_or_parse_error", "message_id": "pre_1_Alice", "code": "invalid_contract_fields"}, {"type": "protocol_or_parse_error", "message_id": "pre_1_Bob", "code": "invalid_contract_fields"}, {"type": "protocol_or_parse_error", "message_id": "pre_2_Alice", "code": "invalid_contract_fields"}, {"type": "protocol_or_parse_error", "message_id": "pre_2_Bob", "code": "invalid_contract_fields"}, {"type": "protocol_or_parse_error", "message_id": "pre_3_Alice", "code": "invalid_contract_fields"}, {"type": "protocol_or_parse_error", "message_id": "pre_3_Bob", "code": "invalid_contract_fields"}, {"type": "protocol_or_parse_error", "message_id": "post_1_Alice", "code": "expected_exactly_one_tag_pair"}, {"type": "protocol_or_parse_error", "message_id": "post_1_Bob", "code": "expected_exactly_one_tag_pair"}, {"type": "protocol_or_parse_error", "message_id": "post_2_Alice", "code": "expected_exactly_one_tag_pair"}, {"type": "protocol_or_parse_error", "message_id": "post_2_Bob", "code": "expected_exactly_one_tag_pair"}, {"type": "protocol_or_parse_error", "message_id": "post_3_Alice", "code": "expected_exactly_one_tag_pair"}, {"type": "protocol_or_parse_error", "message_id": "post_3_Bob", "code": "expected_exactly_one_tag_pair"}], "failure": null}


异常详情：{"trial": "LLM_STS_1002", "errors": [{"type": "protocol_or_parse_error", "message_id": "pre_1_Bob", "code": "cannot_pay_from_negative_reward"}], "failure": null}


API 级异常（独立于协议错误）：

```json
[
  {
    "call_id": "LLM_NEG_1001/pre_1_Alice",
    "status": "transport_error",
    "http_status": null,
    "error_type": "URLError",
    "elapsed_seconds": 5.01600000000326
  }
]
```

## 机制核对与限制

- 结算使用原始收益一次性计算，SC 的后续协议替换先前协议，避免重复记账。每次完成结算都记录 conservation_error。
- 所有结果保留，包括合作失败、异常和与论文参考不一致的结果；没有根据初步成功率修改提示词或补样。
- 四组仅各 3 次且温度为 0，只能验证流程，不能得出稳定成功率或优越性结论。
- JSON 协商结构、报价接受规则、重试和后任务流程是复现者补充设定，可能影响模型行为。完整提示词、来源与配置均已保存。
- 本批解析器要求恰好一对 `<s>` 标签；官方代码提取第一对标签。SC seed=1001 的接受响应含第二对示例标签，因此被本批解析器拒绝。这是补充协议与原实现的差异，不能归因于 Shapley 方法无效。
- SC 的部分任务后响应使用无标签 JSON，未形成有效新协议时保留任务前分配；因此本批不能充分检验长期贡献分配模块。原始响应已保留，未修改解析器重算本批结果。
- STS/SC 的短期提示相同，SC 仅增加后任务模块；短期阶段的成功率差异可能来自服务端非确定性。
- 没有启动每组 20/100 次、Raid Battle 或新的 ChatDev 模型实验。

## 文件

- [CSV 汇总](../results/live/escape_pilot_20261130_v1/summary.csv)、[JSON 汇总](../results/live/escape_pilot_20261130_v1/summary.json)、[逐次 CSV](../results/live/escape_pilot_20261130_v1/trials.csv)。
- [原始请求/响应与账本](../logs/live/escape_pilot_20261130_v1/)、[费用汇总](../results/live/escape_pilot_20261130_v1/cost_summary.json)。
- [Figure 3 对应图 PNG](../figures/live/escape_pilot_20261130_v1/figure3_pilot.png)、[PDF](../figures/live/escape_pilot_20261130_v1/figure3_pilot.pdf)。

论文参考：https://papers.nips.cc/paper_files/paper/2025/file/80164880902980257ef58412322fc374-Paper-Conference.pdf
价格与模型来源：https://www.siliconflow.cn/models/deepseek-ai%2FDeepSeek-V3
