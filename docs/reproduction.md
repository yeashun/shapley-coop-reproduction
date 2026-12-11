# 复现与核查指南

## 环境

推荐 Python 3.10。本批真实实验使用 3.10.22；根目录 [requirements.txt](../requirements.txt) 提供跨机器安装所需的最小依赖。独立协议和 HTTP 客户端使用标准库；导入上游代码的离线诊断还需要 tqdm，绘图使用 NumPy/Matplotlib。

```bash
python -m venv .venv
# Windows: .\.venv\Scripts\Activate.ps1
# macOS / Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python -B -m unittest discover -s tests -v
python -B scripts/validate_pilot_artifacts.py
```

本机已有 `.conda/shapley-coop/python.exe` 也可直接执行上述 Python 命令。历史完整环境快照在 `configs/`；其中 `requirements-py310-lock.txt` 含原 Conda 构建机的 `file://` 依赖，不是跨机器直接安装入口。win-64 精确环境重建见[历史环境说明](../reports/environment_setup.md)，其他系统从最小依赖开始。

## 不调用 API 的操作

| 命令 | 作用与输出 |
|---|---|
| `python -B -m unittest discover -s tests -v` | 11 项测试；协议、转移守恒、提示词、预算及缓存 |
| `python -B scripts/validate_pilot_artifacts.py` | 读取请求/响应与账本，核对 12 次试验、97 次请求；更新 `validation.json` |
| `python -B scripts/summarize_pilot.py` | 从逐次结果重建 CSV/JSON 和 PNG/PDF；覆盖本批派生文件 |
| `python -B scripts/report_pilot.py` | 从本批汇总与账本重建实验报告 |
| `python -B scripts/escape_room_smoke.py` | 上游合成诊断，写入新的 diagnostics 目录；不计入模型效果 |
| `python -B scripts/audit_reference_tables.py` | Raid 参考表的算术核对，不调用模型 |
| `python -B scripts/build_release.py` | 校验后按 Git 跟踪清单打包当前已提交版本，写入 `dist/` |

`summarize_pilot.py` 支持 `--run-id`；现有报告与完整性验证脚本固定针对首批 run-id。新实验需要配套调整报告入口，不能把旧报告当作新实验结果。

## 真实模型运行

本轮整理没有执行本节命令。运行前核对服务当前可用性、价格和累计预算；历史配置的价格仅表示 2026-11-30 的记录。

运行器只接受 Python 3.10，从当前进程 `SILICONFLOW_API_KEY` 或标准输入读取密钥，不自动读取 `.env`。可在终端中隐藏输入后设置环境变量（PowerShell）：

```powershell
$pilotSecret = Read-Host 'SiliconFlow API key' -AsSecureString
$env:SILICONFLOW_API_KEY = [System.Net.NetworkCredential]::new('', $pilotSecret).Password
try {
    python -B scripts/run_escape_pilot.py --run-id escape_pilot_new_v1
} finally {
    Remove-Item Env:SILICONFLOW_API_KEY -ErrorAction SilentlyContinue
}
```

新 run-id 会调用付费 API，并在 `logs/live/<run-id>/` 与 `results/live/<run-id>/` 保存记录。`--probe-only` 也会产生一次真实请求。当前配置为四组各 3 次、单 run-id 预算预留上限 20 元；不同 run-id 不共享累计账本，应自行合并核算。不要并发启动同一 run-id；成功响应按请求哈希复用，已保存的失败试验保留。

历史 run-id 为 `escape_pilot_20261130_v1`。其配置、协议和运行器哈希冻结在 [manifest.json](../results/live/escape_pilot_20261130_v1/manifest.json)。改动机制或提示词后，应保留旧版实现并建立新实验版本，不能原地替换本批记录。

## 数据与结果口径

- 原始证据：`logs/live/escape_pilot_20261130_v1/` 的请求、响应和账本。只有 96 个响应文件，因为 97 次尝试中有一次传输错误。
- 逐次结果：`results/live/escape_pilot_20261130_v1/LLM*.json`；汇总包含成功和失败，不补样、不筛除协议异常。
- 成功：两人动作互补；团队总收益为 9。失败时两人各 −1。
- 公平：成功局相对 `(4.5, 4.5)` 的 MAE 单独报告；整体收益差不能单独证明公平。
- 协商轮数：同时保存任务前、任务后和总轮数；与论文不宣称严格同口径。
- `logs/diagnostics/` 与 `results/diagnostics/` 是合成测试；本机 `archive/` 的旧四组 mock 标签已撤回，不打包、不进入真实实验统计。

更完整的补充协议与偏差见[冻结方案](../reports/pilot_design.md)，本批解释见[实验报告](../reports/escape_room_pilot.md)。

## 仓库打包

`scripts/build_release.py` 从干净的 Git 跟踪清单构建 ZIP：包含完整官方源码快照、代码、图表和已审核实验记录，排除虚拟环境、凭据、历史 Git 元数据及撤回草稿。打包前运行现有测试和记录验证，拒绝子模块条目与异常文件路径。ZIP 使用固定时间戳并附 SHA-256 校验文件。

GitHub 仓库上传的是可浏览的项目文件。ZIP 是另外提供的离线副本，通常不需要再提交回仓库；在 GitHub 页面也可通过 Code → Download ZIP 下载源码。
