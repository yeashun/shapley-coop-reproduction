# 来源与许可说明

`official/` 源自 [hyyh28/ShapleyCoop](https://github.com/hyyh28/ShapleyCoop)，固定提交为 `c686b76724447e1df0183f8825581f384e16385d`。上游采用 MIT 许可证，完整版权与许可文本保留在 [official/LICENSE](official/LICENSE)。上游代码、图片与历史 ChatDev 结果仍保留在各自目录，历史结果不属于本项目新实验。

本机在本轮整理前已有三个适配器补丁：`official/src/model.py`、`official/src/Chatdev/model.py`、`official/src/raid_battle/model.py` 改为读取环境变量。工作副本的来源哈希见 [configs/source_manifest.json](configs/source_manifest.json)。本轮整理未修改这些实验依赖源码或已有的协议、客户端、运行器。

为使仓库可直接下载使用，`official/` 作为普通文件快照纳入本仓库，省略上游 Git 历史、Python 缓存、IDE 元数据及系统临时文件。本机原上游 Git 元数据保留在被忽略的 `.local/upstream.git/`，不随仓库或 ZIP 分发。

`scripts/`、`tests/`、复现配置、报告与真实实验记录是本项目的复现工作，不能误认为由论文作者提供。论文的图表数据仅作注明出处的参考；README 中的流程图和实测对比图由本项目整理或生成。论文通过原始链接引用，不打包全文。

上游 MIT 许可的适用对象是其原有材料；本项目新增材料尚未另行指定许可证。
