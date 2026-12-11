# Shapley-Coop 论文复现与实验分析

**用贡献分配促进自利 LLM 智能体的合作：论文解读、Escape Room 小样本实测与可追溯的复现记录。**

[论文 PDF](https://papers.nips.cc/paper_files/paper/2025/file/80164880902980257ef58412322fc374-Paper-Conference.pdf) · [官方代码](https://github.com/hyyh28/ShapleyCoop) · [实验报告](reports/escape_room_pilot.md) · [复现指南](docs/reproduction.md)

## 1. 论文在解决什么问题？

> **Shapley-Coop: Credit Assignment for Emergent Cooperation in Self-Interested LLM Agents**  
> Yun Hua, Haosheng Chen, Shiqin Wang, Wenhao Li, Xiangfeng Wang, Jun Luo · NeurIPS 2025

当每个智能体都只追求自己的收益时，“一起完成任务”未必对所有人都有吸引力。论文把合作问题转化为贡献与补偿问题：先协商谁做什么、谁补偿谁，再根据实际贡献重新分配收益，让帮助他人的行为也有回报。

方法包含三个环节：**结构化协商**负责交换提案与达成共识；**短期 Shapley 推理（STS）**判断行动对他人的影响，以及是否需要补偿；**长期 Shapley 推理**根据任务轨迹估计边际贡献，协商事后分配。完整流程记为 **SC**。这里的贡献估计包含 LLM 启发式推理，不能直接等同于程序精确枚举所有联盟得到的 Shapley 值。来源：论文第 2–3 节。

```mermaid
flowchart LR
    A[自利目标与任务规则] --> B[短期推理：谁需要帮助？是否补偿？]
    B --> C[结构化协商：提案、回应与协议]
    C --> D[执行任务并记录实际轨迹]
    D --> E[长期推理：估计边际贡献]
    E --> F[重新协商收益分配]
```

**一个直观例子：Escape Room。** 一人开门获得 10，另一人拉杆付出 1，合作总收益为 9；两人选择相同动作时均为 −1。如果开门者向拉杆者转移 5.5，两人就都获得 4.5。这个数字是论文在该对称合作例子中的评价参考，本项目没有把它硬编码为模型报价。来源：论文 Table 1–2。

## 2. 我复现到了什么程度？

**已完成四组各 3 次真实 API 流程试验，共 12 次；尚未复现论文报告的效果。** 当前成果是可核查的独立复现实现、真实记录和误差分析，实验规模不足以比较方法优劣。

| 项目 | 本项目设置与完成情况 |
|---|---|
| 场景 | Escape Room；Raid Battle、ChatDev 仅做代码/参考数据审查，未开展新的真实模型实验 |
| 模型 | 硅基流动 `deepseek-ai/DeepSeek-V3`；底层权重版本无法由返回别名独立核验 |
| 实验日期 | 2026-11-30；仓库整理日期 2026-12-11 |
| 配置 | Python 3.10.22，temperature=0，max_tokens=1000，每阶段最多 3 轮 |
| 实现来源 | 复用上游收益矩阵与普通协商模板，独立补充四组流程、协议和结算 |
| 验证 | 11 项单元测试通过；12 次结算的收益守恒与转移账本核对通过 |

| 方法 | 本项目启用的机制 | 合作成功 | 本批成功率 | 论文 Figure 3 参考 | 平均团队收益 | 协议/解析异常 |
|---|---|---:|---:|---:|---:|---:|
| LLM-only | 各自行动 | 0/3 | 0% | 0% | −2.00 | 0 |
| LLM+NEG | 普通任务前协商 | 2/3 | 66.7% | 25% | 5.33 | 0 |
| LLM+STS | 协商 + 短期贡献推理 | 2/3 | 66.7% | 100% | 5.33 | 1 |
| LLM+SC | STS + 任务后贡献推理与重谈 | 1/3 | 33.3% | 100% | 1.67 | 25 |

论文列来自[原文 Figure 3](https://papers.nips.cc/paper_files/paper/2025/file/80164880902980257ef58412322fc374-Paper-Conference.pdf)，其余列来自本项目 [summary.csv](results/live/escape_pilot_20261130_v1/summary.csv)。成功定义为两人最终动作互补；团队收益是每组 3 次完成结算的均值。论文参考用于定位差距，两批实验在协议、模型版本及样本规模上有差异。

![Escape Room 实测与论文参考：成功率、个体收益、分配差与协商轮数](figures/live/escape_pilot_20261130_v1/figure3_pilot.png)

*图由本项目数据生成。每组仅 3 次；论文与本项目的轮数统计口径尚未完全对齐。收益差为 0 也可能来自双方都失败，应结合合作成功率和成功局分配误差解读。*

这批实验暴露出的主要问题是**协议实现与模型输出不匹配**：总计 26 条异常，SC 任务后形成有效新协议为 **0/3**。本项目要求恰好一对 `<s>...</s>` 标签，部分响应出现额外标签或无标签 JSON，导致无法接受；未达成新协议时保留原有效协议。因此，本批数据尚不能充分检验长期模块，也不能把失败归因于 Shapley 思路本身。详细案例见[实验报告](reports/escape_room_pilot.md#机制核对与限制)。

共 97 次请求尝试、96 次成功响应（含接口测试），按当时公开无缓存价格和已知 usage 估算 **0.418556 元**；实际账单未核实。这是历史实验费用估算，重新运行前需核对当前服务与价格。

## 3. 论文的优点、局限与我的启发

以下是结合论文和本次复现得到的分析；实现缺陷与论文方法的理论局限分开看待。

| 角度 | 分析 |
|---|---|
| 优点：问题切入清楚 | 将“为什么自利智能体愿意合作”落到贡献与补偿上，让任务成功和收益分配能被分别评价。 |
| 优点：流程有层次 | 任务前判断合作激励，任务后核对实际贡献，给多智能体系统提供了可拆分、可消融的设计。 |
| 局限：贡献估计的可信度 | 复杂任务中，缺少某个成员时会发生什么通常无法直接观察；依赖 LLM 估计会引入偏差，需要外部计算或可验证的反事实实验。 |
| 局限：公平不等于可执行 | 接近某种公平目标，不自动保证报价会被接受、协议会被履行。更强的激励相容性、违约约束和重复合作效果仍需要专门验证。 |
| 局限：复现链条不完整 | 本次固定版本中，Escape Room 缺少完整四组入口及启用的转移结算，ChatDev 部分中间日志缺失。详见[代码审查](reports/code_review.md)和[上游说明](official/README.md)。 |

**对我的启发：**

1. **把机制、协议、模型分层验证。** 先用离线测试确认接受、履约、结算和守恒，再评估模型是否能完成协商；格式错误不能直接当作算法失败。
2. **同时衡量合作、效率与分配。** 至少联合报告成功率、团队总收益、成功局公平误差、协商成本与异常率，避免把“双输但相等”解读成公平。
3. **先补齐证据，再扩大实验。** 后续可固定新版本修复协议，加入结构化输出与贡献计算工具，再进行顺序对照、模型对照和更大样本实验；本批失败记录应保留。

## 4. 如何运行与核查？

在仓库根目录使用 **Python 3.10**。离线验证与结果重建不需要 API 密钥：

```bash
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS / Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python -B -m unittest discover -s tests -v
python -B scripts/validate_pilot_artifacts.py
```

重建表格、图与实验报告：

```bash
python -B scripts/summarize_pilot.py
python -B scripts/report_pilot.py
```

`validate_pilot_artifacts.py` 核对 97 次请求、Token/费用记录与 12 次结算；它验证记录的一致性，不证明模型效果或论文结论。`summarize_pilot.py` 和 `report_pilot.py` 会覆盖对应的派生汇总文件，不修改原始请求和响应。

需要重新调用模型时，参见[完整复现指南](docs/reproduction.md)。新 run-id 会产生付费请求；本次仓库整理没有新增模型调用。历史配置保持冻结，后续协议修复应独立版本化。

## 5. 仓库导航

```text
.
├── official/       # 固定上游源码快照，含三处既有环境变量补丁与 MIT 许可
├── scripts/        # 独立运行器、协议、汇总绘图、验证与打包
├── tests/          # 收益、协议、提示词、预算与缓存测试
├── configs/        # 冻结实验配置、上游哈希、历史环境快照
├── logs/live/      # 真实请求、响应及费用账本
├── results/live/   # 逐次 JSON、汇总 CSV/JSON、验证结果
├── figures/live/   # 本批比较图 PNG / PDF
├── reports/        # 设计方案、实验报告、代码审查与环境记录
├── docs/           # 复现与来源说明
└── .github/        # 离线 CI，不调用模型
```

建议阅读顺序：本页 → [实验报告](reports/escape_room_pilot.md) → [冻结方案](reports/pilot_design.md) → [代码审查](reports/code_review.md)。诊断目录属于合成测试数据，不进入真实实验统计；本机 `archive/` 保留早期撤回结果，不随仓库分发。

上游固定提交：[`c686b76724447e1df0183f8825581f384e16385d`](https://github.com/hyyh28/ShapleyCoop/tree/c686b76724447e1df0183f8825581f384e16385d)。本仓库直接包含源码快照，下载后无需初始化子模块。来源与修改说明见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)；论文 BibTeX 见 [CITATION.bib](CITATION.bib)。
