# 报告索引

项目总览和运行命令见 [根目录 README](../README.md)。

- [代码初审](code_review.md)：可核实的缺陷、方法映射与未完成的审查范围。
- [环境说明](environment_setup.md)：Python、依赖、密钥和接口验证状态。
- [真实小样本方案](pilot_design.md)：四组各 3 次的冻结配置、补充实现与方法偏差。
- [真实小样本结果](escape_room_pilot.md)：成功率、分配、异常和费用估算；属于流程试验。
- [离线诊断](escape_room_smoke.md)：合成测试口径与已知缺陷。
- 旧版归档：本机 `archive/` 保留原始文件和哈希；旧四组 mock 结果已撤回实验标记，不随发布包分发。

真实实验使用独立的 `logs/live`、`results/live` 和 `figures/live` 目录。离线诊断和旧版归档不计入真实实验统计。详细代码审查仍有未完成项，不能将本批流程试验称为完整论文复现。
