# 配置说明

- `escape_pilot.json`：本批真实四组试验的唯一运行配置，执行后不可原地修改。
- `requirements-py310-lock.txt` 与 `conda-win64-explicit.txt`：本批 Python 3.10 环境快照。
- 上述快照记录历史环境；pip 快照含 Conda 构建机的本地路径。新机器请优先使用根目录 `requirements.txt`，见 [复现指南](../docs/reproduction.md)。
- `source_manifest.json`：早期上游源码清单；本批运行目录 manifest 另有协议及运行器哈希。
- `deepseek.yaml`：早期官方 DeepSeek 接口参考，不用于当前硅基流动试验。
- `escape_room.yaml`：收益矩阵参考，fair_transfer_payoff 仅用于评价。
- `methods.json`：早期方法缺口审查，不作为运行器配置。
- `requirements-py312-observed.txt`：历史临时环境快照，不用于正式实验。
