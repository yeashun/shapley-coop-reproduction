# 官方代码初审（修订版）

更新：2026-11-29。来源：[官方仓库](https://github.com/hyyh28/ShapleyCoop)，固定提交 `c686b76724447e1df0183f8825581f384e16385d`；[论文](https://papers.nips.cc/paper_files/paper/2025/file/80164880902980257ef58412322fc374-Paper-Conference.pdf)。

当前报告是初审，尚未完成全部源文件逐行阅读和正文/附录参数逐项审计。原报告对“STS 只能使用 Banzhaf”及“环境完整搭建”的推断已修正。三个 model.py 保留既有环境变量补丁，官方目录不是干净工作树。

## Escape Room

| 项目 | 证据与判定 |
|---|---|
| 原始收益 | configuration.py 的 escape_room 与论文 Table 1 对应；互补动作 (10,-1)/(-1,10)，总和 9；相同动作 (-1,-1) |
| 公平目标 | 4.5/4.5 是转移后评价参考，不能写入智能体输出 |
| 默认入口 | social_dilemma_game_main.py 默认导入 Banzhaf，但仓库同时提供 social_dilemma_game_agent.py 的 Shapley 提示词 |
| LLM-only / NEG | 可由协商轮数及 use_cot 开关构造代码路径，尚无正式评估运行器 |
| STS | 有可考察的 Shapley 提示词路径；是否严格对应论文短期模块仍需核对，不能替换为 Banzhaf |
| 完整 SC | 社会困境脚本缺少独立的任务后长时协商及完整转移执行 |
| 奖励转移 | calculate_payoffs 有公式，但 play 中抽取 offer 和执行结算被注释 |
| halt 缺陷 | negotiate 先去掉标签，play 却比较带标签字符串，导致提前终止判断失效；离线测试已复现 |
| 解析与重试 | 裸 except + 无限循环；缺少有界错误处理；parse_action 校验 strip 后的值但返回未清洗的切片 |
| CLI | use_cot 使用 type=bool，字符串 False 不能按通常预期关闭开关 |

当前不能直接得到四组公平性对比。后续修复必须在独立复现层记录来源、修改和设定；Banzhaf 仅属于后续扩展。

## Raid Battle

- 四名角色初始 HP=400，max_turn=10，Boss 默认 HP=300，缺少论文 2000/2500/3000 的难度参数入口。
- Fireball/Heal 用 randint，论文附录描述 Gaussian；分布口径需要明确，不能静默替换。
- 动作即时奖励 2/0.5/0.5 存在，但 calculate_reward 在中间回合返回 0，失败返回 -100，胜利返回团队标量；self.reward 不作为完整累计账本。主程序接收标量并不一定直接报错，原报告“与主程序期望不一致”的说法证据不足，予以修正。
- 代码胜利奖励使用 100 × (1 − 死亡比例 − 回合比例)，论文附录使用两个因子相乘；不可混用。
- 回合从 0 计数，胜利路径在增量前返回，需要核对完成回合数口径。
- Heal 排除自己，日志使用抽样治疗量而非截断后的有效恢复量；贡献指标需区分。
- 最终协商以文本输出，缺少分配解析与守恒验证。
- Expected Reward 的完整计算定义尚未核实，不能把自行归一化的伤害/治疗/嘲讽贡献称为精确 Shapley 值。

本次不修改或运行 Raid 实验。

## ChatDev

- bmilog.json 为人工摘要，顶层存在重复角色键，普通 json.load 会覆盖先前值，无法作为完整事件序列。
- Bmi_Results.json 和 ArtCanvas_Results.json 各保存 18 条角色协商加 1 条最终决策。
- BMI 保存的最终比例为 CEO 10%、CTO 20%、CPO 15%、Programmer 30%、Reviewer 20%、Counselor 5%。这是仓库历史结果，不是本项目新实验结果。
- README 明确 ArtCanvas 中间日志缺失。
- main.py 调用 negotiation(s_q=True)，而默认 pre=False；chat_agent.py 只有 pre=True 才把历史协商加入该提示词。最终 summary 使用历史，前面的角色“协商”是否实际互相响应存在缺陷。
- WEV 计算未在代码中实现；摘要与论文表格的可追溯映射仍需核对。

## 依赖与安全配置

官方 requirements 列出多个标准库名称，且漏掉实际使用的 numpy。现有临时环境只适合当前诊断。src/model.py 和 Chatdev/model.py 上游含硬编码凭据，Raid 上游 key 为 None；原报告称三个文件均含硬编码 DeepSeek key 不准确。三个适配器目前都读取环境变量。

## 待完成审查

- 全部相关源文件和附录提示词的逐项参数清单。
- STS/SC 的确切分阶段流程、轮数统计及 offer 接受/履约规则。
- Raid Expected Reward 及 WEV 口径核实。
- API 模型、版本、价格和真实环境验证。

当前工作只能支持离线机制诊断，不能称为已完成论文复现。

## 2026-11-30 进展与补充核对

上述环境及执行状态是 11 月 29 日初审快照。现已建立 Python 3.10 Conda 环境，新增独立的 Escape Room 运行器并进行小样本真实 API 流程测试；具体实现差异见 [运行前方案](pilot_design.md)，结果以独立实验报告为准。新增实现不改变上游代码缺失四组完整入口的判断。

进一步审查发现：

- Raid 的 make_action 对字符串 pre_message 使用 `"\n".join(pre_message)`，会把协商文本拆成逐字符换行；这可能破坏上下文理解。
- Raid 提示词建议必要时治疗自己，但 execute_action 明确排除自己，提示与环境不一致。
- Raid 的 `_create_system_message` 每次生成提示时额外调用随机数，既呈现单个抽样值又推进共享 RNG；后续做可比实验需记录此影响。
- 主模型路由先判断 `gpt-4o` 再判断 `gpt-4o-mini`，后者会被前者截获；`sonnet3` 同样可能被较宽的 sonnet 判断截获。当前硅基流动客户端不使用这些分支。
- human_verification.py 是另一个金钱收益矩阵与 Claude 调用脚本，不属于本次三场景核心入口，不应误当成 Escape Room 基线。

Expected Reward 的算术核对见 [结果](../results/audit/raid_expected_reward_check.json)，可用 `scripts/audit_reference_tables.py` 重算：逐局计算 `(Damage+Healing+Taunt)/团队对应总量`，再对三局取平均，与 Level 1 四个参考比例在舍入精度内一致。Level 2 的 A3/A4 仍相差约正负 2.18 个百分点，Level 3 的 A1 相差约 0.025 个百分点。该公式是基于表格的候选解释，未获得原作者完整定义，也不是联盟枚举意义上的精确 Shapley 值；不能为匹配参考值而擅自调整原表数字。
