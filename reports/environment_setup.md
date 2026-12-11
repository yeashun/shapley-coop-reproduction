# 环境与接口状态

更新：2026-11-30。

## 正式环境

已发现并使用已有的 Conda：`D:/Conda/miniconda3/Scripts/conda.exe`。此前仅 PATH 检查未发现 Conda，不代表机器上没有安装。

独立环境位于项目 `.conda/shapley-coop/`，Python 3.10.22。openai、anthropic、tqdm、numpy、python-dotenv、matplotlib 已安装且导入通过，pip check 通过。

- Conda 包快照：[conda-win64-explicit.txt](../configs/conda-win64-explicit.txt)。
- pip 版本锁定：[requirements-py310-lock.txt](../configs/requirements-py310-lock.txt)。
- 验证记录：[python310_verification.json](../results/preflight/python310_verification.json)：11 项测试通过，上游 Python 文件编译检查无错误。

`.venv` 的 Python 3.12 环境保留为历史诊断环境，不用于本批真实试验。

## 重建与执行（历史 win-64 环境）

2026-12-11 整理补充：以下为原机器环境的历史记录。`requirements-py310-lock.txt` 含原 Conda 构建机的 `file://` 路径，不能直接作为跨机器 pip 安装文件。新机器优先按照[复现指南](../docs/reproduction.md)安装根目录最小依赖；以下 pip 命令仅适用于能解析对应本地路径的原环境。

```powershell
& D:\Conda\miniconda3\Scripts\conda.exe create --prefix .\.conda\shapley-coop --file configs\conda-win64-explicit.txt -y
.\.conda\shapley-coop\python.exe -m pip install -r configs\requirements-py310-lock.txt
.\.conda\shapley-coop\python.exe -B -m unittest discover -s tests -v
```

重建命令适用于新的、尚不存在的环境路径。Conda 包清单针对 win-64；其他系统需重新解析环境文件。

## 密钥与接口

真实运行器从当前进程的 SILICONFLOW_API_KEY 读取密钥；若未设置，则读取标准输入一行。此次密钥只用于进程环境/内存，没有写入 .env、源码、实验配置或交互日志。当前运行器不自动加载 .env。

用户确认平台为硅基流动，预算 20 元。Base URL 为 https://api.siliconflow.cn/v1，模型 deepseek-ai/DeepSeek-V3。模型列表查询和一次真实推理均已成功；响应返回同名模型，平台页面标为 V3-0324，无法独立核验权重版本。

原始 DeepSeek 官方适配器没有用于本批联网；本批使用独立的标准库 HTTP 客户端。原代码保留三处环境变量读取补丁，不继续修改。

## 费用和稳定性

运行配置为 [escape_pilot.json](../configs/escape_pilot.json)。每次请求预留保守费用，失败尝试保留预留；网络错误最多 3 次尝试，限流间隔 2 秒，网络超时 120 秒。保留原始请求、响应、usage、返回模型与 finish_reason。缓存按请求内容哈希核对，恢复时复用已成功响应；已保存的失败试验不补跑。

余额接口 /user/info 返回 410，费用按返回 Token 及公开价格估算，不能声称账单实扣已核实。不可同时启动多个相同 run-id 的进程；目前预算账本只支持单进程顺序执行。

模型版本与价格来源：https://www.siliconflow.cn/models/deepseek-ai%2FDeepSeek-V3 。
